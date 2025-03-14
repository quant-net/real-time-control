from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import NumberValue, StringValue, EnumerationValue, parallel, kernel
from artiq.language.units import * 
from subsequences.pmt_counter import PmtCounter
from subsequences.sp_excitation import SPExcitation
from datasets.test_model import TestModel

import numpy as np

class StateReadout(Scan): 

    @reimplement
    def exp_sequences(self):
        self.register_sequence(PmtCounter(self))
        self.register_sequence(SPExcitation(self))

    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('readout_duration', 
                                   NumberValue(default=1e-3, unit='ms'))
        self.pm.register_parameter('additional_repump_duration', 
                                   NumberValue(default=5e-6, unit='us'))
        self.pm.register_parameter('readout_threshold', 
                                   StringValue('0'))
        self.pm.register_parameter('readout_mode',
                                   EnumerationValue([ 
                                       'pmt_states',
                                       'pmt_parity',
                                       'pmt_excitation',
                                       'pmt_total_counts'],
                                       default='pmt_excitation'))
        self.pm.register_parameter('exp_per_point', 
                                   NumberValue(default=100, type="int",
                                               precision=0, scale=1,
                                               step=1, min=1)) 
        
        self.pm.register_dds_defaults('dds_397')
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_854')  

        # The number of shots must be set here. 
        self.root.n_shots = self.exp_per_point   

    @reimplement
    def exp_datasets(self, idx_scan_value, scan_value, readouts): 
        results = self._pmt_counts_analysis(readouts)

        self.root.dataset.mutate_results(idx_scan_value, results)
        self.root.dataset.mutate_counts(idx_scan_value, readouts)
        self.root.dataset.mutate_plot(idx_scan_value, scan_value, results)

        # tell the current_scan applet to redraw itself
        self.root.dataset.set('plots.trigger', 1, which='mirror')
        self.root.dataset.set('plots.trigger', 0, which='mirror')

    @reimplement
    def exp_prepare(self): 
        # Register dataset 
        self.root.n_dataseries = self._n_dataseries() 
        x_label = getattr(self.root, 'x_label', '') 
        x_units = getattr(self.root, 'x_units', '') 
        x_scale = getattr(self.root, 'x_scale', 1) 
        self.dataset_model = TestModel(self, 
                                       namespace=f'{self.root.name}', 
                                       mirror=True, 
                                       broadcast=True, 
                                       save=True, 
                                       persist=True,                                       
                                       enable_histograms=True,
                                       enable_fit=True,
                                       x_label=x_label,
                                       x_units=x_units,
                                       x_scale=x_scale, 
                                       y_label='Population', 
                                       y_units='', 
                                       plot_title=f'{self.root.name}')
        self.register_dataset(self.dataset_model)

        # Assign values to not-scannable parameters 
        self.SPExcitation.duration = self.readout_duration
        self.SPExcitation.RepumpD.duration = self.readout_duration + self.additional_repump_duration
        self.SPExcitation.RepumpD.att_866 = self.att_866
        self.SPExcitation.RepumpD.freq_866 = self.freq_866
        self.SPExcitation.RepumpD.att_854 = self.att_854
        self.SPExcitation.RepumpD.freq_854 = self.freq_854
        self.SPExcitation.att_397 = self.att_397
        self.SPExcitation.freq_397 = self.freq_397
        self.PmtCounter.readout_duration = self.readout_duration

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):     
        with parallel:
            self.SPExcitation.sequence()
            counts = self.PmtCounter.sequence()
        return counts
    
    def _n_dataseries(self):
        n_res = 1
        if self.readout_mode == 'pmt_states': 
            n_res = 1 + len(self.readout_threshold.split(','))
        elif self.readout_mode == 'pmt_parity':
            n_res = 2 + len(self.readout_threshold.split(','))
        return n_res
    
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
    




        # @reimplement
    # def exp_analyze(self):
    #     print('Analyze')
    #     #print:----------------------------------------> results current_scan.results RabiFlopping.stats.results
    #     #print('@@' , self.dataset_model.get_dataset('current_scan.results'))
    #     #print('@@' , self.dataset_model.get_dataset('RabiFlopping.stats.results'))
    #     #print('@@' , self.dataset_model.get_dataset('current_scan.scan_values'))
    #     x = np.ones(5)
    #     y = np.ones(5)
    #     args = {}
    #     args.update(x=x, y=y)
    #     self.dataset_model.fit_data('linear', args)
        
        
    #     #print(self.root.get_dataset())

    #     # YWC: Return status here

    #     # self._dataset.set(f'run_status', 0, which='mirror')
    #     # self.logger.error(f'!!{self.root.__class__.__name__}')
    #     self.dataset_model.set('run_status', True)
    #     # self.dataset_model.mutate_dataset(f'{self.root.__class__.__name__}.run_status', 0, True)