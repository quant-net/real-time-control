from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel


class ExpTest(Scan, Experiment): 
    @reimplement
    def exp_sequences(self):
        from subsequences.state_readout import StateReadout
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('index', 0, 0, 1, 10)

        self.enable_ion_storage = False 
        self.enable_turn_off_all = False 
    
    @kernel 
    def sequence(self, idx_scan_value, scan_value, idx_shot): 
        counts = self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)    
        return counts 