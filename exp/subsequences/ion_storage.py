from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import parallel
from artiq.language import *

class IonStorage(ExperimentInterface):
    @reimplement
    def exp_devices(self): 
        self.dm.register_device('dds_866')
        self.dm.register_device('dds_397')

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_397')
        #self.pm.db.save_registered_parameters(self)

    @kernel
    def sequence(self): 

        # TODO: set_frequency does not work as intended
        # But set(...) changes a lot of things, perhaps
        # better to set each parameter separately

        time = 8
        delay(time * us)
        
        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        delay(time * us)

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        delay(time * us)

        with parallel: 
            self.root.dds_397.sw.on() 
            self.root.dds_866.sw.on()
        
        # YWC: Some delay probably needed, trying with the default delay
        delay(time * us)