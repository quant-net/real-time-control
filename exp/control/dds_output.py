from experiment_interface import ExperimentInterface 
from artiq.experiment import EnvExperiment, kernel, NumberValue, delay
from parameter_defaults import *
from artiq.language.units import * 


class DdsOutput(ExperimentInterface, EnvExperiment):
    laser_name = ['729', '397', '866', '854'] 

    def exp_devices(self): 
        for laser in self.laser_name:
            self.dc.register_device('dds_'+laser)

    def exp_parameters(self):
        for laser in self.laser_name:
            self.pdb.register_parameter('freq_'+laser,
                                NumberValue(default=80, unit='MHz'))
            self.pdb.register_parameter('att_'+laser,
                                NumberValue(default=0, unit='dB'))
            self.pdb.register_parameter('on_off_'+laser,
                                on_off)

    @kernel
    def sequence(self):   
        self.core.break_realtime()     
        self.dc.init_DDS()
        delay(10*ms)

        self.dds_866.set(self.freq_866)
        self.dds_866.set_att(self.att_866)
        delay(10*ms)
        if(self.on_off_866): 
            self.dds_866.sw.on()
        else:
            self.dds_866.sw.off()

        self.dds_397.set(self.freq_397)
        self.dds_397.set_att(self.att_397)
        delay(10*ms)
        if(self.on_off_397): 
            self.dds_397.sw.on()
        else:
            self.dds_397.sw.off()

        self.dds_729.set(self.freq_729)
        self.dds_729.set_att(self.att_729)
        delay(10*ms)
        if(self.on_off_729): 
            self.dds_729.sw.on()
        else:
            self.dds_729.sw.off()

        self.dds_854.set(self.freq_854)
        self.dds_854.set_att(self.att_854)
        delay(10*ms)
        if(self.on_off_854): 
            self.dds_854.sw.on()
        else:
            self.dds_854.sw.off()
