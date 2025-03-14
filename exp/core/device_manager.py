from artiq.experiment import delay, kernel
from artiq.language.units import *
import json, os


__all__ = ['DeviceManager']


# class _DeviceWrapper: 
#     override_methods = [
#         # TTL OUT
#         'on', 'off', 'pulse_mu', 'pulse', 
        
#         # TTL INOUT
#         'count', 

#         # AD9910
#         'set_frequency', 'set_att', 'set_phase']

#     def __init__(self, device_manager, device, device_name): 
#         self._device_manager = device_manager
#         self._device = device
#         self._device_name = device_name
#         self.tm = self._device_manager._sequencer.tm

#         # Gets all non magic methods 
#         methods = self._non_magic_methods() 
#         if self._device_manager._sequencer.enable_time_profiling: 
#             methods = [nmm for nmm in methods if nmm not in self.override_methods]

#         # Create all non magic and not overloaded methods
#         for m_name in methods: 
#             setattr(self, m_name, getattr(device, m_name))

#         # Create override methods only if they exist in _device
#         for m_name in self.override_methods:
#             if hasattr(self._device, m_name): 
#                 self._register_method(m_name)
            
#     def _non_magic_methods(self): 
#         attributes = dir(self._device)
#         return [attr for attr in attributes if callable(getattr(self._device, attr)) and not attr.startswith('__') and not attr.endswith('__')]

#     def _register_method(self, method_name): 
#         asdasd = self.asd(method_name)
#         setattr(self, method_name, asdasd)

#     def asd(self, method_name):
#         def method(args): 
#             print('asd')
#             res = getattr(self._device, method_name)
#             print('asd')
#             try:
#                 res(0.0)
#             except Exception as e:
#                 print("Error", e)

#             print('asd')
#             try:
#                 return res(80.0e6)
#             except Exception as e:
#                 print("Error", e)
            
#             return
#         method.__name__ = method_name        
#         return method


    # def _wrapped_method(self, method_name):
    #     mtd = getattr(self._device, method_name)

    #     def method(args): 
    #         print(args)
    #         # self._device_manager._sequencer.register_event(self._device_name,   method_name, args)
            

    #         #eval(f'{device}.{method_name}({args})')
    #         # This is equivalent
    #         # getattr(device, method_name)(args)

    #         # for f in dir(device):                
    #         #     if f != method_name:
    #         #         continue
    #         #     print(f)
    #         #     getattr(device, f)(args)          
    #         print('Method executed')
                        
    #     return method 

class DeviceManager: 
    def __init__(self, sequencer):
        self._sequencer = sequencer
        self.logger = sequencer.logger

        self._device_names = {}
        self._device_by_class = {}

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

        self._upload_device_names()

    def _upload_device_names(self): 
        try: 
            filename = os.path.join('/home/quant-net/Documents/artiq/real-time-control/exp','core/device_names.json')
            with open(filename) as f:
                d = json.load(f)
                for k, v in d.items(): 
                    self._device_names[v] = k
        except FileNotFoundError: 
            self.logger.warning(f"File {filename} does not exist.")

    def register_device(self, name): 
        # From the user friendly name, retrieves the device key defined in device_db.py. dev_name = dds_729, dev_key = urukul0_ch0
        dev_key = self._device_names[name]
        
        # Checks device validity, and create the attribute (ex "self.urukul0_ch0") if it doesn't exist yet.  
        if not self._setattr_device(dev_key): 
            return  
        
        # Register the device in the dict _device_by_class
        self._register_device_by_class(dev_key)

        # Wrap the device driver and assign it to _sequencer. 
        dev_driver = eval(f'self._sequencer.{dev_key}')
        setattr(self._sequencer, name, dev_driver) 

        # dev_wrapper = _DeviceWrapper(self, dev_driver, name)
        # setattr(self._sequencer, name, dev_wrapper) 

        # device_attrs = self._sequencer.get_device_db().get(dev_key)
        # device_class = device_attrs.get('class')
        # if device_class.lower() == 'ad9910' and hasattr(dev_driver, 'sw'):
        #     dev_sw_wrapper = _DeviceWrapper(self, dev_driver.sw, name)
        #     dev_sw_name = "ttl_" + name.split("_")[1]
        #     setattr(self._sequencer, dev_sw_name, dev_sw_wrapper)

    def _setattr_device(self, dev_key:str) -> bool:
        if not self.check_valid_device(dev_key): 
            self.logger.warning(f'invalid device {dev_key}')
            return False
        if not hasattr(self._sequencer, dev_key):
            self._sequencer.setattr_device(dev_key)
        return True
    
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

    def _register_device_by_class(self, dev_name): 
        # dev_name = urukul0_ch0
        device_attrs = self._sequencer.get_device_db().get(dev_name)
        device_class = device_attrs.get('class')
        self._device_by_class.setdefault(device_class, []).append(dev_name)

    def _track_devices_by_class(self):
        # Ex. AD9910, urukul0_ch0
        for device_class, device_names in self._device_by_class.items():
            for d in device_names:
                for k, v in self.cache_mapping.items():
                    if k == device_class.lower():
                        v.append(eval(f'self._sequencer.{d}'))
        
        # Set true if there are AD9910s to initialize. 
        self.initialize_ad9910 = len(self.ad9910_sw_devices) > 0             

    def setup_devices(self):
        self._track_devices_by_class()

    @kernel
    def init_DDS(self):
        for dds in self.ad9910_sw_devices:
            dds.init()
            delay(10 * ms)
            dds.set()













# class DeviceController:
#     def __init__(self, sequencer):
#         self._sequencer = sequencer
#         self.logger = sequencer.logger

#         self.device_by_class = {}
#         self.ad9910_sw_devices = []
#         self.ad9910_cpld_only_devices = []
#         self.ttl_bidir_devices = []
#         self.ttl_input_only_devices = []
#         self.ttl_output_only_devices = []
#         self.spi_devices = []
#         self.zotino_devices = []
#         self._device_names = {}

#         self.cache_mapping = {
#             'ad9910': self.ad9910_sw_devices,
#             'spimaster': self.spi_devices,
#             'ttlinout': self.ttl_bidir_devices,
#             'ttlout': self.ttl_output_only_devices,
#             'ttlin': self.ttl_input_only_devices,
#             'zotino': self.zotino_devices,
#         }

#         self._upload_channel_names()

#     def _upload_channel_names(self): 
#         try: 
#             filename = os.path.join('/home/quant-net/Documents/artiq/real-time-control/exp','core/device_names.json')
#             with open(filename) as f:
#                 d = json.load(f)
#                 for k,v in d.items(): 
#                     self._device_names.setdefault(v, k)
#         except FileNotFoundError: 
#             print(f"File {filename} does not exist.")

#     def register_device(self, user_friendly_name): 
#         # user_friendly_name = dds_729
#         # dev_name = urukul0_ch0
#         dev_name = self._device_names[user_friendly_name]
#         return_val = self._setattr_device(dev_name)
#         if not return_val:
#             return  
#         self._register_device_by_class(dev_name)
#         setattr(self._sequencer, user_friendly_name, eval(f'self._sequencer.{dev_name}'))

#     def _register_device_by_class(self, dev_name): 
#         # dev_name = urukul0_ch0
#         device_attrs = self._sequencer.get_device_db().get(dev_name)
#         device_class = device_attrs.get('class')
#         self.device_by_class.setdefault(device_class, []).append(dev_name)

#     def _setattr_device(self, dev_name:str) -> bool:
#         if not self.check_valid_device(dev_name): 
#             self.logger.warning(f'invalid device {dev_name}')
#             return False
#         if not hasattr(self._sequencer, dev_name):
#             self._sequencer.setattr_device(dev_name)
#         return True

#     def _track_devices_by_class(self):
#         # Ex. AD9910, urukul0_ch0
#         for device_class, device_names in self.device_by_class.items():
#             for d in device_names:
#                 for k, v in self.cache_mapping.items():
#                     if k == device_class.lower():
#                         v.append(eval(f'self._sequencer.{d}'))
        
#         # Set true if there are AD9910s to initialize. 
#         self.initialize_ad9910 = len(self.ad9910_sw_devices) > 0             

#     def check_valid_device(self, name):
#         for device_name, device_attrs in \
#                 self._sequencer.get_device_db().items():
#             if name != device_name:
#                 continue
#             args = device_attrs.get('arguments')
#             device_class = device_attrs.get('class')
#             if ((args and 'channel' in args)
#                     or (device_class == 'AD9910' and
#                         args.get('sw_device'))
#                     or (device_class == 'Zotino')):
#                 return True
#         return False

#     def setup_devices(self):
#         self._track_devices_by_class()

#     @kernel
#     def init_DDS(self):
#         for dds in self.ad9910_sw_devices:
#             dds.init()
#             delay(10 * ms)
#             dds.set()