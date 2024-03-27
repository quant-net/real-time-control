from artiq.experiment import*
from experiment_scaffold import ExpScaffold
from subsequences.reset_all import Reset


class RabiExcitation(EnvExperiment):
    def build(self):
        self.setattr_device('core')
        self.setattr_device('urukul0_ch1')
        
        self.es = ExpScaffold(self)

        # Device registration
        # self.es.register_dds('dds_729')

        # Parameter registration  
        # self.setattr_argument(f'd729_frequency', 
        #                 NumberValue(ndecimals=2, default=0, unit='MHz'))
        # self.setattr_argument(f'd729_amplitude', 
        #                 NumberValue(ndecimals=2, max=1))
        # self.setattr_argument(f'd729_phase', 
        #                 NumberValue(ndecimals=2, default=0))
        # self.setattr_argument(f'd729_duration', 
        #                 NumberValue(ndecimals=2, default=1, unit='ms'))
        

    def prepare(self, **kwargs):
        # TODO
        # Load parameter current value 

        print(dir(self.es))
        print(self.d729_amplitude)
        #print(self.urukul0_ch1.get_amplitude())
        pass


    @kernel
    def run(self):
        
        # TODO 
        # Can we push this boilerplate code in a ExpScaffold run function in an elegant way?
        pass

        #Reset.reset_all(self)
        #self.init_devices()
        # #self.urukul0_ch0.sw.init()
        # #self.urukul0_ch1.power_down()
        # delay(1*s)
        # self.urukul0_ch1.sw.off()
        # self.urukul0_ch1.set_frequency(self.d729_frequency)
        # self.urukul0_ch1.set_amplitude(self.d729_amplitude)
        # self.urukul0_ch1.set_phase(self.d729_phase)
        
        # while True:
        #     self.core.break_realtime()
        #     self.urukul0_ch1.sw.pulse(self.d729_duration*ms)
        #     #self.urukul0_ch1.set_att(0*dB)
        #     self.urukul0_ch1.sw.off()
        #     delay(1*us)
            