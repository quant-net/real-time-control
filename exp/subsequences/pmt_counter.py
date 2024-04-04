from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import NumberValue, StringValue, EnumerationValue, kernel, rpc
from artiq.language.units import *
from datasets.scan_model import ScanModel
import numpy as np


class PmtCounter(Scan):    
    @reimplement
    def exp_devices(self): 
        self.dc.register_device('PMT')

    @reimplement
    def exp_parameters(self):
        # On gui
        self.pm.register_parameter('exp_per_point',
                                NumberValue(default=100, type="int", 
                                    precision=0, scale=1, 
                                    step=1, min=1))
        self.pm.register_parameter('readout_threshold', 
                                StringValue('0'))
        self.pm.register_parameter('readout_mode', 
                                EnumerationValue([
                                    'pmt_states',
                                    'pmt_parity',
                                    'pmt_excitation',
                                    'pmt_total_counts'], 
                                default='pmt_excitation'))
        # Not on gui
        self.pm.register_parameter('readout_duration', 0)
        
        self.root._n_shots = self.exp_per_point 
        
    @reimplement
    def exp_datasets(self):
        self._set_n_results() 
        self.register_dataset(ScanModel(self, namespace = self.root.name))

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        # Apparently it doesn't work w/o break realtime... 
        self.root.core.break_realtime()
        return self._get_photon_count()

    @kernel
    def _get_photon_count(self):
        edgedetect = self.root.PMT.gate_rising(self.readout_duration)
        photon_count = self.root.PMT.count(edgedetect)
        return photon_count
    
    @rpc(flags={"async"})
    def mutate_dataset(self, idx_scan_value, scan_value, readouts):
        x_value = scan_value
        results = self._pmt_counts_analysis(readouts)
        self.root._dataset.mutate_counts(idx_scan_value, readouts)
        self.root._dataset.mutate_datasets(idx_scan_value, x_value, results)
        self.root._dataset.mutate_plot(idx_scan_value, x_value, results)

        # # tell the current_scan applet to redraw itself
        self.root._dataset.set('plots.trigger', 1, which='mirror')
        self.root._dataset.set('plots.trigger', 0, which='mirror')

    def _set_n_results(self):
        n_res = 1
        if self.readout_mode == 'pmt_states': 
            n_res = 1 + len(self.readout_threshold.split(','))
        elif self.readout_mode == 'pmt_parity':
            n_res = 2 + len(self.readout_threshold.split(','))
        self.root._n_results = n_res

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
            total_counts = np.sum([readouts[i] for i in range(len(readouts))])
            excited_percentage = [total_counts]

        return excited_percentage