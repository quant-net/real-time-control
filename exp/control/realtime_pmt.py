from control.exp_scaffold import ExpScaffold
from artiq.experiment import EnvExperiment, NumberValue, EnumerationValue, kernel
from datasets.scan_model import ScanModel


class RealtimePmt(ExpScaffold, EnvExperiment):    
    def exp_devices(self): 
        self.dc.register_device('PMT')
        self.dc.register_device('dds_729')

    def exp_parameters(self):
        self.pdb.register_param('RealtimePmt_readout_time',
                                NumberValue(default=100,
                                    step=1, unit='ms'),
                                group=self._name)
        self.pdb.register_param('RealtimePmt_readout_mode', 
                                EnumerationValue([
                                    'Continuous',
                                    'Differential',
                                ], default='Continuous'),
                                group=self._name) 
                
    def exp_datasets(self):
        self.dev.register_dataset(ScanModel(self, 
                                            namespace = 'realtime_PMT',
                                            broadcast=True, 
                                            mirror=False, 
                                            save=False, 
                                            enable_histograms = False, 
                                            aggregate_histogram = False))   
    
    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.core.break_realtime()
        return self._get_photon_count()

    @kernel
    def _get_photon_count(self):
        edgedetect = self.dev.PMT.gate_rising(self.dev.RealtimePmt_readout_time)
        photon_count = self.dev.PMT.count(edgedetect)
        return photon_count