from core.carrier_config import Carrier
from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue
from subsequences.rabi_excitation import RabiExcitation

from experiments.drift_tracker_handler import DriftTrackerHandler

import logging
import time
import re


# *****************************************************************
import numpy as np
from scipy.optimize import curve_fit
import warnings


# Lorentzian function
def lorentzian(x, A, x0, gamma, offset):
    """Evaluate a Lorentzian peak with amplitude, center, width, and offset."""
    return A * gamma**2 / ((x - x0)**2 + gamma**2) + offset


def fit_lorentzian(
    x, y,
    expected_height=0.2,
    background_tolerance=0.05,
    r2_threshold=0.95,
    residual_threshold=0.02
):
    """
    Fit a Lorentzian peak to scan data.

    Returns:
        dict: Fit center, amplitude, gamma, FWHM, offset, R-squared, and
        residuals.

    Raises:
        ValueError: If fitted parameters are non-finite or signal is too weak.
    """
    x = np.array(x)
    y = np.array(y)

    # Initial parameter guesses
    A_guess = max(y) - min(y)
    x0_guess = x[np.argmax(y)]
    gamma_guess = (x[-1] - x[0]) / 10
    offset_guess = min(y)
    p0 = [A_guess, x0_guess, gamma_guess, offset_guess]

    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        popt, _ = curve_fit(lorentzian, x, y, p0=p0)

    A, x0, gamma, offset = popt

    # Evaluate fit
    y_fit = lorentzian(x, *popt)
    residuals = y - y_fit
    ss_res = np.sum(residuals**2)
    ss_tot = np.sum((y - np.mean(y))**2)
    r_squared = 1 - (ss_res / ss_tot)
    fwhm = 2 * gamma

    # Checks:
    if not np.all(np.isfinite(popt)):
        raise ValueError('Non-finite fit parameters.')

    if np.all(y < 0.1):
        raise ValueError('All y-values are below 0.1 — '
                         'signal likely too weak or absent.')

    # if (x0 - 2*gamma < x[0]) or (x0 + 2*gamma > x[-1]):
    #     raise ValueError("Peak possibly clipped; "
    #                      "fit center too close to x-range edge.")

    # if abs(A - expected_height) > 0.05:
    #     raise ValueError(f"Peak amplitude {A:.3f} outside expected "
    #                      "range around {expected_height:.3f}.")

    # if abs(offset) > background_tolerance:
    #     raise ValueError(f"Background offset {offset:.3f} too high "
    #                      "(expected ≈ 0).")

    # if r_squared < r2_threshold:
    #     raise ValueError(f"R² = {r_squared:.3f} too low "
    #                      f"(threshold = {r2_threshold}).")

    # if np.max(np.abs(residuals)) > residual_threshold:
    #     raise ValueError(f"Max residual {np.max(np.abs(residuals)):.3f} "
    #                      "exceeds threshold.")

    return {
        'center': x0,
        'amplitude': A,
        'gamma': gamma,
        'fwhm': fwhm,
        'offset': offset,
        'r_squared': r_squared,
        'residuals': residuals,
    }


class CalCalibAllLines(Scan, Experiment):
    """Schedule two spectrum scans and submit their fitted centers to the drift tracker."""

    @override
    def exp_parameters(self):
        """Register detuning scans and fixed pulse settings for two lines."""
        self.register_scan_parameter('l1_detuning', 0, 'kHz', -7.e3, 7.e3, 25)
        self.register_scan_parameter('l2_detuning', 0, 'kHz', -7.e3, 7.e3, 25)

        self.pm.register_parameter('l1_duration',
                                   NumberValue(default=500.e-6, unit='us'))
        self.pm.register_parameter('l1_att_729', NumberValue(25, 'dB'))
        RabiExcitation.register_729_carrier(self.pm, 'l1_line',
                                            Carrier.default_type)

        self.pm.register_parameter('l2_duration',
                                   NumberValue(default=500.e-6, unit='us'))
        self.pm.register_parameter('l2_att_729', NumberValue(25, 'dB'))
        RabiExcitation.register_729_carrier(self.pm, 'l2_line',
                                            Carrier.carrier_types[1])

    def run(self):
        """
        Run queued spectrum scans, fit two carrier centers, and update drift tracking."""
        # Create parameter dictionary
        param_dict = {}
        recognized_prefixes = ('DC', 'SR', 'SP', 'IS', 'TF', 'OP')
        for k, v in self.pm.db._registered_params.items():
            if any(k.startswith(f'{prefix}_')
                   for prefix in recognized_prefixes):
                param_dict[k] = v

        dth = DriftTrackerHandler(self)
        carriers = dth.get_current_carriers()
        self.logger.warning(carriers)

        # Sequence details
        _file = 'experiments/spectrum.py'
        _class_name = 'Spectrum'
        _sequence_code = re.sub('[^A-Z]', '', _class_name)

        # Create experiment ID
        expid = dict(
            file=_file,
            class_name=_class_name,
            log_level=logging.WARNING
        )

        for line_idx in ['1', '2']:
            expid['arguments'] = param_dict
            expid['arguments'].update({
                f'{_sequence_code}_carrier_detuning': getattr(
                    self, f'l{line_idx}_detuning').describe(),
                f'{_sequence_code}_carrier': getattr(
                    self, f'l{line_idx}_line'),
                f'{_sequence_code}_duration': getattr(
                    self, f'l{line_idx}_duration'),
                f'{_sequence_code}_att_729': getattr(
                    self, f'l{line_idx}_att_729'),
                f'{_sequence_code}_order': 0,
            })

            # Submit experiment
            current_priority = self.scheduler.get_status().get(
                self.scheduler.rid)['priority']
            rid = self.scheduler.submit(pipeline_name='main',
                                        expid=expid,
                                        priority=current_priority+1)

            # Wait until rid is done
            while rid in self.scheduler.get_status().keys():
                time.sleep(.1)
                self.scheduler.pause()

            # Get experiment data for analysis
            x = self.get_dataset('current_scan.scan_values', archive=False)
            y = self.get_dataset('current_scan.results', archive=False).ravel()

            # Fit data to lorentian
            try:
                center = fit_lorentzian(x, y)['center']
                carrier = getattr(self, f'l{line_idx}_line')
                baseline = carriers.get(carrier, 0.)
                # new_center = baseline -2*center
                new_center = baseline - center
                setattr(self, f'l{line_idx}_center', new_center)

                self.logger.warning(f'Fitted center: {center}')
                self.logger.warning(f'Baseline: {baseline}')
                self.logger.warning(f'Baseline+center: {new_center}')

            except Exception as e:
                self.logger.warning('Unexpected error during '
                                    f'Lorentzian fit: {e}')
                self.logger.error('Terminated! Nothing has been saved.')
                return

        # Add line to the drift tracker
        arg = (
                (self.l1_line, getattr(self, 'l1_center')),
                (self.l2_line, getattr(self, 'l2_center')),
            )
        self.logger.warning(f'Saving lines {arg}')
        dth.set_lines(arg)

        # EP Automatically remove last point.
        # dth.remove_point(0)
