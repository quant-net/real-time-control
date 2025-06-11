from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import parallel, kernel, delay
from artiq.language.units import ns

__author__ = 'Elia Perego, You-Wei Cheah'


class SPExcitation(ExperimentInterface):
    @reimplement
    def exp_devices(self):
        self.dm.register_device('dds_397')
        self.dm.register_device('dds_866')

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_397', on_gui=False)
        self.pm.register_dds_defaults('dds_866', on_gui=False)
        self.pm.register_parameter('duration', 0.)
        self.pm.register_parameter('additional_repump_duration', 0.)

    @kernel
    def sequence(self):
        self.root.dds_397.set(frequency=self.freq_397)
        delay(500 * ns)
        self.root.dds_397.set_att(self.att_397)

        self.root.dds_866.set(frequency=self.freq_866)
        delay(500 * ns)
        self.root.dds_866.set_att(self.att_866)

        repump_duration = self.duration + self.additional_repump_duration

        with parallel:
            self.root.dds_397.sw.pulse(self.duration)
            self.root.dds_866.sw.pulse(repump_duration)
