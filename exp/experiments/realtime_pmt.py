from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, kernel, rpc
from datasets.scan_model import ScanModel
from artiq.language.scan import Scannable, NoScan 

class RealtimePmt(Scan, Experiment):
    @reimplement    
    def exp_devices(self): 
        self.dm.register_device('PMT')

    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('readout_time',
                                NumberValue(default=0.1,
                                    step=1, unit='ms'))
        
        self.pm.register_parameter('index', 
                                Scannable(
                                    NoScan(0, repetitions = 1000000)
                                    ))
        self._scannable.append('index')

    @reimplement
    def exp_prepare(self):    
        self.root._n_shots = 1
                
    @reimplement
    def exp_datasets(self):
        self.register_dataset(ScanModel(self, 
                                    namespace = 'realtime_PMT',
                                    broadcast=True, 
                                    mirror=False, 
                                    save=False, 
                                    enable_histograms = False, 
                                    aggregate_histogram = False))
        
    @rpc(flags={"async"})
    def mutate_dataset(self, idx_scan_value, scan_value, readouts):
        x_value = idx_scan_value

        results = readouts[0]
        self.root._dataset.mutate_counts(idx_scan_value, readouts)
        self.root._dataset.mutate_datasets(idx_scan_value, x_value, results)
        self.root._dataset.mutate_plot(idx_scan_value, x_value, results)
        
        # # tell the current_scan applet to redraw itself
        self.root._dataset.set('plots.trigger', 1, which='mirror')
        self.root._dataset.set('plots.trigger', 0, which='mirror')
    
    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.core.break_realtime()
        return self._get_photon_count()

    @kernel
    def _get_photon_count(self):
        edgedetect = self.root.PMT.gate_rising(self.root.readout_time)
        photon_count = self.root.PMT.count(edgedetect)
        return photon_count
