#from core.experiment_interface import * 
#from artiq.experiment import EnvExperiment, kernel, delay
#from core.parameter_defaults import *
#from artiq.language.units import * 
from artiq.experiment import *


#class TTLOutControls(ExperimentInterface, EnvExperiment):
class TTLOutControls(EnvExperiment):
    # ttl_out_names = ['TDC']
    
    def build(self):
        self.setattr_device('core')
        self.setattr_device('ttl6')
    # @reimplement
    # def exp_devices(self): 

    #     for ttl in self.ttl_out_names:
    #         self.dm.register_device(ttl)
    #         print(ttl)

    # @reimplement
    # def exp_parameters(self):
    #     for ttl in self.ttl_out_names:
    #         self.pm.register_parameter(f"toggle_{ttl}", BooleanValue(default=False))

    @kernel
    def run(self):
        print('here')

        #self.TDC.output()
        #if self.toggle_TDC:
        #    self.TDC.pulse(1*s)

        self.core.break_realtime()
        for _ in range(50000):
            self.ttl6.pulse(5*us)
            delay(1*us)
