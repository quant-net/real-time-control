from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import kernel, delay


class EmptySequence(ExperimentInterface):
    """Subsequence that waits for a configurable duration."""

    @override
    def exp_parameters(self):
        """Register the wait duration parameter."""
        self.pm.register_parameter('duration', 0)

    @kernel
    def sequence(self):
        """Delay for the configured duration on the RTIO timeline."""
        delay(self.duration)
