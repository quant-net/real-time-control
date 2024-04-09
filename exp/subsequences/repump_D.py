from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import NumberValue, parallel, kernel, delay
from artiq.language.units import * 


class RepumpD(ExperimentInterface):
    @reimplement
    def exp_devices(self): 
        self.dm.register_device('dds_866')
        self.dm.register_device('dds_854')
        
    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('duration', 
                              NumberValue(default=0, unit='ms'))
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_854')

    @kernel
    def sequence(self):  
        # delay(10 * ns) 
        self.core.break_realtime()
        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        self.root.dds_854.set_att(self.att_854)
        self.root.dds_854.set(self.freq_854)

        with parallel: 
            self.root.dds_866.sw.pulse(self.duration)
            self.root.dds_854.sw.pulse(self.duration)