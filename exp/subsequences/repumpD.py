from artiq.experiment import *
from exp.experiment_scaffold import ExpScaffold

class RepumpD(ExpScaffold):
    def build(self):
        # Device registration
        self.register('dds_854')
        self.register('dds_866')

        # Parameter registration
        # self.register_param(f'866_frequency', 
        #                 NumberValue(ndecimals=2, default=0, unit='MHz'))
        # self.register_param(f'866_amplitude', 
        #                 NumberValue(ndecimals=2, default=1, unit='dB'))
        
        # self.register_param(f'854_frequency', 
        #                 NumberValue(ndecimals=2, default=0, unit='MHz'))
        # self.register_param(f'854_amplitude', 
        #                 NumberValue(ndecimals=2, default=1, unit='dB'))
        
        self.register_param(f'duration', 
                        NumberValue(ndecimals=2, default=1, unit='ms'))


    def prepare(self, **kwargs):
        # TODO
        # Load parameter current value 
        pass


    @kernel
    def run(self):
        # self.core.reset()
        # Reset.reset_all()
        self.init_devices()

        # self.device['866_frequency']

        self.core.break_realtime()

        with parallel:
             self.device['dds_854'].sw.pulse(self.parameter('duration'))
             self.device['dds_866'].sw.pulse(self.parameter('duration'))