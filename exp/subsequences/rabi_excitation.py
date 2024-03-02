from artiq.experiment import*
from exp.experiment_scaffold import ExpScaffold
from subsequences.reset_all import Reset


class RabiExcitation(ExpScaffold):
    def build(self):
        # Device registration
        self.register_dds('dds_729')

        # Parameter registration  
        self.register_param(f'729_frequency', 
                        NumberValue(ndecimals=2, default=1, unit='MHz'))
        self.register_param(f'729_amplitude', 
                        NumberValue(ndecimals=2, default=1, unit='MHz'))
        self.register_param(f'729_phase', 
                        NumberValue(ndecimals=2, default=1, unit='MHz'))
        self.register_param(f'729_duration', 
                        NumberValue(ndecimals=2, default=1, unit='MHz'))
        

    def prepare(self, **kwargs):
        # TODO
        # Load parameter current value 
        pass


    @kernel
    def run(self):
        
        # TODO 
        # Can we push this boilerplate code in a ExpScaffold run function in an elegant way?

        self.core.reset()
        Reset.reset_all(self)
        self.init_devices()

        self.device['dds_729'].set_frequency(self.parameter('729_frequency'))
        self.device['dds_729'].set_amplitude(self.parameter('729_amplitude'))
        self.device['dds_729'].set_phase(self.parameter('729_phase'))

        self.core.break_realtime()

        with parallel:
             self.device['dds_729'].sw.pulse(self.parameter('729_duration'))