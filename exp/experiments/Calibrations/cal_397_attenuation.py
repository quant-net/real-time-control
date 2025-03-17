from core.experiment_interface import ExperimentInterface, reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel, delay
from subsequences.state_readout import StateReadout
from subsequences.doppler_cooling import DopplerCooling
from artiq.language.units import * 
import numpy as np

class Cal397AttenuationSinglePoint(ExperimentInterface):
    
    enable_mutating = False

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_prepare(self):
        # Override parameters 
        self.StateReadout.readout_mode = 'pmt_total_counts'
        self.StateReadout.readout_duration = 100.0*ms 
        self.StateReadout.exp_per_point = 1

        self.photon_counts = 0

    @kernel 
    def sequence(self): 
        self.photon_counts = self.StateReadout.sequence(0, 0, 0)

class Cal397AttenuationSinglePointNoRepumpers(ExperimentInterface):
    
    enable_mutating = False

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_prepare(self):
        # Override parameters 
        self.StateReadout.readout_mode = 'pmt_total_counts'
        self.StateReadout.readout_duration = 100.0*ms 
        self.StateReadout.exp_per_point = 1

        self.photon_counts = 0

    @kernel 
    def sequence(self):
        duration = self.StateReadout.SPExcitation.RepumpD.duration
        self.StateReadout.SPExcitation.RepumpD.duration = 0.
        self.photon_counts = self.StateReadout.sequence(0, 0, 0)
        self.StateReadout.SPExcitation.RepumpD.duration = duration


class Cal397Att(Scan, Experiment):

    @reimplement
    def exp_sequences(self):
        self.register_sequence(Cal397AttenuationSinglePoint(self))
        self.register_sequence(Cal397AttenuationSinglePointNoRepumpers(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('att_397', 0, 'dB',
                                     30, 18, 25)
        
    @reimplement
    def exp_prepare(self):
        self.x_label = '397 Attenuation' 
        self.x_units = 'dB' 
        self.x_scale = 1

    @kernel 
    def sequence(self, idx_scan_value, scan_value, idx_shot): 
        self.Cal397AttenuationSinglePoint.StateReadout.SPExcitation.att_397 = scan_value
        self.Cal397AttenuationSinglePointNoRepumpers.StateReadout.SPExcitation.att_397 = scan_value
        
        self.Cal397AttenuationSinglePoint.sequence()
        delay(100*us)
        self.Cal397AttenuationSinglePointNoRepumpers.sequence()

        result = self.Cal397AttenuationSinglePoint.photon_counts - self.Cal397AttenuationSinglePointNoRepumpers.photon_counts

        return result 

    @reimplement 
    def exp_analyze(self):
        x, y = self.results()
        y_max = max(y)     
        idx_max = np.where(y == y_max)[0][0]
        idx = 0 
        target = y_max*.33
        while y[idx] < target and idx < len(y):
            idx += 1

        self.logger.info(f'New 397 atts are {x[idx]} and {x[idx_max]}')

        # Update parameter value in parameter database
        # EP Not ideal. It builds DC and SR just to save the parameters.  
        
        self.pm.db.update_single_parameter('att_397', x[idx], DopplerCooling(self))  
        self.pm.db.update_single_parameter('att_397', x[idx_max], StateReadout(self))