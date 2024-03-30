from core.experiment_interface import ExperimentInterface
from artiq.experiment import Experiment, NumberValue, parallel, kernel, delay
from artiq.language.units import * 


class StateReadout(ExperimentInterface):
    def exp_devices(self): 
        self.dc.register_device('dds_397')
        self.dc.register_device('dds_866')
             
    def exp_parameters(self):
        self.register_parameter('StateReadout_duration', 
                              NumberValue(default=0.001, unit='ms'))

    def exp_sequences(self):
        from subsequences.pmt_counter import PmtCounter
        from subsequences.repumpD import RepumpD
        self.register_sequence(PmtCounter(self))
        self.register_sequence(RepumpD(self))

        print(dir(self))
        print(dir(self.RepumpD))

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):

        self.core.break_realtime()
        self.root.dds_866.set_att(self.root.StateReadout_att_866)
        self.root.dds_866.set(self.root.StateReadout_freq_866)
        
        # TODO 
        # I have to put here some dalay otherwise I get RTIO underflow error
        delay(10 * ms)
        # self.dev.dds_397.set_att(self.dev.StateReadout_att_397)
        # self.dev.dds_397.set(self.dev.StateReadout_freq_397)    
        # delay(10 * ms)
        
        # with parallel:
        #     self.dev.dds_866.sw.pulse(self.dev.StateReadout_duration)
        #     self.dev.dds_397.sw.pulse(self.dev.StateReadout_duration)

        counts = self.root.PmtCounter.sequence(idx_scan_value, scan_value, idx_shot)
        
        #delay(10 * ms)
        #self.dev.RepumpD.sequence(idx_scan_value, scan_value, idx_shot)
        return counts