from control.exp_scaffold import ExpScaffold 
from artiq.experiment import EnvExperiment, kernel, NumberValue, delay
from artiq.language.units import * 


class DdsOutput(ExpScaffold, EnvExperiment):
    def exp_devices(self): 
        self.dc.register_device('dds_397')

    def exp_parameters(self):
        self.pdb.register_param('DdsOutput_freq_397',
                              NumberValue(default=80, unit='MHz'), 
                              group=self._name)
        self.pdb.register_param('DdsOutput_att_397',
                              NumberValue(default=0, unit='dB'),
                              group=self._name)

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):  
        self.dev.dds_397.set_att(self.dev.DdsOutput_att_397)
        self.dev.dds_397.set(self.dev.DdsOutput_freq_397)
        delay(10 * ms)

        self.dev.dds_397.sw.on()

        return 0 