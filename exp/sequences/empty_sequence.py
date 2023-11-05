from artiq.language.core import kernel
from artiq.language.environment import HasEnvironment
from artiq.language.environment import NumberValue


class EmptySequence(HasEnvironment):
    def build(self):
        self.setattr_argument(
            f'idle_time',
            NumberValue(ndecimals=2, default=1, units='us'))

    @kernel
    def run(self):
        delay(self.idle_time)
