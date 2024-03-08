from artiq.experiment import *
from datetime import datetime as dt
from device_controller import DeviceController
import numpy as np


class PmtCounter(EnvExperiment):
    def build(self):
        self.dc = DeviceController(self)

        self.setattr_argument(f'exp_per_point', 
                              NumberValue(default=100, type="int", precision=0, scale=1, step=10))
        self.setattr_argument(f'readout_time', 
                              NumberValue(default=1, unit='ms'))
        self.setattr_argument(f'readout_threshold', 
                              StringValue())
        self.setattr_argument(f'readout_mode', 
                              StringValue())  
        
    def prepare(self): 
        self.set_dataset("photon_count_distribution", 
                         np.full(self.exp_per_point, np.nan), broadcast=True)

    def run(self):
        self.core.reset()

        # TODO FIX THIS 
        for i in range(self.exp_per_point):
            photon_count = self._get_photon_count()
            self.mutate_dataset("photon_count_distribution", i, photon_count)

    @kernel
    def _get_photon_count(self):
        self.core.break_realtime()
        meas_time = self.readout_time
        # delay(1*ms)
        edgedetect=self.ttl0.gate_rising(meas_time)
        # delay(1*ms)
        photon_count = self.ttl0.count(edgedetect)
        return photon_count

    def analyze(self):
        # Write the samples to a text file
        n_photons_dataset = self.get_dataset("photon_count_distribution")
        t = dt.now()
        with open(f"results_{t}.txt", "w") as outfile:
             for sample in n_photons_dataset:
                 outfile.write("{:.6f}\n".format(sample))

    def pmt_counts_analysis(self):
        readouts = ???
        threshold_list = [int(float(x)) for x in self.readout_threshold.split(',')]
        
        if len(readouts)==0:
            if len(threshold_list) == 1: 
                excited_percentage = [np.count_nonzero(readouts <= threshold_list[0])/float(len(readouts))]
            
            else: 
                threshold_list = sorted(threshold_list)
                binned = np.histogram(readouts, bins=[0]+threshold_list)[0]
                excited_percentage = binned/float(len(readouts))
        else: 
            excited_percentage = [-1]

        zero_dark_ion_prob = 1 - sum(excited_percentage)

        if self.readout_mode == 'pmt_states': 
            excited_percentage = np.append(excited_percentage, [zero_dark_ion_prob])
        
        elif self.readout_mode == 'pmt_parity': 
            ion_num = len(excited_percentage)
            excited_percentage=np.append(excited_percentage,[zero_dark_ion_prob])
            # Parity id defined to be Poevev-Podd (even number of S ions SSS-> negative parity )
            parity= [(-1.0)**(ion_num-i)*excited_percentage[i] for i in range(len(excited_percentage))]
            parity=np.sum(np.array(parity))
            excited_percentage=np.append(excited_percentage,[parity])

        elif self.readout_mode == 'pmt_excitation':
            # Add calculation for excitation (DD+1/2(SD+DS))
            ion_num = len(excited_percentage)
            excitation = [((ion_num-i)*excited_percentage[i])/ion_num for i in range(len(excited_percentage))]
            excitation = np.sum(np.array(excitation))
            excited_percentage = [excitation]

        elif self.readout_mode == 'pmt_total_counts':
            total_counts = np.sum([i*readouts[i] for i in range(len(readouts))])
            total_counts = [total_counts]

        return excited_percentage