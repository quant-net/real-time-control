from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import kernel, delay


class EmptySequence(ExperimentInterface):        
    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('duration', 0)

    @kernel
    def sequence(self):  
        delay(self.duration)