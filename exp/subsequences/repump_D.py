from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import parallel, kernel, delay
from artiq.language.units import ns

__author__ = 'Elia Perego, You-Wei Cheah'


class RepumpD(ExperimentInterface):
    """Repump population out of D manifolds with 854 nm and 866 nm beams."""

    @override
    def exp_devices(self):
        """Register the 854 nm and 866 nm DDS channels."""
        self.dm.register_device('dds_854')
        self.dm.register_device('dds_866')

    @override
    def exp_parameters(self):
        """Register fixed DDS defaults and repump pulse durations."""
        self.pm.register_dds_defaults('dds_854', on_gui=False)
        self.pm.register_dds_defaults('dds_866', on_gui=False)

        self.pm.register_parameter('duration_854', 0.0)
        self.pm.register_parameter('duration_866', 0.0)

    @kernel
    def sequence(self):
        """Configure the repump DDS channels and pulse both beams in parallel."""
        self.root.dds_854.set(self.freq_854)
        delay(500 * ns)
        self.root.dds_854.set_att(self.att_854)

        self.root.dds_866.set(self.freq_866)
        delay(500 * ns)
        self.root.dds_866.set_att(self.att_866)

        with parallel:
            self.root.dds_854.sw.pulse(self.duration_854)
            self.root.dds_866.sw.pulse(self.duration_866)
