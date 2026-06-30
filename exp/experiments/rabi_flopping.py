from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, kernel, NumberValue
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout
from subsequences.rabi_excitation import RabiExcitation
from subsequences.trap_frequencies import TrapFrequencies
from subsequences.turn_off_all import TurnOffAll

__author__ = 'Elia Perego, You-Wei Cheah'


class RabiFlopping(Scan, Experiment):
    """Scan 729 nm pulse duration and measure Rabi flopping population."""

    @override
    def exp_sequences(self):
        """Register state preparation, Rabi excitation, readout, and shutdown steps."""
        self.register_sequence(StateReadout(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(TurnOffAll(self))

    @override
    def exp_parameters(self):
        """Register pulse-duration scan and 729 nm transition parameters."""
        self.register_scan_parameter('duration', 0, 'us',
                                     0., 300.e-6, 901)

        self.pm.register_parameter('order',
                                   NumberValue(0, type='int', precision=0,
                                               scale=1, step=1))
        self.pm.register_parameter('att_729', NumberValue(0, 'dB'))

        RabiExcitation.register_729_carrier(self.pm)
        TrapFrequencies.register_trap_sideband(self.pm)

    @override
    def exp_prepare(self):
        """Configure plot metadata and RabiExcitation settings."""
        self.x_label = 'Time'
        self.x_units = 'us'
        self.x_scale = 1.e-6

        self.RabiExcitation.freq_729 = self.RabiExcitation.calc_frequency()
        self.RabiExcitation.carrier = self.carrier
        self.RabiExcitation.sideband = self.sideband
        self.RabiExcitation.order = self.order
        self.RabiExcitation.att_729 = self.att_729

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Run one Rabi-flopping shot at the scanned pulse duration.

        Returns:
            int: PMT counts from StateReadout.
        """
        self.RabiExcitation.duration = scan_value

        self.TurnOffAll.sequence()
        self.StatePreparation.sequence()
        self.RabiExcitation.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)
