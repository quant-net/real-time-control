from artiq.experiment import *
from datetime import datetime as dt
from sequences.utils import save_dataset
import numpy as np
import time
import sys


class Counter(EnvExperiment):
    def build(self):
        self.setattr_device("core")
        self.setattr_device("ttl1")         # PMT Input
        self.setattr_device("ttl3")         # PMT Input
        self.setattr_device("ttl4")         # Trigger
        self.setattr_device("ttl7")         # Trigger
        self.setattr_argument(
            'use_trigger', BooleanValue(default=False))        
        print('Trigger:', self.use_trigger)


    def run(self):
        self.core.reset()
        self.meas_time_units = s
        self.meas_time = 1*self.meas_time_units
        n_points = 3

        self.set_dataset("n_photons", np.full(n_points,np.nan), broadcast=True)
        #for i in range(n_points):
        print('\n')
        print('-'*20 + 'Counting' + '-'*20)
        print('\n')
        print(f'Measurement time: {self.meas_time}s')

        is_on = self.use_trigger
        print('Test', is_on)
        while True:
            self.trigger()

            photon_count = self.get_photon_count1()
            photon_count3 = self.get_photon_count2()

            #print(photon_count)
            sys.stdout.write('\b'*100)
            sys.stdout.write(' '*50)
            sys.stdout.write('\b'*100)
            sys.stdout.write(f'\tCurrent count: {photon_count} {photon_count3}')
            sys.stdout.flush()
            #if is_on:
            #    is_on = False
            #else:
            #    is_on = True
            #print(photon_count)
            #self.mutate_dataset("n_photons", i, photon_count)

        n_photons_dataset = self.get_dataset("n_photons")
        #t = dt.now()
        save_dataset(n_photons_dataset)
        # Write the samples to a text file
        #with open(f"results_{t}.txt", "w") as outfile:
        #     for sample in n_photons_dataset:
        #         outfile.write("{:.6f}\n".format(sample))


    #def run(self):
    #    while True:
    #        self.trigger()

    @kernel
    def get_photon_count1(self):
        self.core.break_realtime()

        delay(1*ms)
        edgedetect=self.ttl1.gate_rising(1*s)
        photon_count = self.ttl1.count(edgedetect)
        return photon_count


    @kernel
    def trigger(self, is_on=True):
        self.core.break_realtime()
        delay(10*ns)
        with parallel:
            with sequential:
                if is_on:
                    delay(6*ns)
                    self.ttl4.pulse(20*ns)

            with sequential:
                if is_on:
                    self.ttl7.pulse(20*ns)
        delay(10*us)

        
    @kernel
    def get_photon_count2(self):
        self.core.break_realtime()
        delay(1*ms)
        photon_count = 0
        
        with sequential:
            edgedetect=self.ttl3.gate_rising(self.meas_time)
            photon_count = self.ttl3.count(edgedetect)
                
        delay(10*us)
        return photon_count

    # From ARTIQ source code
    # def write_results(self):
    #     filename = "{:09}-{}.h5".format(rid, exp.__name__)
    #     with h5py.File(filename, "w") as f:
    #         dataset_mgr.write_hdf5(f)
    #         f["artiq_version"] = artiq_version
    #         f["rid"] = rid
    #         f["start_time"] = start_time
    #         f["run_time"] = run_time
    #         f["expid"] = pyon.encode(expid)
