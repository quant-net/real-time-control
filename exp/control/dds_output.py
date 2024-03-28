from control.exp_scaffold import ExpScaffold 
from artiq.experiment import EnvExperiment, kernel, NumberValue, EnumerationValue, delay
from parameter_defaults import *
from artiq.language.units import * 


class DdsOutput(ExpScaffold, EnvExperiment):
    laser_name = ['729', '397', '866', '854'] 

    def exp_devices(self): 
        for laser in self.laser_name:
            self.dc.register_device('dds_'+laser)

    def exp_parameters(self):
        for laser in self.laser_name:
            self.pdb.register_param('freq_'+laser,
                                NumberValue(default=80, unit='MHz'))
            self.pdb.register_param('att_'+laser,
                                NumberValue(default=0, unit='dB'))
            self.pdb.register_param('on_off_'+laser,
                                on_off)
    
    # def prepare(self):
    #     # for laser in self.laser_name:
    #     #     dds = getattr(self.dev, 'dds_'+laser)
    #     #     freq = getattr(self.dev, 'freq_'+laser)
    #     #     att = getattr(self.dev, 'att_'+laser)
    #     #     dds.set_att(freq)
    #     #     dds.set_att_att(att)
    #     #     delay(10 * ms)



    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):  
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

        # for laser in self.laser_name:
        #     dds = getattr(self, 'dds_'+laser)
        #     if getattr(self, 'on_off_'+laser):
        #         dds.sw.on()
        #     else: 
        #         dds.sw.off()

        return 0