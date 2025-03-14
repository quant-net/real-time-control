from artiq.experiment import *


class PlayGround(EnvExperiment):

    def build(self): 
        self.setattr_device('urukul0_ch1')
        self.setattr_device('urukul0_cpld')
        self.setattr_device('core')

    def prepare(self): pass 

    @kernel
    def run(self): 
        self.core.reset()
        self.urukul0_cpld.init()
        #self.core.break_realtime()

        # delay(1*ms)

        # self.urukul0_ch1.init()
        # self.urukul0_ch1.set_frequency(11000000.0)
        # self.urukul0_ch1.set_att(10.0)
        # self.urukul0_ch1.sw.on()
        
        #while True:
        self.core.break_realtime()
        self.urukul0_ch1.set(50 *MHz)
        self.urukul0_ch1.set_att(10.0)
        self.urukul0_ch1.sw.on()
        delay(1*ms)
        #self.urukul0_ch1.sw.off()
        delay(1*ms)
