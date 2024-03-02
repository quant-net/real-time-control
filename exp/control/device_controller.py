from artiq.experiment import *
import logging

_log = logging.getLogger(__name__)

class DeviceController:
    def __init__(self, sequencer):
        self.sequencer = sequencer
        self._log = _log

        self.device_by_class = {}
        self.ad9910_sw_devices = []
        self.ad9910_cpld_only_devices = []
        self.ttl_bidir_devices = []
        self.ttl_input_only_devices = []
        self.ttl_output_only_devices = []
        self.spi_devices = []
        self.zotino_devices = []

        self.cache_mapping = {
            'ad9910': self.ad9910_sw_devices,
            'spimaster': self.spi_devices,
            'ttlinout': self.ttl_bidir_devices,
            'ttlout': self.ttl_output_only_devices,
            'ttlin': self.ttl_input_only_devices,
            'zotino': self.zotino_devices,
        }

        self.dds_attrs = ('freq', 'amp', 'phase')
        self.unset_attr = -98765432.01

    def _setattr_all_devices(self):
        for device_name, device_attrs in self.sequencer.get_device_db().items():
            return_val = self.setattr_device(device_name)
            if return_val:
                device_class = device_attrs.get('class')
                self.device_by_class.setdefault(
                    device_class, []).append(device_name)

    def _track_devices_by_class(self):
        for device_class, device_names in self.device_by_class.items():
            for d in device_names:
                for k, v in self.cache_mapping.items():
                    if k == device_class.lower():
                        v.append(self.get_device_reference(d))

    def check_valid_device(self, name):
        for device_name, device_attrs in \
                self.sequencer.get_device_db().items():
            if name != device_name:
                continue
            args = device_attrs.get('arguments')
            device_class = device_attrs.get('class')
            if ((args and 'channel' in args)
                    or (device_class == 'AD9910' and
                        args.get('sw_device'))
                    or (device_class == 'Zotino')):
                return True
        return False

    def get_device_reference(self, name):
        return eval(f'self.sequencer.{name}')

    def setattr_device(self, name):

        if self.check_valid_device(name):
            self.sequencer.setattr_device(name)
            return True
        else:
            self._log.info(f'Invalid device {name}')
            return False

    def setup_devices(self):
        self.sequencer.setattr_device('core')
        self._setattr_all_devices()
        self._track_devices_by_class()

    @kernel
    def init_DDS(self, name, attrs):
        _log.info(name, attrs)
        name.init()
        name.set_frequency(attrs[0])
        name.set_amplitude(attrs[1])
        if len(attrs) == 3:
            name.set_phase(attrs[-1])