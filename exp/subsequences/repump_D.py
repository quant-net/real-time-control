from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import parallel, kernel, delay
from artiq.language.units import ns

__author__ = 'Elia Perego, You-Wei Cheah'


class RepumpD(ExperimentInterface):
    @reimplement
    def exp_devices(self):
        self.dm.register_device('dds_854')
        self.dm.register_device('dds_866')

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_854', on_gui=False)
        self.pm.register_dds_defaults('dds_866', on_gui=False)

        self.pm.register_parameter('duration_854', 100e-6)
        self.pm.register_parameter('duration_866', 0.0)

    @kernel
    def sequence(self):
        self.root.dds_854.set(self.freq_854)
        delay(500 * ns)
        self.root.dds_854.set_att(self.att_854)

        self.root.dds_866.set(self.freq_866)
        delay(500 * ns)
        self.root.dds_866.set_att(self.att_866)

        with parallel:
            self.root.dds_854.sw.pulse(self.duration)
            self.root.dds_866.sw.pulse(self.duration)
