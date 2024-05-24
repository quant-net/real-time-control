from artiq.experiment import *
from sequences.device_controller import DeviceController
from sequences.reset_all import Reset


class Counter(EnvExperiment):

    def build(self):
        self.setattr_device('core')
        self.setattr_device('ttl0')
        self.setattr_device('ttl1')

        self.setattr_device('ttl4')
        self.setattr_device('ttl5')
        self.setattr_device('ttl6')

    def prepare(self, **kwargs):
        ...


    @kernel
    def run(self):
        self.core.reset()
