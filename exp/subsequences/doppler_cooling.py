from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import NumberValue, kernel
from subsequences.sp_excitation import SPExcitation

__author__ = 'Elia Perego, You-Wei Cheah'


class DopplerCooling(ExperimentInterface):

    @reimplement
    def exp_sequences(self):
        self.register_sequence(SPExcitation(self))

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_397')
        self.pm.register_dds_defaults('dds_854')
        self.pm.register_dds_defaults('dds_866')

        self.pm.register_parameter('duration', NumberValue(200.e-6, 'us'))
        self.pm.register_parameter('additional_repump_duration',
                                   NumberValue(100.e-6, 'us'))

    @reimplement
    def exp_prepare(self):
        # Assign values to not-scannable parameters
        self.SPExcitation.duration = self.duration
        self.SPExcitation.additional_repump_duration = \
            self.additional_repump_duration

        self.SPExcitation.att_397 = self.att_397
        self.SPExcitation.freq_397 = self.freq_397

        self.SPExcitation.att_854 = self.att_854
        self.SPExcitation.freq_854 = self.freq_854

        self.SPExcitation.att_866 = self.att_866
        self.SPExcitation.freq_866 = self.freq_866

    @kernel
    def sequence(self):
        self.SPExcitation.sequence()
