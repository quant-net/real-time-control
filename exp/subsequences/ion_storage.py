from core.experiment_interface import ExperimentInterface, reimplement
from artiq.language.core import delay, kernel
from artiq.experiment import parallel
from artiq.language.units import *

class IonStorage(ExperimentInterface):
    @reimplement
    def exp_devices(self): 
        self.dm.register_device('dds_866')
        self.dm.register_device('dds_397')

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_397')

    @kernel
    def sequence(self): 

        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        delay(500*ns) # EP Use this after 'set' in kernel functions 

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        delay(500*ns) # EP Use this after 'set' in kernel functions 

        with parallel: 
            self.root.dds_397.sw.on() 
            self.root.dds_866.sw.on()