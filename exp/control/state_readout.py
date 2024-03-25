from control.time_scanning import ExpScaffold 
from control.repump_D import RepumpD
from control.counter import PmtCounter
from artiq.experiment import EnvExperiment, NumberValue, parallel, kernel
from artiq.language.units import * 


class StateReadout(ExpScaffold, EnvExperiment):
    def exp_devices(self): 
        self.dc.register_device('dds_397')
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
    
    def exp_scan_parameters(self):
        self.pdb.register_scan_param('test', 0,1,1)
        self.pdb.select_scan_param('test')
        
    def exp_sequences(self):
        self.register_sequence(PmtCounter(self))
        self.register_sequence(RepumpD(self))
        
    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.dds_866.set_att(self.att_866)
        self.dds_866.set(self.freq_866)
        self.dds_397.set_att(self.att_397)
        self.dds_397.set(self.freq_397)    
        
        with parallel:
            self.dds_866.sw.pulse(self.duration)
            self.dds_397.sw.pulse(self.duration)
            counts = self.PmtCounter.sequence()
            
        self.RepumpD.sequence()
        return counts