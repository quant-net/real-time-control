import json

from artiq.experiment import * 
from subsequences.reset_all import Reset
from control.device_controller import DeviceController
from control.parameter_database import ParameterDatabase

class RabiExcitation(EnvExperiment):
    def build(self):
        self.dc = DeviceController(self)
        self.pdb = ParameterDatabase(self)

        self.pdb.register_param(f'frequency_729', 
                               NumberValue(precision=2, default=1000000, unit='MHz'))
        
        self.pdb.serialize()

    def prepare(self, **kwargs):
        pass
        # with open("config.json") as f:
        #     d = json.load(f)

        # class_parameters = d.get("parameters").get("rabi_excitation")
        # print(dir(class_parameters))
            
        # self.frequency_729 = float(class_parameters.get("frequency_729").get("value"))

    @kernel
    def run(self):
        self.core.reset()
        delay(10*ms)
        self.urukul0_ch0.init()
        delay(10*ms)

        freq = 100 *MHz
        amp = 1.0
        attenuation = 1.0

        self.urukul0_ch0.sw.off()

        self.urukul0_ch0.set_att(attenuation)
        self.urukul0_ch0.set(self.frequency_729, amplitude = amp)
        self.urukul0_ch0.sw.on()