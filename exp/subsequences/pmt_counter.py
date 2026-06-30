from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import kernel

__author__ = 'Elia Perego, You-Wei Cheah'


class PmtCounter(ExperimentInterface):
    """PMT photon counter subsequence."""

    @override
    def exp_devices(self):
        """Register the PMT input device."""
        self.dm.register_device('PMT')

    @override
    def exp_parameters(self):
        """Register the PMT gate duration parameter."""
        self.pm.register_parameter('readout_duration', 0.0)

    @kernel
    def sequence(self):
        """
        Gate the PMT and count rising edges.

        Returns:
            int: Number of PMT rising edges during readout_duration.
        """
        edgedetect = self.root.PMT.gate_rising(self.readout_duration)
        photon_count = self.root.PMT.count(edgedetect)
        return photon_count
