from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import NumberValue, kernel
from subsequences.sp_excitation import SPExcitation


class DopplerCooling(ExperimentInterface):

    @reimplement
    def exp_sequences(self):
        self.register_sequence(SPExcitation(self))

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_854')
        self.pm.register_dds_defaults('dds_397')
        # self.pm.register_parameter('duration', NumberValue(100, 'us'))
        self.pm.register_parameter('duration', NumberValue(3000, 'us'))
        self.pm.register_parameter('repumper_extra_duration',
                                   NumberValue(5, 'us'))

    @reimplement
    def exp_prepare(self):

        self.SPExcitation.duration = self.duration
        self.SPExcitation.repumper_extra_duration = \
            self.repumper_extra_duration

        self.SPExcitation.att_397 = self.att_397
        self.SPExcitation.freq_397 = self.freq_397

        self.SPExcitation.att_866 = self.att_866
        self.SPExcitation.freq_866 = self.freq_866

        self.SPExcitation.att_854 = self.att_854
        self.SPExcitation.freq_854 = self.freq_854

    @kernel
    def sequence(self):
        self.SPExcitation.sequence()
