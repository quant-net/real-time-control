from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import parallel, kernel, sequential, delay
from artiq.language.units import *


class TurnOffAll(ExperimentInterface):
    laser_name = ['729', '397', '866', '854']

    @reimplement
    def exp_devices(self):
        for laser in self.laser_name:
            self.dm.register_device(f'dds_{laser}')

    @kernel
    def sequence(self):
        self.root.dds_397.set(0.0)
        self.root.dds_729.set(0.0)
        self.root.dds_866.set(0.0)
        self.root.dds_854.set(0.0)

        with parallel:
            self.root.dds_397.sw.off()
            self.root.dds_729.sw.off()
            self.root.dds_866.sw.off()
            self.root.dds_854.sw.off()

        # For testing:
        delay(5 * us)
