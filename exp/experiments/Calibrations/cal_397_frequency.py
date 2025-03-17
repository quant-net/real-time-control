from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel
from subsequences.state_readout import StateReadout
from subsequences.doppler_cooling import DopplerCooling
from artiq.language.units import * 
import numpy as np

class Cal397Freq(Scan, Experiment): 

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('freq_397', 0, 'MHz',
                                     150.e6, 220.e6, 20)            
        
    @reimplement
    def exp_prepare(self):
        self.x_label = '397 Frequency' 
        self.x_units = 'MHz' 
        self.x_scale = 1.e6

        # Override parameters 
        self.StateReadout.readout_mode = 'pmt_total_counts'
        self.StateReadout.readout_duration = 100.0*ms 
        self.StateReadout.exp_per_point = 1

    @kernel 
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.StateReadout.SPExcitation.freq_397 = scan_value
        counts = self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)
        return counts 

    @reimplement 
    def exp_analyze(self):
        x, y = self.results() 
        baseline = np.mean(y[:3])
        y_off = y - baseline
        idx = 0 
        target = max(y_off)*.5
        while y_off[idx] < target and idx < len(y):
            idx += 1

        self.logger.info(f'New 397 frequency is {x[idx]}')

        # Update parameter value in parameter database
        # EP Not ideal. It builds DC and SR just to save the parameters.  
        self.pm.db.update_single_parameter('freq_397', x[idx], DopplerCooling(self))  
        self.pm.db.update_single_parameter('freq_397', x[idx], StateReadout(self))
