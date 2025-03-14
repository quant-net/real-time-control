from core.experiment_interface import * 
from artiq.experiment import EnvExperiment, kernel, delay
from core.parameter_defaults import *
from artiq.language.units import * 

class WaitTime(ExperimentInterface, EnvExperiment):

    @reimplement
    def exp_devices(self): 
        self.dm.register_device('dds_854')
    
    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_854', False)
        self.pm.register_parameter('wait_time', NumberValue(60, 's'))

    @kernel
    def sequence(self):
        self.core.break_realtime()     

        self.root.dds_854.set_att(30*dB)
        self.root.dds_854.set(80e6)

        self.root.dds_854.sw.pulse(self.wait_time)
        
