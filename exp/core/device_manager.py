from artiq.coredevice import urukul
from artiq.experiment import delay, kernel
from artiq.language.units import ms, us
from pathlib import Path
import json

__all__ = ['DeviceManager']

__author__ = 'Elia Perego, You-Wei Cheah'


class DeviceManager:
    """
    Manage ARTIQ device registration for an experiment interface.

    DeviceManager reads friendly-name mappings from control/device_names.json,
    registers requested devices on the owning sequencer, tracks them by ARTIQ
    hardware class, and exposes cached device lists used by kernel initialization
    routines.
    """

    def __init__(self, sequencer):
        """
        Initialize device caches for a sequencer.

        Args:
            sequencer: ExperimentInterface instance that owns the ARTIQ device
                attributes and provides logger, setattr_device(), and
                get_device_db().

        Side effects:
            Loads the friendly-name to device-key mapping from
            control/device_names.json.
        """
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
        """
        Load friendly device-name mappings from control/device_names.json.

        The JSON file maps ARTIQ device keys to user-facing names. This method
        reverses that mapping so register_device() can look up a device key
        from a friendly name such as 'dds_729'.

        Side effects:
            Populates self._device_names. Logs a warning if the mapping file is
            missing.
        """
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
        """
        Register a friendly device name on the sequencer.

        Args:
            name (str): Friendly device name, such as 'dds_729', or a direct
                CPLD key ending in '_cpld'.

        Side effects:
            Calls setattr_device() for the resolved ARTIQ device key, tracks
            the device by hardware class, and attaches the driver to the
            sequencer under the friendly name.
        """
        # From the user friendly name, retrieves the device key defined
        # in device_db.py. dev_name = dds_729, dev_key = urukul0_ch0
        dev_key = self._device_names.get(name)
        if name.endswith('_cpld') and not dev_key:
            dev_key = name

        # Checks device validity, and create the attribute
        # (eg "self.urukul0_ch0") if it doesn't exist yet.
        if not self._setattr_device(dev_key):
            self.logger.warning(
                f'Invalid device: {dev_key}. Sequence name mapping: {name}')
            return

        # Register the device in the dict _device_by_class
        self._register_device_by_class(dev_key)

        # Wrap the device driver and assign it to _sequencer.
        dev_driver = eval(f'self._sequencer.{dev_key}')
        setattr(self._sequencer, name, dev_driver)

    def _setattr_device(self, dev_key: str) -> bool:
        """
        Ensure an ARTIQ device key is valid and attached to the sequencer.

        Args:
            dev_key (str): Device key from device_db.py.

        Returns:
            bool: True when the device is valid and attached, otherwise False.

        Side effects:
            Calls sequencer.setattr_device() when the attribute is not already
            present. Logs a warning for invalid devices.
        """
        if not self.check_valid_device(dev_key):
            return False
        if not hasattr(self._sequencer, dev_key):
            self._sequencer.setattr_device(dev_key)
        return True

    def check_valid_device(self, name):
        """
        Check whether a device key is supported by this manager.

        Args:
            name (str): Device key from the ARTIQ device database.

        Returns:
            bool: True for channel-based devices, AD9910 devices with switch
            devices, CPLDs, and Zotinos. False otherwise.
        """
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
        """
        Track a registered device by ARTIQ hardware class.

        Args:
            dev_name (str): Device key that has already been attached to the
                sequencer.

        Side effects:
            Updates self._device_by_class. For AD9910 channels, also attempts
            to register the associated CPLD device.
        """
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
        """
        Populate per-class device caches from registered devices.

        Side effects:
            Appends attached device drivers to the relevant cache lists, such as
            ad9910_sw_devices, ad9910_cpld_only_devices, zotino_devices, and
            fastino_devices. Sets initialize_ad9910 according to whether any
            AD9910 switch devices were registered.
        """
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
        """
        Finalize registered device caches.

        Called after experiment build-time device registration so kernel
        initialization helpers can iterate over cached device lists.
        """
        self._track_devices_by_class()

    @kernel
    def init_DDS(self):
        """
        Initialize registered AD9910 DDS channels.

        Side effects:
            Resets associated CPLDs, initializes each AD9910, applies default
            DDS settings, switches RF output off, and disables CFG switch mode.
        """
        self.reset_DDS()
        for dds in self.ad9910_sw_devices:
            dds.init()
            delay(10 * ms)
            dds.set()
            dds.sw.off()
            dds.cfg_sw(False)

    @kernel
    def reset_DDS(self):
        """
        Reset and initialize registered AD9910 CPLDs.

        Side effects:
            Pulses the Urukul MASTER_RESET bit on each tracked CPLD and calls
            cpld.init().
        """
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
        """
        Initialize registered Zotino DAC devices and zero their channels.

        Side effects:
            Calls init(), writes zero to each DAC channel up to
            self._max_dac_channels, and loads the outputs.
        """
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
        """
        Initialize registered Fastino DAC devices and zero their channels.

        Side effects:
            Calls init() and sets each DAC channel up to self._max_dac_channels
            to zero.
        """
        for f in self.fastino_devices:
            i = 0
            f.init()
            delay(200 * us)

            while i < self._max_dac_channels:
                f.set_dac(i, 0)
                delay(100 * us)
                i = i+1
