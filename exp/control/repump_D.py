from experiment_interface import ExperimentInterface
from artiq.experiment import NumberValue, parallel, kernel, delay
from artiq.language.units import * 


class RepumpD(ExperimentInterface):
    def exp_devices(self): 
        self.dc.register_device('dds_866')
        self.dc.register_device('dds_854')
        
    def exp_parameters(self):
        self.pdb.register_param('freq_866',
                              NumberValue(default=80, unit='MHz'), 
                              group=self.name)
        self.pdb.register_param('att_866',
                              NumberValue(default=0, unit='dB'),
                              group=self.name)
        self.pdb.register_param('freq_854', 
                              NumberValue(default=80, unit='MHz'),
                              group=self.name)
        self.pdb.register_param('att_854', 
                              NumberValue(default=0, unit='dB'),
                              group=self.name)
        self.pdb.register_param('duration', 
                              NumberValue(default=0, unit='ms'),
                              group=self.name)

    @kernel
    def sequence(self):  
        self.root.dds_866.set_att(self.root.att_866)
        self.root.dds_866.set(self.root.freq_866)
        # delay(10 * ms)
        self.root.dds_854.set_att(self.root.att_854)
        self.root.dds_854.set(self.root.freq_854)
        # delay(10 * ms)

        with parallel: 
            self.root.dds_866.sw.pulse(self.root.duration)
            self.root.dds_854.sw.pulse(self.root.duration)