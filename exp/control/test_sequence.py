from control.time_scanning import ExpScaffold 
from artiq.experiment import EnvExperiment, NumberValue, parallel, kernel
from artiq.language.units import * 


class TestSequence(ExpScaffold, EnvExperiment):
    def exp_sequences(self):
        pass

    def exp_devices(self): 
        pass 

    def exp_parameters(self):
        pass

    def exp_scan_parameters(self): 
        self.pdb.register_scan_param('test', 0, 1, 10)
        self.pdb.select_scan_param('test')

    def prepare(self): 
        print(self.dc.ad9910_sw_devices)

    @kernel
    def run_before_scan(self):
        pass 

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):  
        return idx_scan_value

