from artiq.experiment import *
from exp.control.device_controller import DeviceController
from exp.control.hardware_configuration import hardware_configuration
from sequences.utils import camel_to_snake


class ExpScaffold(EnvExperiment):
    def __init__(self): 
        super().__init__()
        self.device = {}
        self.param_db = {}
        self.class_name = camel_to_snake(f'{self.__class__.__name__}')
        self.dc = DeviceController(self)


    # TODO
    # per TTL ?? 
    def register_dds(self, device_name):
        self.dc.setattr_device(hardware_configuration[device_name])


    def register_param(self, par_name, par): 
        self.setattr_argument(f'{self.class_name}_{par_name}', par, 
                              group=self.__class__.__name__)
        

    def parameter(self, par_name): 
            return eval(f'{self.class_name}_{par_name}')
                        

    # TODO 
    # Scrivi questa funzione
    def init_devices(self): 
        for d in self.device.values(): 
            d.ini
        pass
