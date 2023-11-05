from artiq.experiment import *
from sequences.device_controller import DeviceController


class OpticalPumping(HasEnvironment):
    def build(self):
        self.devices = ('dds_729', 'dds_854', 'dds_866')
        self.dc = DeviceController(self)

        for d in self.devices:
            self.setattr_argument(d, StringValue(default='unk'))
            for dds_attr in self.dc.dds_attrs:
                self.setattr_argument(
                    f'{d}_{dds_attr}', NumberValue(ndecimals=2, default=1))
        self.setattr_argument(
            f'optical_pumping_time',
            NumberValue(ndecimals=2, default=1, unit='us'))
        self.setattr_argument(
            f'optical_pumping_continuous_time',
            NumberValue(ndecimals=2, default=1, unit='us'))
        self.setattr_argument(
            f'optical_pumping_repump_additional_time',
            NumberValue(ndecimals=2, default=1, unit='us'))

    def prepare(self, **kwargs):
        # Test only
        if kwargs.get('test') is True:
            self.dds_729 = 'urukul1_ch0'
            self.dds_854 = 'urukul1_ch1'
            self.dds_866 = 'urukul1_ch2'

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

        start = 0
        self.repump_time_854 = (
            self.optical_pumping_continuous_time
            + self.optical_pumping_repump_additional_time)
        self.repump_time_866 = (
            self.optical_pumping_continuous_time
            + (2 * self.optical_pumping_repump_additional_time))

        self.durations = [
            self.optical_pumping_continuous_time,
            self.repump_time_854,
            self.repump_time_866,
        ]

    @kernel
    def run(self):
        for idx in range(len(self.optical_pumping_active_devices)):
            ref = self.dc.init_DDS(
                self.optical_pumping_active_devices[idx],
                self.optical_pumping_attrs[idx])

        with parallel:
             for idx in range(len(self.optical_pumping_active_devices)):
                 self.optical_pumping_active_devices[idx].sw.on()
                 delay(self.optical_pumping_durations[idx])
                 self.optical_pumping_active_devices[idx].sw.off()
