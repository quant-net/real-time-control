from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import Experiment, NumberValue, kernel, delay
from artiq.language.units import ms 
from artiq.language.core import now_mu

from datasets.test_model import TestModel
import numpy as np


# TODO THIS IS NOT WORKING AS INTENDED!
class RealtimePmt(ExperimentInterface, Experiment):
    n_x_values = np.int32(10000)
    
    @reimplement    
    def exp_devices(self): 
        self.dm.register_device('PMT')

    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('readout_time', NumberValue(default=0.1, step=1, unit='ms'))
        
    @reimplement
    def exp_prepare(self):
        self.register_dataset(TestModel(self, 
                                        namespace='realtime_PMT', 
                                        mirror=False, 
                                        broadcast=True, 
                                        save=False, 
                                        enable_statistics = False, 
                                        enable_histograms = False))

    @kernel
    def sequence(self):
        self.core.break_realtime()

        for i in range(self.n_x_values):
            # YWC: Time instrumentation test 8/6/2024
            #start_time = now_mu()

            edgedetect = self.PMT.gate_rising(self.readout_time)
            photon_count = self.PMT.count(edgedetect)
            self.dataset.mutate_plot(i, i, photon_count)
            
            # YWC: Time instrumentation test 8/6/2024
            #total_time = self.core.mu_to_seconds(now_mu() - start_time)
            #self._dataset.mutate_drift_tracking(i, total_time)            
            
            delay(200*ms)