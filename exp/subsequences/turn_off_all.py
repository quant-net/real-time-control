from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import parallel, delay, kernel
from artiq.language.units import *

class TurnOffAll(ExperimentInterface):
    laser_name = ['729', '397', '866', '854'] 
    max_att = 10.0

    @reimplement
    def exp_devices(self): 
        for laser in self.laser_name:
            self.dc.register_device('dds_'+laser)

    @kernel
    def sequence(self):
        self.root.core.break_realtime()  
        with parallel:

            # EP: Uncomment these lines gives a collision error.  

            # self.root.dds_397.set()
            # self.root.dds_729.set()
            # self.root.dds_866.set()
            # self.root.dds_854.set()

            # self.root.dds_397.set_att(self.max_att)
            # self.root.dds_729.set_att(self.max_att)
            # self.root.dds_866.set_att(self.max_att)
            # self.root.dds_854.set_att(self.max_att)
            
            self.root.dds_397.sw.off()
            self.root.dds_729.sw.off()
            self.root.dds_866.sw.off()
            self.root.dds_854.sw.off()
        
        delay(10*ms)