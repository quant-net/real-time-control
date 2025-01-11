from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel, NumberValue, delay
from subsequences.rabi_excitation import RabiExcitation
from subsequences.empty_sequence import EmptySequence
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout
from subsequences.turn_off_all import TurnOffAll
from subsequences.trap_frequencies import TrapFrequencies
# from subsequences.ion_storage import IonStorage


class Ramsey(Scan, Experiment):
    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))
        self.register_sequence(EmptySequence(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(TurnOffAll(self))

    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('order',
                                   NumberValue(0, type='int', precision=0,
                                               scale=1, step=1))
        self.pm.register_parameter('duration',
                                   NumberValue(default=5e-6, unit='us'))
        self.pm.register_parameter('att_729', NumberValue(0, 'dB'))
        self.register_scan_parameter('repetitions', 0, '', 0, 10, 10)

        RabiExcitation.register_729_carrier(self.pm)
        TrapFrequencies.register_trap_sideband(self.pm)
        # self.pm.db.save_registered_parameters(self)

        self.enable_ion_storage = False
        self.enable_turn_off_all = False

    @reimplement
    def exp_prepare(self):
        self.x_label = 'Repetitions'
        self.x_units = ''
        self.x_scale = 1

        self.RabiExcitation.freq_729 = self.RabiExcitation.calc_frequency()
        self.RabiExcitation.duration = self.duration
        self.RabiExcitation.carrier = self.carrier
        self.RabiExcitation.sideband = self.sideband
        self.RabiExcitation.order = self.order
        self.RabiExcitation.att_729 = self.att_729

    @kernel
    def run_before_scan_value(self, idx_scan_value, scan_value):
        delay(30.)

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.TurnOffAll.sequence()
        self.StatePreparation.sequence()

        self.RabiExcitation.sequence()
        delay(100e-6)
        self.RabiExcitation.sequence()

        counts = self.StateReadout.sequence(
            idx_scan_value, scan_value, idx_shot)

        self.IonStorage.sequence()

        return counts
