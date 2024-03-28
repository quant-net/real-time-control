from control.exp_scaffold import ExpScaffold
from artiq.experiment import NumberValue, parallel, kernel, delay
from artiq.language.units import * 


class DopplerCooling(ExpScaffold):
    def exp_devices(self): 
        self.dc.register_device('dds_866')
        self.dc.register_device('dds_397')
        
    def exp_parameters(self):
        self.pdb.register_param('DopplerCooling_freq_866',
                              NumberValue(default=80, unit='MHz'), 
                              group=self._name)
        self.pdb.register_param('DopplerCooling_att_866',
                              NumberValue(default=0, unit='dB'),
                              group=self._name)
        self.pdb.register_param('DopplerCooling_freq_397', 
                              NumberValue(default=80, unit='MHz'),
                              group=self._name)
        self.pdb.register_param('DopplerCooling_att_397', 
                              NumberValue(default=0, unit='dB'),
                              group=self._name)
        self.pdb.register_param('DopplerCooling_duration', 
                              NumberValue(default=0, unit='ms'),
                              group=self._name)
        self.pdb.register_param('DopplerCooling_repump_additional_duration', 
                              NumberValue(default=0, unit='ms'),
                              group=self._name)

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):  
        self.dev.dds_866.set_att(self.dev.DopplerCooling_att_866)
        self.dev.dds_866.set(self.dev.DopplerCooling_freq_866)
        # delay(10 * ms)
        self.dev.dds_394.set_att(self.dev.DopplerCooling_att_394)
        self.dev.dds_394.set(self.dev.DopplerCooling_freq_394)
        # delay(10 * ms)

        total_time = self.dev.DopplerCooling_repump_additional_duration + self.dev.DopplerCooling_duration

        with parallel: 
            self.dev.dds_397.sw.pulse(self.dev.DopplerCooling_duration)
            self.dev.dds_866.sw.pulse(total_time)