from control.time_scanning import ExpScaffold, kernel 
from artiq.experiment import EnvExperiment
from artiq.language.units import * 
from datasets.scan_model import ScanModel
import random

class TestSequence(ExpScaffold, EnvExperiment):
    def exp_sequences(self):
        pass

    def exp_devices(self): 
        pass 

    def exp_parameters(self):
        self.n_shots = 10

    def exp_scan_parameters(self): 
        self.pdb.register_scan_param('test', 0, 1, 10)
        self.pdb.select_scan_param('test')

    def prepare(self): 
        self.register_dataset(
            ScanModel(self, namespace = 'prova_ciao', plot_title='lalala'))

    @kernel
    def run_before_scan(self):
        pass 

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):  
        return idx_scan_value *idx_shot

    def cleanup(self):
        print(self.n_scan_values)
        print(self.n_shots)
        print(self._data)