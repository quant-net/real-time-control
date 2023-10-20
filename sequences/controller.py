from artiq.language import *


class Controller(HasEnvironment):
    def build(self, fragment_path: list[str], *args, **kwargs):
        pass

    def prepare(self):
        pass

    def is_valid_device(self, name):
        for device_name, device_attrs in self.get_device_db().items():
            if name != device_name:
                continue
            args = device_attrs.get('arguments')
            device_class = device_attrs.get('class')
            if ((args and 'channel' in args)
                    or (device_class == 'Zotino')):
                return True
        return False

    def setattr_device(self, name, *kwargs):
        if Controller(self, 'controller').is_valid_device(name):
            self.setattr_device(name)
            return True
        else:
            return False

    @kernel
    def run(self):
        self.core.reset()
        # debug statement
        print('here')
