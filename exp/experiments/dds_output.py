from core.experiment_interface import * 
from artiq.experiment import EnvExperiment, kernel, delay
from core.parameter_defaults import *
from artiq.language.units import * 

class DdsOutput(ExperimentInterface, EnvExperiment):
    laser_name = ['729', '397', '866', '854'] 

    @reimplement
    def exp_devices(self): 
        for laser in self.laser_name:
            self.dm.register_device('dds_'+laser)

    @reimplement
    def exp_parameters(self):
        for laser in self.laser_name:
            self.pm.register_dds_defaults('dds_'+laser)
            self.pm.register_parameter('on_off_'+laser, on_off)

    # @reimplement
    # def exp_prepare(self):
    #     print('prep')
    #     print(dir(self.dds_866))
    #     print(dir(self.ttl_866))
    #     print(dir(self))
    #     print('prep')

    @kernel
    def run(self):
        self.core.break_realtime()     
        self.dm.init_DDS()

        self.dds_866.set_frequency(self.freq_866)
        # self.dds_866.set_att(self.att_866)
        # if(self.on_off_866): 
        #     self.ttl_866.on()
        # else:
        #     self.ttl_866.off()

        # self.dds_397.set_frequency(self.freq_397)
        # self.dds_397.set_att(self.att_397)
        # if(self.on_off_397): 
        #     self.dds_397.sw.on()
        # else:
        #     self.dds_397.sw.off()

        # self.dds_729.set_frequency(self.freq_729)
        # self.dds_729.set_att(self.att_729)
        # if(self.on_off_729): 
        #     self.dds_729.sw.on()
        # else:
        #     self.dds_729.sw.off()

        # self.dds_854.set_frequency(self.freq_854)
        # self.dds_854.set_att(self.att_854)
        # if(self.on_off_854): 
        #     self.dds_854.sw.on()
        # else:
        #     self.dds_854.sw.off()
