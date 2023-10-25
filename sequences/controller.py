from artiq.language import *


class Controller(HasEnvironment):
    def build(self, fragment_path: list[str], *args, **kwargs):
        pass

    def prepare(self):
        pass

    def is_valid_device(self, name: str):
        '''
        Checks to see if device is a supported physical device.
        Currently supports:
             1) TTL: TTLOut/TTLInOut (these have channels in the device_db)
             2) DDS (AD9910)
             3) Zotino
        '''
        for device_name, device_attrs in self.get_device_db().items():
            if name != device_name:
                continue
            args = device_attrs.get('arguments')
            device_class = device_attrs.get('class')
            if ((args and 'channel' in args)
                or (device_class == 'AD9910')
                    or (device_class == 'Zotino')):
                return True
        return False

    def setattr_device(self, name: str -> bool):
        '''
        Sets up a valid device in the local environment and can be
        referenced by calling self."device_name"

        Returns True if successful or False if unable to do so
        '''
        try:
            if Controller(self, 'controller').is_valid_device(name):
                self.setattr_device(name)
                return True
            else:
                return False
        except Exception:
            return False

    def get_device_reference(self, name):
        '''
        Returns device reference in the local environment if
        set up of device uses setattr_device
        '''
        return eval(f'self.{name}')

    @kernel
    def init_DDS(self, name: str, attrs: list):
        '''
        kernel level operation that initializes DDS devices
        and sets up attributes based on the current structure of
        0: frequency
        1: amplitude
        2: attenuation (optional)
        '''
        name.init()
        name.set_frequency(attrs[0])
        name.set_amplitude(attrs[1])
        if len(attrs) == 3:
            name.set_att(attrs[-1])

    @kernel
    def run(self):
        # debug only
        self.core.reset()
        print('here')
