from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import NumberValue, parallel, kernel
from artiq.language.units import *
from subsequences.rabi_excitation import RabiExcitation
from subsequences.trap_frequencies import TrapFrequencies
from subsequences.repump_D import RepumpD


class OpticalPumping(ExperimentInterface):
    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('att_729', NumberValue(0, 'dB'))
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_854')
        self.pm.register_parameter('duration',
                                   NumberValue(default=5e-6, unit='us'))
        self.pm.register_parameter('additional_repump_duration',
                                   NumberValue(default=5e-6, unit='us'))
        self.pm.register_parameter('order',
                                   NumberValue(0, type='int',
                                               precision=0, scale=1, step=1))

        RabiExcitation.register_729_carrier(self.pm)
        TrapFrequencies.register_trap_sideband(self.pm)
        # self.pm.db.save_registered_parameters(self)

    @reimplement
    def exp_sequences(self):
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(RepumpD(self))

    @reimplement
    def exp_prepare(self):
        self.RabiExcitation.duration = self.duration
        self.RabiExcitation.carrier = self.carrier
        self.RabiExcitation.sideband = self.sideband
        self.RabiExcitation.order = self.order
        self.RabiExcitation.att_729 = self.att_729

        total_duration = self.duration + self.additional_repump_duration
        self.RepumpD.duration = total_duration
        self.RepumpD.freq_866 = self.freq_866
        self.RepumpD.freq_854 = self.freq_854
        self.RepumpD.att_866 = self.att_866
        self.RepumpD.att_854 = self.att_854

    @kernel
    def sequence(self):
        with parallel:
            self.RabiExcitation.sequence()
            self.RepumpD.sequence()
