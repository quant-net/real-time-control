from artiq.experiment import *
from sequences.device_controller import DeviceController


class RepumpD(HasEnvironment):
    def build(self):
        self.devices = ('dds_854', 'dds_866')
        self.dc = DeviceController(self)

        for d in self.devices:
            self.setattr_argument(d, StringValue(default='unk'))
            for dds_attr in self.dc.dds_attrs:
                self.setattr_argument(
                    f'{d}_{dds_attr}', NumberValue(ndecimals=2, default=1))
        self.setattr_argument(
            f'repump_d_time',
            NumberValue(ndecimals=2, default=1, unit='us'))

    def prepare(self, **kwargs):
        # Test only
        if kwargs.get('test') is True:
            self.dds_854 = 'urukul1_ch1'
            self.dds_866 = 'urukul1_ch2'

        self.attrs = []
        self.active_devices = []

        for device_ref_str, d_name in zip(
                self.devices, (self.dds_854, self.dds_866)):
            attrs = []
            self.dc.setattr_device(d_name)
            ref = self.dc.get_device_reference(d_name)
            self.active_devices.append(ref)

            for attr in self.dc.dds_attrs:
                attrs.append(eval(f'self.{device_ref_str}_{attr}'))
            self.attrs.append(attrs)

        self.durations = [
            self.repump_d_time,
            self.repump_d_time
        ]

    @kernel
    def run(self):
        for idx in range(len(self.repumpD_active_devices)):
            ref = self.dc.init_DDS(
                self.repumpD_active_devices[idx],
                self.repumpD_attrs[idx])

        with parallel:
             for idx in range(len(self.repumpD_active_devices)):
                 self.repumpD_active_devices[idx].sw.on()
                 delay(self.repumpD_durations[idx])
                 self.repumpD_active_devices[idx].sw.off()
