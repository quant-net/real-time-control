from core.experiment_interface import ExperimentInterface 
from artiq.experiment import EnvExperiment, kernel, delay
from core.parameter_defaults import *
from artiq.language.units import * 


class asd(EnvExperiment): 
    def build(self): 
        self.setattr_device('urukul0_ch0')
        self.setattr_device('core')


    @kernel
    def run(self): 
        self.urukul0_ch0.set()
        print('asd')

# class DdsOutput(ExperimentInterface, EnvExperiment):
#     laser_name = ['729', '397', '866', '854'] 

#     def exp_devices(self): 
#         # for laser in self.laser_name:
#         #     self.dc.register_device('dds_'+laser)


#     def exp_parameters(self):
#         for laser in self.laser_name:
#             self.register_parameter('on_off_'+laser, on_off)

#     def exp_prepare(self): 
#         print('asd')
#         print(dir(self))

#     @kernel
#     def run(self):  
#         self.dds_397.set()

        # self.core.break_realtime()     
        # self.dc.init_DDS()
        # delay(10*ms)

        # self.dds_866.set(self.freq_866)
        # self.dds_866.set_att(self.att_866)
        # delay(10*ms)
        # if(self.on_off_866): 
        #     self.dds_866.sw.on()
        # else:
        #     self.dds_866.sw.off()

        # self.dds_397.set(self.freq_397)
        # self.dds_397.set_att(self.att_397)
        # delay(10*ms)
        # if(self.on_off_397): 
        #     self.dds_397.sw.on()
        # else:
        #     self.dds_397.sw.off()

        # self.dds_729.set(self.freq_729)
        # self.dds_729.set_att(self.att_729)
        # delay(10*ms)
        # if(self.on_off_729): 
        #     self.dds_729.sw.on()
        # else:
        #     self.dds_729.sw.off()

        # self.dds_854.set(self.freq_854)
        # self.dds_854.set_att(self.att_854)
        # delay(10*ms)
        # if(self.on_off_854): 
        #     self.dds_854.sw.on()
        # else:
        #     self.dds_854.sw.off()