from core.experiment_interface import reimplement
from artiq.experiment import Experiment, kernel, NumberValue
from subsequences.ion_storage import IonStorage
from utils.ostu import compute_otsu_threshold


class RabiHist(Experiment):
    enable_ion_storage = True

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('sample_count', NumberValue(default=250))

    @reimplement
    def exp_prepare(self):
        self.x_label = ''
        self.x_units = ''
        self.x_scale = 1.e6

    @kernel
    def get_readout(self, disable_866=False):
        idx = 0
        while idx < self.sample_count:
            idx_scan_value = 0
            scan_value = 0
            idx_shot = 0
            counts = self.StateReadout.sequence(idx_scan_value,
                                                scan_value, idx_shot)                        
            self.IonStorage.sequence()
            delay (5 * us)
                
            # for bin_i in range(self.num_bins - 1): 
                    
            #     if num_pmt_pulses < (bin_i + 1) * self.bin_width:
            #         self.hist_counts[bin_i] += 1
            #         self.experiment_data.insert_nd_dataset("rabi_hist_counts", bin_i, self.hist_counts[bin_i])
            #         break
            # self.raw_data[i*self.samples+sample_num-1]=num_pmt_pulses
            
            delay(5 * ms)

            idx += 1

    @kernel
    def sequence(self):        
        self.IonStorage.sequence()
        delay(5 * us)
        self.get_readout(disable_866=False)
        delay(1 * s)
        self.get_readout(disable_866=True)
        self.IonStorage.sequence()

        delay(5*us)

    def analyze(self):    
        try:
            # Apply Otsu's thresholding using OpenCV 4
            binary = otsu_threshold_manual(self.raw_data)

            self.experiment_data.set_list_dataset("threshold", 1, broadcast=True)
            self.experiment_data.append_list_dataset("threshold", binary)

            print("Threshold: ", binary)

            self.parameter_manager.set_param(
                "readout/threshold",
                binary
            )
        except Exception:
            print("Failed to find threshold")
        
