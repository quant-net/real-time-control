from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel, NumberValue
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout
from subsequences.rabi_excitation import RabiExcitation
from subsequences.trap_frequencies import TrapFrequencies
from artiq.language.units import *


class Spectrum(Scan, Experiment):

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(RabiExcitation(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('carrier_detuning', 0, 'kHz',
                                     -15.e3, 15.e3, 31)

        self.pm.register_parameter('order',
                                   NumberValue(0, type='int', precision=0,
                                               scale=1, step=1))
        self.pm.register_parameter('duration',
                                   NumberValue(default=500e-6, unit='us'))
        self.pm.register_parameter('att_729', NumberValue(0, 'dB'))

        # Register parameters defined in other sequences
        RabiExcitation.register_729_carrier(self.pm)
        TrapFrequencies.register_trap_sideband(self.pm)

    @reimplement
    def exp_prepare(self):
        # Plot setup
        self.x_label = 'Frequency detuning'
        self.x_units = 'kHz'
        self.x_scale = 1.e3

        # Assign values to Rabi Excitation
        self.RabiExcitation.duration = self.duration
        self.RabiExcitation.carrier = self.carrier
        self.RabiExcitation.sideband = self.sideband
        self.RabiExcitation.order = self.order
        self.RabiExcitation.att_729 = self.att_729

        # Evaluate frequency shift
        self.freq_729 = self.RabiExcitation.set_729_freq()

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        # Update parameter with scan value
        self.RabiExcitation.freq_729 = self.freq_729 + scan_value

        # Sequence description
        self.core.reset()
        self.StatePreparation.sequence()
        self.RabiExcitation.sequence()

        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)
