from artiq.experiment import *
from time import time


class EmptySequence(EnvExperiment):
    def build(self):
        self.setattr_argument(
            'idle_duration', NumberValue(precision=2, step=1, default=1))
        self.setattr_argument(
            'idle_duration_units', StringValue(default='ms'))

    def prepare(self):
        self.sleep_duration_str = (
            self.idle_duration
            * eval(self.idle_duration_units))

    @kernel
    def run(self):
        sleep(self.sleep_duration_str)
