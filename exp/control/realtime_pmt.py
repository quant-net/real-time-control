from experiment_interface import ExperimentInterface
from artiq.experiment import EnvExperiment, NumberValue, EnumerationValue, kernel
from datasets.scan_model import ScanModel


class RealtimePmt(ExperimentInterface):    
    def exp_devices(self): 
        self.dc.register_device('PMT')
        self.dc.register_device('dds_729')

    def exp_parameters(self):
        self.pdb.register_parameter('RealtimePmt_readout_time',
                                NumberValue(default=100,
                                    step=1, unit='ms'),
                                group=self.name)
        self.pdb.register_parameter('RealtimePmt_readout_mode', 
                                EnumerationValue([
                                    'Continuous',
                                    'Differential',
                                ], default='Continuous'),
                                group=self.name) 
                
    def exp_datasets(self):
        self.root.register_dataset(ScanModel(self, 
                                            namespace = 'realtime_PMT',
                                            broadcast=True, 
                                            mirror=False, 
                                            save=False, 
                                            enable_histograms = False, 
                                            aggregate_histogram = False))   
    
    @kernel
    def sequence(self):
        self.core.break_realtime()
        return self._get_photon_count()

    @kernel
    def _get_photon_count(self):
        edgedetect = self.root.PMT.gate_rising(self.root.RealtimePmt_readout_time)
        photon_count = self.root.PMT.count(edgedetect)
        return photon_count