from core.experiment_interface import *
from artiq.experiment import NumberValue, kernel, delay
from artiq.language.units import * 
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
        self.pm.register_parameter('duration', NumberValue(100, 'us'))
        self.pm.register_parameter('repumper_extra_duration', NumberValue(5, 'us'))

    @reimplement
    def exp_prepare(self):
        self.SPExcitation.duration = self.duration
        self.SPExcitation.RepumpD.duration = self.duration + self.repumper_extra_duration
        
        self.SPExcitation.att_397 = self.att_397
        self.SPExcitation.freq_397 = self.freq_397
        self.SPExcitation.RepumpD.att_866 = self.att_866
        self.SPExcitation.RepumpD.freq_866 = self.freq_866
        self.SPExcitation.RepumpD.att_854 = self.att_854
        self.SPExcitation.RepumpD.freq_854 = self.freq_854

    @kernel
    def sequence(self):
        self.SPExcitation.sequence()