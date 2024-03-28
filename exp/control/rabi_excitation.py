from control.exp_scaffold import ExpScaffold
from artiq.experiment import NumberValue, kernel
from artiq.language.units import * 


class RepumpD(ExpScaffold):
    def exp_devices(self): 
        self.dc.register_device('dds_729')
        
    def exp_parameters(self):
        self.pdb.register_param('RepumpD_freq_866',
                              NumberValue(default=80, unit='MHz'), 
                              group=self._name)
        self.pdb.register_param('RepumpD_att_866',
                              NumberValue(default=0, unit='dB'),
                              group=self._name)
        self.pdb.register_param('RepumpD_phase_854', 
                              NumberValue(default=0),
                              group=self._name)
        self.pdb.register_param('RepumpD_duration', 
                              NumberValue(default=0, unit='ms'),
                              group=self._name)

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):  
        self.dev.dds_729.set_att(self.dev.RepumpD_att_729)
        self.dev.dds_729.set(self.dev.RepumpD_freq_729, phase=self.dev.RepumpD_phase_729)
        # delay(10 * ms)

        self.dev.dds_729.sw.pulse(self.dev.RepumpD_duration)