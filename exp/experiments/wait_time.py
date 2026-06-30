from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import EnvExperiment, NumberValue, kernel


class WaitTime(ExperimentInterface, EnvExperiment):
    """Pulse the 854 nm DDS output for a configured duration."""

    @override
    def exp_devices(self):
        """Register the 854 nm DDS channel."""
        self.dm.register_device('dds_854')

    @override
    def exp_parameters(self):
        """Register fixed DDS defaults and the pulse duration."""
        self.pm.register_dds_defaults('dds_854', False)
        self.pm.register_parameter('wait_time', NumberValue(60, 's'))

    @kernel
    def sequence(self):
        """Configure and pulse the 854 nm DDS channel."""
        self.core.break_realtime()

        self.root.dds_854.set_att(30)
        self.root.dds_854.set(80e6)

        self.root.dds_854.sw.pulse(self.wait_time)
