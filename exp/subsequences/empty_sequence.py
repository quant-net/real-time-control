from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import kernel, delay


class EmptySequence(ExperimentInterface):
    @override
    def exp_parameters(self):
        self.pm.register_parameter('duration', 0)

    @kernel
    def sequence(self):
        delay(self.duration)
