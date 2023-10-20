import logging

from artiq.language import *
from time import sleep


class Controller(HasEnvironment):
    def build(self, fragment_path: list[str], *args, **kwargs):
        pass

    def prepare(self):
        pass

    def is_valid_device(self, name):
        for device_name, device_attrs in self.get_device_db().items():
            if (name == device_name
                    and device_attrs.get('type') == 'local'):
                return True
        return False

    def setattr_device(self, name, *kwargs):
        if Controller(self, 'controller').is_valid_device(name):
            self.setattr_device(name)
        else:
            return False

    @kernel
    def run(self):
        self.core.reset()
        # debug statement
        print('here')
