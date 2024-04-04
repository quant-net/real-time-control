from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import NumberValue, parallel, kernel, delay
from artiq.language.units import * 


class RepumpD(ExperimentInterface):
    @reimplement
    def exp_devices(self): 
        self.dc.register_device('dds_866')
        self.dc.register_device('dds_854')
        
    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('duration', 0) 
        self.pm.register_dds_defaults('dds_866', on_gui=False)
        self.pm.register_dds_defaults('dds_854', on_gui=False)

    @kernel
    def sequence(self):  
        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        # delay(10 * ms)
        self.root.dds_854.set_att(self.att_854)
        self.root.dds_854.set(self.freq_854)
        # delay(10 * ms)

        with parallel: 
            self.root.dds_866.sw.pulse(self.duration)
            self.root.dds_854.sw.pulse(self.duration)