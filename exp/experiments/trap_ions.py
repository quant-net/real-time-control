from core.experiment_interface import reimplement
from core.experiment_interface import ExperimentInterface
from artiq.experiment import Experiment, kernel
from subsequences.ion_storage import IonStorage
from subsequences.turn_off_all import TurnOffAll


# EP NEEDS TO FIND A PURPOSE
class TrapIons(ExperimentInterface, Experiment): 
    @reimplement
    def exp_sequences(self):
        self.register_sequence(IonStorage(self))
        self.register_sequence(TurnOffAll(self))

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_397')
        self.pm.register_dds_defaults('dds_866')

    @reimplement
    def exp_prepare(self):
        self.IonStorage.freq_397 = self.freq_397
        self.IonStorage.freq_866 = self.freq_866
        self.IonStorage.att_397 = self.att_397
        self.IonStorage.att_866 = self.att_866

    @kernel 
    def sequence(self): 
        self.core.break_realtime()     
        # self.dm.init_DDS()
        
        self.TurnOffAll.sequence()
        self.IonStorage.sequence()