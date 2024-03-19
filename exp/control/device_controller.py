from artiq.experiment import kernel
import json

class DeviceController:
    def __init__(self, sequencer):
        self._sequencer = sequencer
        self._logger = sequencer._logger

        self.device_by_class = {}
        self.ad9910_sw_devices = []
        self.ad9910_cpld_only_devices = []
        self.ttl_bidir_devices = []
        self.ttl_input_only_devices = []
        self.ttl_output_only_devices = []
        self.spi_devices = []
        self.zotino_devices = []
        self._device_names = {}

        self.cache_mapping = {
            'ad9910': self.ad9910_sw_devices,
            'spimaster': self.spi_devices,
            'ttlinout': self.ttl_bidir_devices,
            'ttlout': self.ttl_output_only_devices,
            'ttlin': self.ttl_input_only_devices,
            'zotino': self.zotino_devices,
        }

        self._upload_channel_names()
        
        self.dds_attrs = ('freq', 'amp', 'phase')
        self.unset_attr = -98765432.01

    def _upload_channel_names(self): 
        try: 
            with open("/home/quant-net/Documents/artiq/real-time-control/exp/control/device_names.json") as f:
                d = json.load(f)
                for k,v in d.items(): 
                    self._device_names.setdefault(v, k)
        except FileNotFoundError: 
            print("File 'control/device_names.json' does not exist.")

    def _setattr_all_devices(self):
        for device_name, device_attrs in self._sequencer.get_device_db().items():
            return_val = self._setattr_device(device_name)
            if return_val:
                device_class = device_attrs.get('class')
                self.device_by_class.setdefault(
                    device_class, []).append(device_name)
                
    def _setsetattr_single_device(self, dev_name): 
        device_attrs = self._sequencer.get_device_db().get(dev_name)
        device_class = device_attrs.get('class')
        self.device_by_class.setdefault(\
            device_class, []).append(dev_name)

    def _setattr_device(self, dev_name:str) -> bool:
        if self.check_valid_device(dev_name) and not hasattr(self._sequencer, dev_name):
            self._sequencer.setattr_device(dev_name)
            return True
        else:
            self._logger.warning(f'invalid device {dev_name}')
            return False

    def _track_devices_by_class(self):
        for device_class, device_names in self.device_by_class.items():
            for d in device_names:
                for k, v in self.cache_mapping.items():
                    if k == device_class.lower():
                        v.append(eval(f'self._sequencer.{d}'))

    def register_device(self, dev_name): 
        name = self.device(dev_name)
        return_val = self._setattr_device(name)
        if return_val: 
            self._setsetattr_single_device(name)

    def check_valid_device(self, name):
        for device_name, device_attrs in \
                self._sequencer.get_device_db().items():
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

    def device(self, name): 
        return self._device_names[name]

    def get_device_reference(self, name):
        return eval(f'self._sequencer.{name}')
        # self._logger.debug(name)
        # self._logger.debug(self.device(name))
        # self._logger.debug(self.device_by_class)
        # return self.device_by_class[self.device(name)]

    def setup_devices(self):
        self._sequencer.setattr_device('core')
        self._sequencer.setattr_device('scheduler')
        self._track_devices_by_class()

    @kernel
    def initialize_DDS(self, name):
        dev = self.get_device_reference(name)
        dev.init()
        dev.set()