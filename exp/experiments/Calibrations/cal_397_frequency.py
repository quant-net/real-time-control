from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, kernel
from subsequences.state_readout import StateReadout
from artiq.language.units import ms

__author__ = 'Elia Perego, You-Wei Cheah'


class Cal397Freq(Scan, Experiment):
    """
    Calibrates the 397 nm laser frequency by scanning over a configurable
    frequency range and measuring ion fluorescence via PMT counts.

    The half-maximum point of the resulting spectral feature is identified
    and written back to the parameter database for use by downstream
    sequences (DopplerCooling, StateReadout, Cal397Att).

    Inherits:
        Scan: Custom scan infrastructure handling parameter iteration,
              data collection, and result storage.
        Experiment: ARTIQ base experiment class.
    """

    @override
    def exp_sequences(self):
        """Register the StateReadout subsequence for PMT-based fluorescence detection."""
        self.register_sequence(StateReadout(self))

    @override
    def exp_parameters(self):
        """
        Register the 397 nm laser frequency as the scan parameter.

        Scans freq_397 from 150 MHz to 210 MHz across 40 evenly spaced points.
        """
        self.register_scan_parameter('freq_397', 0, 'MHz',
                                     150.e6, 210.e6, 40)

    @override
    def exp_prepare(self):
        """
        Configure plot metadata and override StateReadout defaults before the scan.

        Plot settings:
            x_label: '397 Frequency'
            x_units: 'MHz'
            x_scale: 1e6 (converts raw Hz values to MHz for display)

        StateReadout overrides:
            readout_mode:     'pmt_total_counts' — accumulates all PMT pulses
                              over the readout window rather than thresholding.
            readout_duration: 100 ms per frequency point.
            exp_per_point:    1 — single shot per scan step.
            att_397:          23 dBm attenuation on the 397 nm beam.
        """
        self.x_label = '397 Frequency'
        self.x_units = 'MHz'
        self.x_scale = 1.e6

        # Override StateReadout default parameters
        self.StateReadout.readout_mode = 'pmt_total_counts'
        self.StateReadout.readout_duration = 100.0*ms
        self.StateReadout.exp_per_point = 1
        self.StateReadout.att_397 = 23.

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Hardware sequence executed on the ARTIQ core device for each scan point.

        Sets the 397 nm laser to the current scan frequency, runs the StateReadout
        subsequence, and returns the resulting PMT count.

        Args:
            idx_scan_value (int):   Index of the current scan frequency step.
            scan_value (float):     Current 397 nm laser frequency in Hz.
            idx_shot (int):         Index of the current shot within the point.

        Returns:
            int: PMT counts collected during the readout window.
        """
        self.StateReadout.SPExcitation.freq_397 = scan_value
        counts = self.StateReadout.sequence(idx_scan_value,
                                            scan_value,
                                            idx_shot)
        return counts

    @override
    def exp_analyze(self):
        """
        Identify the optimal 397 nm frequency and update the parameter database.

        Algorithm:
            1. Retrieve (frequency, counts) scan results.
            2. Walk forward from the first point until PMT counts exceed
               half the peak rise above the baseline (half-maximum criterion).
            3. Treat the frequency at that index as the calibrated value.
            4. Write the new frequency to the parameter database for the
               DopplerCooling, StateReadout, and Cal397Att sequences.

        The half-maximum target is computed as:
            target = (max(y) - y[0]) * 0.5

        Side effects:
            Logs the newly found frequency via self.logger.
            Updates 'freq_397' in the parameter database for all dependent sequences.
        """
        x, y = self.results()

        # Find the first index where counts exceed half the peak rise
        idx = 0
        target = (max(y)-y[0])*.5
        while idx < len(y) and y[idx]-y[0] < target:
            idx += 1

        new_397_freq = x[idx]
        self.logger.info(f'New 397 frequency {new_397_freq}')

        # Propagate the calibrated frequency to all dependent sequences
        for sequence in ('DopplerCooling', 'StateReadout', 'Cal397Att'):
            self.pm.db.update_single_parameter('freq_397',
                                               new_397_freq, sequence)
