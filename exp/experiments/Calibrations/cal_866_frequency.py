from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel
from subsequences.state_readout import StateReadout
from subsequences.doppler_cooling import DopplerCooling
from subsequences.ion_storage import IonStorage
from artiq.language.units import * 
import numpy as np

class Cal866Freq(Scan, Experiment): 

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('frequency_866', 0, 'MHz',
                                     70.e6, 90.e6, 30)            
        
    @reimplement
    def exp_prepare(self):
        self.x_label = '866 Frequency' 
        self.x_units = 'MHz' 
        self.x_scale = 1.e6

        # Override parameters 
        self.StateReadout.readout_mode = 'pmt_total_counts'
        self.StateReadout.readout_duration = 100*ms 
        self.StateReadout.exp_per_point = 1

    @kernel
    def run_before_scan_value(self, idx_scan_value, scan_value):
        # EP I need a local copy of the current database to access the results. 
        # Can't call self.root.dataset.get(...) in kernel function.

        # Check if the freq is too high 
        # if idx_scan_value:
            # print(self.root.dataset.key('stats.results'))
        pass

    @kernel 
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.StateReadout.SPExcitation.RepumpD.freq_866 = scan_value
        counts = self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)
        return counts 

    @reimplement 
    def exp_analyze(self):
        x, y = self.results() 
        max_idx = np.where(y == max(y))[0][0]

        self.logger.info(f'New 866 frequency is {x[max_idx]}')

        # Update parameter value in parameter database
        # EP Not ideal. It builds DC and SR just to save the parameters.  
        self.pm.db.update_single_parameter('freq_866', x[max_idx], IonStorage(self))  
        self.pm.db.update_single_parameter('freq_866', x[max_idx], DopplerCooling(self))  
        self.pm.db.update_single_parameter('freq_866', x[max_idx], StateReadout(self))