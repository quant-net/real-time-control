from core.experiment_interface import ExperimentInterface
from artiq.experiment import parallel
from artiq.language import *

class TurnOffAll(ExperimentInterface):
    laser_name = ['729', '397', '866', '854'] 

    def exp_devices(self): 
        for laser in self.laser_name:
            self.dc.register_device('dds_'+laser)

    @kernel
    def sequence(self):  
        with parallel:
            self.root.dds_397.sw.off()
            self.root.dds_729.sw.off()
            self.root.dds_866.sw.off()
            self.root.dds_854.sw.off()