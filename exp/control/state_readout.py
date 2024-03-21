from control.time_scanning import ExpScaffold 
from control.repump_D import RepumpD
from control.counter import PmtCounter
from artiq.experiment import EnvExperiment, NumberValue, parallel, kernel
from artiq.language.units import * 


class StateReadout(ExpScaffold, EnvExperiment):
    def exp_sequences(self):
        self.register_sequence(RepumpD(self))
        self.register_sequence(PmtCounter(self))
        
    def exp_scan_parameters(self):
        self.pdb.register_scan_param('test', 0,1,1)
        self.pdb.select_scan_param('test')

