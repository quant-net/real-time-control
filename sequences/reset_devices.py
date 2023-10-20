from artiq.experiment import *
from control import Controller


class ResetDevices(EnvExperiment):
    def build(self):
        self.device_by_class = {}
        self.ttl_bidir_devices = []
        self.ttl_input_only_devices = []
        self.ttl_output_only_devices = []
        self.spi_devices = []
        self.zotino_devices = []

        self.cache_mapping = {
            'ttlinout': self.ttl_bidir_devices,
            'ttlout': self.ttl_output_only_devices,
            'ttlin': self.ttl_input_only_devices,
            'spimaster': self.spi_devices,
            'zotino': self.zotino_devices,
        }

        self.setattr_device('core')
        self._setattr_all_devices()
        self.setattr_argument(
            'option', NumberValue(precision=0, step=1, default=1))

    def prepare(self):
        self._track_devices_by_class()
        self._set_up_run_devices()

    def _track_devices_by_class(self):
        for device_class, device_names in self.device_by_class.items():
            for d in device_names:
                for k, v in self.cache_mapping.items():
                    if k == device_class.lower():
                        v.append(eval(f'self.{d}'))

    def _set_up_run_devices(self):
        if self.option == 0:
            self.devices = self.cache_mapping.get('zotino')
        elif self.option == 1:
            self.devices = self.cache_mapping.get('spimaster')
        elif self.option == 2:
            self.devices = self.cache_mapping.get('ttlinout')
        elif self.option == 3:
            self.devices = [
                *cache_mapping.get('ttlout'),
                *cache_mapping.get('ttlin')]

    def _setattr_all_devices(self):
        for device_name, device_attrs in self.get_device_db().items():
            status = Controller.setattr_device(self, device_name)
            if status is True:
                device_class = device_attrs.get('class')
                self.device_by_class.setdefault(
                    device_class, []).append(device_name)

    @kernel
    def reset_ttl(self):
        with parallel:
            for d in self.devices:
                d.on()
                delay(1*ms)
                d.off()

    @kernel
    def run(self):
        self.core.reset()
        # TODO: Zotino devices need different code
        self.reset_ttl()
