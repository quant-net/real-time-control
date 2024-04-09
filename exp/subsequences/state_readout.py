from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import NumberValue, parallel, kernel, delay
from artiq.language.units import * 
from subsequences.pmt_counter import PmtCounter
from subsequences.doppler_cooling import DopplerCooling


class StateReadout(ExperimentInterface): 
    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('readout_duration', 
                              NumberValue(default=1e-3, unit='us'))
        self.pm.register_parameter('additional_repump_duration', 
                              NumberValue(default=5e-6, unit='us'))
        self.pm.register_dds_defaults('dds_397')
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_854')
        
    @reimplement
    def exp_sequences(self):
        self.register_sequence(PmtCounter(self))
        self.register_sequence(DopplerCooling(self))

    @reimplement
    def exp_prepare(self): 
        total_duration = self.readout_duration + self.additional_repump_duration

        self.DopplerCooling.duration = self.readout_duration
        self.DopplerCooling.repumpers_duration = total_duration
        self.DopplerCooling.freq_397 = self.freq_397
        self.DopplerCooling.freq_866 = self.freq_866
        self.DopplerCooling.freq_854 = self.freq_854
        self.DopplerCooling.att_397 = self.att_397
        self.DopplerCooling.att_866 = self.att_866
        self.DopplerCooling.att_854 = self.att_854
        
        self.PmtCounter.readout_duration = self.readout_duration

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        with parallel: 
            self.DopplerCooling.sequence()
            counts = self.PmtCounter.sequence(idx_scan_value, scan_value, idx_shot)
        return counts