from control.time_scanning import ExpScaffold 
from artiq.experiment import NumberValue, StringValue, EnumerationValue, kernel, parallel
from datetime import datetime as dt
import numpy as np


class PmtCounter(ExpScaffold):    
    def exp_devices(self): 
        self.dc.register_device('PMT')

    def exp_parameters(self):
        self.pdb.register_param('shots_per_point',
                              NumberValue(default=100, type="int", 
                                          precision=0, scale=1, min=1))
        self.pdb.register_param('readout_time', 
                              NumberValue(default=1, unit='ms'))
        self.pdb.register_param('readout_threshold', 
                              StringValue())
        self.pdb.register_param('readout_mode', 
                              EnumerationValue([
                                  'pmt_states',
                                  'pmt_parity',
                                  'pmt_excitation',
                                  'pmt_total_counts'
                              ])) 
    
    def run_before_scan(self):
        self.set_dataset('photon_counts', 
                         np.array([
                                [
                                    np.int32(0) for _ in range(self.shot_per_point)
                                ] for _ in range(self.n_scan_values)
                            ], dtype=np.int32), 
                         broadcast=True, archive=False)
        
        n_results = 1 
        n_ion = len([int(float(x)) for x in self.readout_threshold.split(',')])
        if self.readout_mode == 'pmt_states': 
            n_results = n_ion + 1
        elif  self.readout_mode == 'pmt_parity': 
            n_results = n_ion + 1
        
        self.set_dataset('pmt_results', 
                         np.array([
                                [
                                    np.int32(0) for _ in range(n_results)
                                ] for _ in range(self.n_scan_values)
                            ], dtype=np.int32), 
                         broadcast=True, archive=False)
        
    def run_after_scan_value(self, idx_scan_value, scan_value):
        try: 
            dataset = self.get_dataset('photon_counts', archive=False)
            readouts = dataset[idx_scan_value] 
        except KeyError: 
            readouts = [] 
        finally: 
            results = self._pmt_counts_analysis(readouts)
            self.mutate_dataset('pmt_results', (idx_scan_value, idx_scan_value+1), results)

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        photon_count = self._get_photon_count()
        self.mutate_dataset('photon_counts', ((idx_scan_value, idx_scan_value+1), (idx_shot, idx_shot+1)), photon_count)

    @kernel
    def _get_photon_count(self):
        self.core.break_realtime()
        meas_time = self.readout_time
        # delay(1*ms)
        edgedetect=self.dc.device('PMT').gate_rising(meas_time)
        # delay(1*ms)
        photon_count = self.dc.device('PMT').count(edgedetect)
        return photon_count

    def _pmt_counts_analysis(self, readouts):
        threshold_list = [int(float(x)) for x in self.readout_threshold.split(',')]
        
        if len(readouts)!=0:
            if len(threshold_list) == 1: 
                excited_percentage = [np.count_nonzero(readouts <= threshold_list[0])/float(len(readouts))]
            
            else: 
                threshold_list = sorted(threshold_list)
                binned = np.histogram(readouts, bins=[0]+threshold_list)[0]
                excited_percentage = binned/float(len(readouts))
        else: 
            excited_percentage = [0]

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
            excited_percentage = [total_counts]

        return excited_percentage
    
    
    # def analyze(self):
    #     # Write the samples to a text file
    #     n_photons_dataset = self.get_dataset("photon_count_distribution")
    #     t = dt.now()
    #     with open(f"results_{t}.txt", "w") as outfile:
    #          for sample in n_photons_dataset:
    #              outfile.write("{:.6f}\n".format(sample))





from control.time_scanning import ExpScaffold 

class RepumpD(ExpScaffold):
    def exp_devices(self): 
        self.dc.register_device('dds854')
        self.dc.register_device('dds866')

    def exp_parameters(self):
        self.pdb.register_param('freq_866',
                              NumberValue(default=80, unit='MHz'))
        self.pdb.register_param('att_856',
                              NumberValue(default=0, unit='db'))
        self.pdb.register_param('duration_866', 
                              NumberValue(default=0, unit='ms'))
        self.pdb.register_param('freq_866', 
                              NumberValue(default=80, unit='MHz'))
        self.pdb.register_param('att_866', 
                              NumberValue(default=0, unit='db'))
        self.pdb.register_param('duration_866', 
                              NumberValue(default=0, unit='ms'))
    
    @kernel
    def set_devices_before_scan_value(self, _):
        self.core.break_realtime()
        self.dc.init_DDS()
        # TODO 
        # Implement this 
        
    @kernel
    def sequence(self, _):
        self.core.break_realtime()
        with parallel:
            self.dc.device['dds_854'].sw.pulse(self.duration_854)
            self.dc.device['dds_866'].sw.pulse(self.duration_866)




from control.time_scanning import ExpScaffold 

class ReadOut(ExpScaffold):
    def exp_sequences(self):
        self.register_sequence(RepumpD(self))
        self.register_sequence(PmtCounter(self))

    @kernel
    def sequence(self, _):
        with parallel: 
            self.sequence['RepumpD'].sequence()
            self.sequence['PmtCounter'].sequence()