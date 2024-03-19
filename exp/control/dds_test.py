from artiq.experiment import *



class DDSTest(EnvExperiment):
    def build(self):
        self.setattr_device('core')
        self.setattr_device('urukul0_ch1')
    
    def prepare(self):
        import logging
        self.logger = logging.getLogger('asd')

    @kernel
    def run(self):

        freq = 100 *MHz
        amp = 1.0
        attenuation = 1.0

        self.logger.debug('ciao')

        self.core.reset()
        delay(10*ms)
        self.urukul0_ch1.init()
        delay(10*ms)
        
        self.urukul0_ch1.sw.off()
        self.urukul0_ch1.set_att(1.0)
        self.urukul0_ch1.set(10*MHz, amplitude = amp)
        self.urukul0_ch1.sw.on()
