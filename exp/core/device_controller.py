from artiq.experiment import delay, kernel, NumberValue
from artiq.language.units import *
import json, os


class DeviceController:
    def __init__(self, sequencer):
        self._sequencer = sequencer
        self.logger = sequencer.logger

        self.initialize_ad9910 = False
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

    def _upload_channel_names(self): 
        try: 
            filename = os.path.join('/home/quant-net/Documents/artiq/real-time-control/exp','core/device_names.json')
            with open(filename) as f:
                d = json.load(f)
                for k,v in d.items(): 
                    self._device_names.setdefault(v, k)
        except FileNotFoundError: 
            print(f"File {filename} does not exist.")

    # def _setattr_all_devices(self):
    #     for device_name, device_attrs in self._sequencer.get_device_db().items():
    #         return_val = self._setattr_device(device_name)
    #         if return_val:
    #             device_class = device_attrs.get('class')
    #             self.device_by_class.setdefault(
    #                 device_class, []).append(device_name)
                
    def _setsetattr_single_device(self, dev_name): 
        device_attrs = self._sequencer.get_device_db().get(dev_name)
        device_class = device_attrs.get('class')
        self.device_by_class.setdefault(\
            device_class, []).append(dev_name)

    def _setattr_device(self, dev_name:str) -> bool:
        if not self.check_valid_device(dev_name): 
            self.logger.warning(f'invalid device {dev_name}')
            return False
        
        if not hasattr(self._sequencer, dev_name):
            self._sequencer.setattr_device(dev_name)
        
        return True

    def _track_devices_by_class(self):
        for device_class, device_names in self.device_by_class.items():
            for d in device_names:
                for k, v in self.cache_mapping.items():
                    if k == device_class.lower():
                        v.append(eval(f'self._sequencer.{d}'))
        
        # Set true if there are AD9910s to initialize. 
        self.initialize_ad9910 = len(self.ad9910_sw_devices) > 0             

    def register_device(self, user_friendly_name): 
        dev_name = self._device_names[user_friendly_name]
        return_val = self._setattr_device(dev_name)
        if return_val: 
            self._setsetattr_single_device(dev_name)
            setattr(self._sequencer, user_friendly_name, eval(f'self._sequencer.{dev_name}'))

            # Register DDS parameters
            if user_friendly_name.split('_')[0] == 'dds':                            
                laser_name = user_friendly_name.split('_')[1]
                self._sequencer.register_parameter('freq_'+laser_name,
                                    NumberValue(default=80000000, unit='MHz'))
                self._sequencer.register_parameter('att_'+laser_name,
                                    NumberValue(default=30, unit='dB'))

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

    def setup_devices(self):
        self._track_devices_by_class()

    @kernel
    def init_DDS(self):
        for dds in self.ad9910_sw_devices:
            dds.init()
            delay(10 * ms)
            dds.set()