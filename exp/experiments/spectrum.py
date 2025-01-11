from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel, NumberValue
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout
from subsequences.rabi_excitation import RabiExcitation
from subsequences.trap_frequencies import TrapFrequencies
from subsequences.turn_off_all import TurnOffAll
from artiq.language.units import *


class Spectrum(Scan, Experiment):
    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(TurnOffAll(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('carrier_detuning', 0, 'kHz',
                                     -15.e3, 15.e3, 31)

        self.pm.register_parameter('order',
                                   NumberValue(0, type='int', precision=0,
                                               scale=1, step=1))
        self.pm.register_parameter('duration',
                                   NumberValue(default=5e-6, unit='us'))
        self.pm.register_parameter('att_729', NumberValue(0, 'dB'))
        # self.pm.db.save_registered_parameters(self)

        RabiExcitation.register_729_carrier(self.pm)
        TrapFrequencies.register_trap_sideband(self.pm)

        self.enable_ion_storage = False
        self.enable_turn_off_all = False

    @reimplement
    def exp_prepare(self):
        self.x_label = 'Frequency detuning'
        self.x_units = 'kHz'
        self.x_scale = 1.e3

        self.RabiExcitation.duration = self.duration
        self.RabiExcitation.carrier = self.carrier
        self.RabiExcitation.sideband = self.sideband
        self.RabiExcitation.order = self.order
        self.RabiExcitation.att_729 = self.att_729

        # EP Add here manual freq correction
        # self.freq_729 = self.RabiExcitation.calc_frequency()
        # print('calculated frequency: ', self.freq_729)
        self.RabiExcitation.calc_frequency()
        self.freq_729 = 0

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.RabiExcitation.freq_729 = self.freq_729 + scan_value

        self.core.reset()
        self.TurnOffAll.sequence()
        self.StatePreparation.sequence()
        self.RabiExcitation.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)
