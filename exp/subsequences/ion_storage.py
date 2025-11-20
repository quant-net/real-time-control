from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import BooleanValue, delay, kernel, parallel
from artiq.experiment import ns

__author__ = 'Elia Perego, You-Wei Cheah'


class IonStorage(ExperimentInterface):
    @override
    def exp_devices(self):
        self.dm.register_device('dds_866')
        self.dm.register_device('dds_397')

    @override
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_397')

    @kernel
    def sequence(self):

        time = 50
        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        delay(time * ns)

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        delay(time * ns)

        with parallel:
            self.root.dds_397.sw.on()
            self.root.dds_866.sw.on()

        delay(time * ns)
