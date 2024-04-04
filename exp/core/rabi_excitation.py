from experiment_interface import ExperimentInterface
from artiq.experiment import EnvExperiment, NumberValue, kernel
from artiq.language.units import * 


class RepumpD(ExperimentInterface):
    def exp_devices(self): 
        self.dc.register_device('dds_729')
        
    def exp_parameters(self):
        self.pdb.register_parameter('RepumpD_freq_866',
                              NumberValue(default=80, unit='MHz'), 
                              group=self._name)
        self.pdb.register_parameter('RepumpD_att_866',
                              NumberValue(default=0, unit='dB'),
                              group=self._name)
        self.pdb.register_parameter('RepumpD_phase_854', 
                              NumberValue(default=0),
                              group=self._name)
        self.pdb.register_parameter('RepumpD_duration', 
                              NumberValue(default=0, unit='ms'),
                              group=self._name)

    @kernel
    def sequence(self):  
        self.root.dds_729.set_att(self.root.RepumpD_att_729)
        self.root.dds_729.set(self.root.RepumpD_freq_729, phase=self.root.RepumpD_phase_729)
        # delay(10 * ms)

        self.root.dds_729.sw.pulse(self.root.RepumpD_duration)