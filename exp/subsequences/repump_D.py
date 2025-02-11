from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import parallel, kernel


class RepumpD(ExperimentInterface):
    @reimplement
    def exp_devices(self):
        self.dm.register_device('dds_866')
        self.dm.register_device('dds_854')

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_866', on_gui=False)
        self.pm.register_dds_defaults('dds_854', on_gui=False)
        self.pm.register_parameter('duration', 0)

    @kernel
    def sequence(self):
        with parallel:
            self.root.dds_866.sw.pulse(self.duration)
            self.root.dds_854.sw.pulse(self.duration)
