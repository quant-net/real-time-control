from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout

class ExpTest(Scan, Experiment): 
    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))
        self.register_sequence(StatePreparation(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('index', 0, '', 0, 1, 10)

        self.enable_ion_storage = True 
        self.enable_turn_off_all = True
    
    @kernel 
    def sequence(self, idx_scan_value, scan_value, idx_shot): 
        # self.StatePreparation.sequence()
        counts = self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)    
        return counts 