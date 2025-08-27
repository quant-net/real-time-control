from artiq.coredevice import urukul
from artiq.experiment import delay, kernel
from artiq.language.units import ms, us
from pathlib import Path
import json


__all__ = ['DeviceManager']


class DeviceManager:
    def __init__(self, sequencer):
        self._sequencer = sequencer
        self.logger = sequencer.logger

        self._device_names = {}
        self._device_by_class = {}

        self._max_dac_channels = 32

        self.ad9910_sw_devices = []
        self.ad9910_cpld_only_devices = []
        self.fastino_devices = []
        self.ttl_bidir_devices = []
        self.ttl_input_only_devices = []
        self.ttl_output_only_devices = []
        self.spi_devices = []
        self.zotino_devices = []

        self.cache_mapping = {
            'ad9910': self.ad9910_sw_devices,
            'ad9910_cpld': self.ad9910_cpld_only_devices,
            'fastino': self.fastino_devices,
            'spimaster': self.spi_devices,
            'ttlinout': self.ttl_bidir_devices,
            'ttlout': self.ttl_output_only_devices,
            'ttlin': self.ttl_input_only_devices,
            'zotino': self.zotino_devices,
        }

        self._upload_device_names()

    def _upload_device_names(self):
        device_mappings_file_path = Path(Path(__file__).parent.parent,
                                         'control', 'device_names.json')
        try:
            with open(device_mappings_file_path) as f:
                d = json.load(f)
                for k, v in d.items():
                    self._device_names[v] = k
        except FileNotFoundError:
            self.logger.warning(f'File {device_mappings_file_path} '
                                'does not exist.')

    def register_device(self, name):
        # From the user friendly name, retrieves the device key defined
        # in device_db.py. dev_name = dds_729, dev_key = urukul0_ch0
        dev_key = self._device_names.get(name)
        if name.endswith('_cpld') and not dev_key:
            dev_key = name

        # Checks device validity, and create the attribute
        # (eg "self.urukul0_ch0") if it doesn't exist yet.
        if not self._setattr_device(dev_key):
            return

        # Register the device in the dict _device_by_class
        self._register_device_by_class(dev_key)

        # Wrap the device driver and assign it to _sequencer.
        dev_driver = eval(f'self._sequencer.{dev_key}')
        setattr(self._sequencer, name, dev_driver)

    def _setattr_device(self, dev_key: str) -> bool:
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
                    or (device_class == 'CPLD')
                    or (device_class == 'Zotino')):
                return True
        return False

    def _register_device_by_class(self, dev_name):
        # dev_name = urukul0_ch0
        device_attrs = self._sequencer.get_device_db().get(dev_name)
        device_class = device_attrs.get('class')
        self._device_by_class.setdefault(device_class, []).append(dev_name)
        if device_class == 'AD9910':
            try:
                cpld_dev_name_prefix = dev_name.split('_')[0]
                cpld_dev_name = f'{cpld_dev_name_prefix}_cpld'
                self.register_device(cpld_dev_name)
            except Exception as e:
                self.logger.error(f'Unable to setup CPLD for urukuls {e}')

    def _track_devices_by_class(self):
        # Ex. AD9910, urukul0_ch0
        for device_class, device_names in self._device_by_class.items():
            for d in device_names:
                for k, v in self.cache_mapping.items():
                    if k == device_class.lower():
                        v.append(eval(f'self._sequencer.{d}'))
                    elif k.endswith(device_class.lower()):
                        ref = eval(f'self._sequencer.{d}')
                        if ref not in v:
                            v.append(ref)

        # Set true if there are AD9910s to initialize.
        self.initialize_ad9910 = len(self.ad9910_sw_devices) > 0

    def setup_devices(self):
        self._track_devices_by_class()

    @kernel
    def init_DDS(self):
        self.reset_DDS()
        for dds in self.ad9910_sw_devices:
            dds.init()
            delay(10 * ms)
            dds.set()
            dds.sw.off()
            dds.cfg_sw(False)

    @kernel
    def reset_DDS(self):
        # Assert MASTER_RESET signal
        delay(1 * ms)
        for cpld in self.ad9910_cpld_only_devices:
            cpld.cfg_write(cpld.cfg_reg | (1 << urukul.CFG_RST))
            delay(100 * us)
            cpld.cfg_write(cpld.cfg_reg & ~(1 << urukul.CFG_RST))
            delay(5 * ms)
            cpld.init()

    @kernel
    def init_zotino(self):
        for z in self.zotino_devices:
            i = 0
            z.init()
            delay(200 * us)
            while i < self._max_dac_channels:
                z.write_dac(i, 0)
                i = i+1
            z.load()

    @kernel
    def init_fastino(self):
        for f in self.fastino_devices:
            i = 0
            f.init()
            delay(200 * us)

            while i < self._max_dac_channels:
                f.set_dac(i, 0)
                delay(100 * us)
                i = i+1
