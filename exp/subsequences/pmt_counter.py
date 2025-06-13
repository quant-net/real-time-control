from core.experiment_interface import reimplement, ExperimentInterface
from artiq.experiment import kernel

__author__ = 'Elia Perego, You-Wei Cheah'


class PmtCounter(ExperimentInterface):
    @reimplement
    def exp_devices(self):
        self.dm.register_device('PMT')

    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('readout_duration', 0.0)

    @kernel
    def sequence(self):
        edgedetect = self.root.PMT.gate_rising(self.readout_duration)
        photon_count = self.root.PMT.count(edgedetect)
        return photon_count
