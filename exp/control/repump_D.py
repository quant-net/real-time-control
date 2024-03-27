from control.exp_scaffold import ExpScaffold
from artiq.experiment import NumberValue, parallel, kernel, delay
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
        self.pdb.register_param('freq_854', 
                              NumberValue(default=80, unit='MHz'),
                              group=self._name)
        self.pdb.register_param('att_854', 
                              NumberValue(default=0, unit='dB'),
                              group=self._name)
        self.pdb.register_param('duration', 
                              NumberValue(default=0, unit='ms'),
                              group=self._name)

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):  
        self.dev.dds_866.set_att(self.dev.att_866)
        self.dev.dds_866.set(self.dev.freq_866)
        # delay(10 * ms)
        self.dev.dds_854.set_att(self.dev.att_854)
        self.dev.dds_854.set(self.dev.freq_854)
        # delay(10 * ms)

        with parallel: 
            self.dev.dds_866.sw.pulse(self.dev.duration)
            self.dev.dds_854.sw.pulse(self.dev.duration)