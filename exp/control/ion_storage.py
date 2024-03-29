from experiment_interface import ExperimentInterface
from artiq.experiment import NumberValue, parallel
from artiq.language import *

class IonStorage(ExperimentInterface):
    def exp_devices(self): 
        self.dc.register_device('dds_866')
        self.dc.register_device('dds_397')
        
    def exp_parameters(self):
        self.pdb.register_parameter('freq_866',
                              NumberValue(default=80, unit='MHz'), 
                              group=self._name)
        self.pdb.register_parameter('att_866',
                              NumberValue(default=0, unit='dB'),
                              group=self._name)
        self.pdb.register_parameter('freq_397', 
                              NumberValue(default=80, unit='MHz'),
                              group=self._name)
        self.pdb.register_parameter('att_397', 
                              NumberValue(default=0, unit='dB'),
                              group=self._name)

    @kernel
    def sequence(self):  
        self.root.dds_866.set_att(self.root.IonStorage_att_866)
        self.root.dds_866.set(self.root.IonStorage_freq_866)
        # delay(10 * ms)
        self.root.dds_397.set_att(self.root.IonStorage_att_394)
        self.root.dds_397.set(self.root.IonStorage_freq_394)
        # delay(10 * ms)

        with parallel: 
            self.root.dds_397.sw.on() 
            self.root.dds_866.sw.on()