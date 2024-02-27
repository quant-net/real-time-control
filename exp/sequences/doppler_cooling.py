from artiq.experiment import *
from sequences.device_controller import DeviceController
from sequences.utils import camel_to_snake


class DopplerCooling(HasEnvironment):
    def build(self):
        self.class_name = f'{__class__.__name__}'
        self.class_prefix_name = camel_to_snake(self.class_name)

        self.devices = ('dds_397', 'dds_866')
        self.dc = DeviceController(self)

        for d in self.devices:
            self.setattr_argument(d, StringValue(default='unk'))
            for dds_attr in self.dc.dds_attrs:
                self.setattr_argument(
                    f'{d}_{dds_attr}', NumberValue(precision=2, default=1))
                self.setattr_argument(
                    f'{self.class_prefix_name}_{d}_{dds_attr}',
                    NumberValue(precision=2, default=self.dc.unset_attr),
                    group=f'{self.class_name}')

        self.setattr_argument(
            f'doppler_cooling_time',
            NumberValue(precision=2, default=1, unit='us'),
            group=f'{self.class_name}')
        self.setattr_argument(
            f'repump_time',
            NumberValue(precision=2, default=1, unit='us'),
            group=f'{self.class_name}')

    def prepare(self, **kwargs):
        # Test only
        if kwargs.get('test') is True:
            self.dds_397 = 'urukul0_ch0'
            self.dds_866 = 'urukul0_ch1'

        self.attrs = []
        self.active_devices = []
        for device_name in self.devices:
            attrs = []
            global_device_ref = f'self.{device_name}'
            local_device_ref = f'self.{class_name}_{device_name}'
            physical_device = eval(global_device_ref)
            self.dc.setattr_device(physical_device)
            ref = self.dc.get_device_reference(physical_device)
            self.active_devices.append(ref)

            for attr in self.dc.dds_attrs:
                local_attr_value = eval(f'{local_device_ref}_{attr}')
                if local_attr_value == self.dc.unset_attr:
                    attrs.append(eval(f'{global_device_ref}_{attr}'))
                else:
                    attrs.append(local_attr_value)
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

        self.core.break_realtime()

        with parallel:
             for idx in range(len(self.doppler_cooling_active_devices)):
                 self.doppler_cooling_active_devices[idx].sw.on()
                 delay(self.doppler_cooling_durations[idx])
                 self.doppler_cooling_active_devices[idx].sw.off()
