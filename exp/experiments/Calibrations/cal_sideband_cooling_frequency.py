from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, kernel
from subsequences.rabi_excitation import RabiExcitation
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout

__author__ = 'Elia Perego, You-Wei Cheah'


class CalSidebandCoolingFrequency(Scan, Experiment):
    """Scan the 854 nm frequency used during axial sideband cooling."""

    enable_line_triggering = True

    @override
    def exp_sequences(self):
        """Register Rabi excitation, state preparation, and readout subsequences."""
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(StateReadout(self))

    @override
    def exp_parameters(self):
        """Register the 854 nm frequency scan and fixed probe settings."""
        self.register_scan_parameter('freq_854', 80.e6, 'MHz',
                                     75.e6, 85.e6, 15)
        self.pm.register_parameter('att_729', NumberValue(4., 'dB'))
        self.pm.register_parameter('duration', NumberValue(20.e-6, 'us'))

    @override
    def exp_prepare(self):
        """Configure plot metadata and child subsequence parameters."""
        self.x_label = 'Frequency'
        self.x_units = 'MHz'
        self.x_scale = 1.e6

        self.StatePreparation.optical_pumping_enabled = True
        self.StatePreparation.axial_cooling_enabled = True

        self.RabiExcitation.carrier = 'S-1/2D-1/2'
        self.RabiExcitation.sideband = 'axial'
        self.RabiExcitation.order = -1
        self.RabiExcitation.att_729 = self.att_729
        self.RabiExcitation.duration = self.duration

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Run one sideband-cooling probe at the scanned 854 nm frequency.

        Returns:
            int: PMT counts returned by StateReadout.
        """
        self.StatePreparation.SidebandCoolingAxial.freq_854 = scan_value
        self.StatePreparation.sequence()
        self.RabiExcitation.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)
