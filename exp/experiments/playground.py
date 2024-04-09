from artiq.experiment import *


class PlayGround(EnvExperiment):

    def build(self): 
        self.setattr_device('urukul0_ch0')
        self.setattr_device('core')

    def prepare(self): pass 

    def on_wrapper(device, *args, **kwargs): 
        print(device)
        print(*args)
        print(**kwargs)
        # device.on()

    def pprint(self):
        print(self)

    @kernel
    def run(self): 
        self.core.reset()
        self.core.break_realtime()

        delay(1*ms)
        self.urukul0_ch0.sw.on()