from artiq.experiment import *
from datetime import datetime as dt
import numpy as np
import time


class Counter(EnvExperiment):
    def build(self):
        self.setattr_device("core")
        self.setattr_device("ttl0") # PMT input

    def run(self):
        self.core.reset()
        n_points = 50

        self.set_dataset("n_photons", np.full(n_points,np.nan), broadcast=True)
        for i in range(n_points):
            #time.sleep(0.01)
            photon_count = self.get_photon_count()
            self.mutate_dataset("n_photons", i, photon_count)
            time.sleep(0.5)

        n_photons_dataset = self.get_dataset("n_photons")
        t = dt.now()

        # Write the samples to a text file
        with open(f"results_{t}.txt", "w") as outfile:
             for sample in n_photons_dataset:
                 outfile.write("{:.6f}\n".format(sample))

    @kernel
    def get_photon_count(self):
        self.core.break_realtime()
        meas_time = 10*ms
        delay(1*ms)
        edgedetect=self.ttl0.gate_rising(meas_time)
        delay(1*ms)
        photon_count = self.ttl0.count(edgedetect)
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