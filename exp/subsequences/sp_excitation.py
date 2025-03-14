from core.experiment_interface import *
from artiq.experiment import parallel, kernel
from artiq.language.units import * 
from subsequences.repump_D import RepumpD


class SPExcitation(ExperimentInterface):
    @reimplement
    def exp_devices(self): 
        self.dm.register_device('dds_397')

    @reimplement
    def exp_sequences(self):
        self.register_sequence(RepumpD(self))

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_397', on_gui=False)
        self.pm.register_parameter('duration', 0.)

    @kernel
    def sequence(self):
        self.root.dds_397.set(frequency=self.freq_397)         
        delay(500*ns) # EP Use this after 'set' in kernel functions       
        self.root.dds_397.set_att(self.att_397)
        
        with parallel: # EP this is necessary
            self.root.dds_397.sw.pulse(self.duration)
            self.RepumpD.sequence()