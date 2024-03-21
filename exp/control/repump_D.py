from control.time_scanning import ExpScaffold 
from artiq.experiment import NumberValue, parallel, kernel
from artiq.language.units import * 


class RepumpD(ExpScaffold):
    def exp_devices(self): 
        self.dc.register_device('dds_866')
        self.dc.register_device('dds_854')

    def exp_parameters(self):
        self.pdb.register_param('freq_866',
                              NumberValue(default=80, unit='MHz'), 
                              group=self._name)
        self.pdb.register_param('att_866',
                              NumberValue(default=0, unit='dB'),
                              group=self._name)
        self.pdb.register_param('duration_866', 
                              NumberValue(default=0, unit='ms'),
                              group=self._name)
        self.pdb.register_param('freq_854', 
                              NumberValue(default=80, unit='MHz'),
                              group=self._name)
        self.pdb.register_param('att_854', 
                              NumberValue(default=0, unit='dB'),
                              group=self._name)
        self.pdb.register_param('duration_854', 
                              NumberValue(default=0, unit='ms'),
                              group=self._name)
    
    @kernel
    def run_before_scan(self):
        self.dds_866.set_att(self.att_866)
        self.dds_866.set(self.freq_866)
        self.dds_854.set_att(self.att_854)
        self.dds_854.set(self.freq_854)

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):  
        with parallel: 
            self.dds_866.sw.pulse(self.duration_866)
            self.dds_854.sw.pulse(self.duration_854)