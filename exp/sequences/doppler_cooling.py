from artiq.experiment import *
from sequences.device_controller import DeviceController


class DopplerCooling(HasEnvironment):
    def build(self):
        self.devices = ('dds_397', 'dds_866')
        self.dc = DeviceController(self)

        for d in self.devices:
            self.setattr_argument(d, StringValue(default='unk'))
            for dds_attr in self.dc.dds_attrs:
                self.setattr_argument(
                    f'{d}_{dds_attr}', NumberValue(ndecimals=2, default=1))

        self.setattr_argument(
            f'doppler_cooling_time',
            NumberValue(ndecimals=2, default=1, unit='us'))
        self.setattr_argument(
            f'repump_time',
            NumberValue(ndecimals=2, default=1, unit='us'))

    def prepare(self, **kwargs):
        # Test only
        if kwargs.get('test') is True:
            self.dds_397 = 'urukul1_ch0'
            self.dds_866 = 'urukul1_ch1'

        self.attrs = []
        self.active_devices = []
        for device_name in self.devices:
            attrs = []
            local_device_ref = f'self.{device_name}'
            physical_device = eval(local_device_ref)

            self.dc.setattr_device(physical_device)
            ref = self.dc.get_device_reference(physical_device)
            self.active_devices.append(ref)
            for attr in self.dc.dds_attrs:
                attrs.append(eval(f'{local_device_ref}_{attr}'))
            self.attrs.append(attrs)

        self.durations = [
            self.doppler_cooling_time,
            self.repump_time
        ]

    @kernel
    def run(self):
        for idx in range(len(self.doppler_cooling_active_devices)):
            ref = self.dc.init_DDS(
                self.doppler_cooling_active_devices[idx],
                self.doppler_cooling_attrs[idx])

        with parallel:
             for idx in range(len(self.doppler_cooling_active_devices)):
                 self.doppler_cooling_active_devices[idx].sw.on()
                 delay(self.doppler_cooling_durations[idx])
                 self.doppler_cooling_active_devices[idx].sw.off()
