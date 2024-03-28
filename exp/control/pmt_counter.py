from control.exp_scaffold import ExpScaffold
from artiq.experiment import EnvExperiment, NumberValue, StringValue, EnumerationValue, kernel, parallel, rpc
from datasets.scan_model import ScanModel
from artiq.language.units import *
import numpy as np

class PmtCounter(ExpScaffold, EnvExperiment):    
    def exp_devices(self): 
        self.dc.register_device('PMT')

        # TODO FIX THIS! 
        self.dc.register_device('dds_729')

    def exp_parameters(self):
        self.pdb.register_param('PmtCounter_exp_per_point',
                                NumberValue(default=100, type="int", 
                                    precision=0, scale=1, 
                                    step=1, min=1),
                                group=self._name)
        self.pdb.register_param('PmtCounter_readout_time', 
                                NumberValue(default=1e-3, unit='us'),
                                group=self._name)    
        self.pdb.register_param('PmtCounter_readout_threshold', 
                                StringValue('0'),
                                group=self._name)
        self.pdb.register_param('PmtCounter_readout_mode', 
                                EnumerationValue([
                                    'pmt_states',
                                    'pmt_parity',
                                    'pmt_excitation',
                                    'pmt_total_counts'
                                ], default='pmt_excitation'),
                                group=self._name) 
        
        self.dev.n_shots = self.dev.PmtCounter_exp_per_point
        
    def exp_datasets(self):
        self.dev.register_dataset(
            ScanModel(
                self,
                namespace = self.dev._name 
                )
        )
        self._set_n_results()

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        # TODO 
        # Apparently it doesn't work w/o break realtime... 
        self.core.break_realtime()
        return self._get_photon_count()

    @kernel
    def _get_photon_count(self):
        edgedetect = self.dev.PMT.gate_rising(self.dev.PmtCounter_readout_time)
        photon_count = self.dev.PMT.count(edgedetect)
        return photon_count
    
    @rpc(flags={"async"})
    def mutate_dataset(self, idx_scan_value, scan_value, readouts):
        x_value = scan_value
        if getattr(self.dev, 'no_scan', False) is True: 
            x_value = idx_scan_value

        results = self._pmt_counts_analysis(readouts)
        self.dev._dataset.mutate_counts(idx_scan_value, readouts)
        self.dev._dataset.mutate_datasets(idx_scan_value, x_value, results)
        self.dev._dataset.mutate_plot(idx_scan_value, x_value, results)
        # # tell the current_scan applet to redraw itself
        self._dataset.set('plots.trigger', 1, which='mirror')
        self._dataset.set('plots.trigger', 0, which='mirror')

    def _set_n_results(self):
        n_res = 1
        if self.dev.PmtCounter_readout_mode == 'pmt_states': 
            n_res = 1 + len(self.PmtCounter_readout_threshold.split(','))
        elif self.dev.PmtCounter_readout_mode == 'pmt_parity':
            n_res = 2 + len(self.PmtCounter_readout_threshold.split(','))
        self.dev.n_results = n_res

    def _pmt_counts_analysis(self, readouts):
        threshold_list = [int(float(x)) for x in self.PmtCounter_readout_threshold.split(',')]
        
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

        if self.dev.PmtCounter_readout_mode == 'pmt_states': 
            excited_percentage = np.append(excited_percentage, [zero_dark_ion_prob])
        
        elif self.dev.PmtCounter_readout_mode == 'pmt_parity':
            ion_num = len(excited_percentage)
            excited_percentage=np.append(excited_percentage,[zero_dark_ion_prob])
            # Parity id defined to be Poevev-Podd (even number of S ions SSS-> negative parity )
            parity= [(-1.0)**(ion_num-i)*excited_percentage[i] for i in range(len(excited_percentage))]
            parity=np.sum(np.array(parity))
            excited_percentage=np.append(excited_percentage,[parity])

        elif self.dev.PmtCounter_readout_mode == 'pmt_excitation':
            # Add calculation for excitation (DD+1/2(SD+DS))
            ion_num = len(excited_percentage)
            excitation = [((ion_num-i)*excited_percentage[i])/ion_num for i in range(len(excited_percentage))]
            excitation = np.sum(np.array(excitation))
            excited_percentage = [excitation]

        elif self.dev.PmtCounter_readout_mode == 'pmt_total_counts':
            total_counts = np.sum([i*readouts[i] for i in range(len(readouts))])
            excited_percentage = [total_counts]

        return excited_percentage