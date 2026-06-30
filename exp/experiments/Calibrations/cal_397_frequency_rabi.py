from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, kernel
from subsequences.rabi_excitation import RabiExcitation
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout

import numpy as np

__author__ = 'Elia Perego, You-Wei Cheah'


class Cal397FrequencyRabi(Scan, Experiment):
    """Calibrate the 397 nm frequency using a prepared ion and 729 nm Rabi probe."""

    # enable_line_triggering = True

    @override
    def exp_sequences(self):
        """Register preparation, Rabi excitation, and readout subsequences."""
        self.register_sequence(StatePreparation(self))
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(StateReadout(self))

    @override
    def exp_parameters(self):
        """Register the 397 nm frequency scan and fixed probe-pulse settings."""
        self.register_scan_parameter('freq_397', 0, 'MHz',
                                     150.e6, 210.e6, 40)
        self.pm.register_parameter('att_729', NumberValue(4., 'dB'))
        self.pm.register_parameter('duration', NumberValue(20.e-6, 'us'))

    @override
    def exp_prepare(self):
        """Configure plot metadata and child subsequence parameters."""
        self.x_label = 'Frequency'
        self.x_units = 'MHz'
        self.x_scale = 1.e6

        self.StatePreparation.optical_pumping_enabled = True
        self.StatePreparation.axial_cooling_enabled = False

        self.RabiExcitation.carrier = 'S-1/2D-1/2'
        self.RabiExcitation.sideband = ''
        self.RabiExcitation.order = 0
        self.RabiExcitation.att_729 = self.att_729
        self.RabiExcitation.duration = self.duration

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Run one calibration shot at the scanned 397 nm frequency.

        Returns:
            int: PMT counts returned by StateReadout.
        """
        self.StatePreparation.DopplerCooling.SPExcitation.freq_397 = scan_value
        self.StatePreparation.sequence()
        self.RabiExcitation.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)

    @override
    def exp_analyze(self):
        """Select the maximum-response frequency and update dependent parameters."""
        x, y = self.results()
        idx = np.argmax(y)
        new_397_freq = x[idx]
        self.logger.info(f'New 397 frequency {new_397_freq}')

        # Update parameter value in parameter database
        for sequence in ('DopplerCooling', 'StateReadout', 'CAl397Att'):
            self.pm.db.update_single_parameter('freq_397',
                                               new_397_freq, sequence)
