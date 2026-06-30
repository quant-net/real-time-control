from artiq.experiment import kernel
from core.experiment_interface import ExperimentInterface, override

__author__ = 'Elia Perego, You-Wei Cheah'


class TurnOffAll(ExperimentInterface):
    """Subsequence that disables all configured laser DDS outputs."""

    laser_name = ['729', '397', '866', '854']

    @override
    def exp_devices(self):
        """Register all DDS laser channels that should be turned off."""
        for laser in self.laser_name:
            self.dm.register_device(f'dds_{laser}')

    @kernel
    def sequence(self):
        """Set laser DDS frequencies to zero and switch all outputs off."""

        self.root.dds_729.set(0.0)
        self.root.dds_397.set(0.0)
        self.root.dds_866.set(0.0)
        self.root.dds_854.set(0.0)

        self.root.dds_729.sw.off()
        self.root.dds_397.sw.off()
        self.root.dds_866.sw.off()
        self.root.dds_854.sw.off()
