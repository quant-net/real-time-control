from artiq.experiment import *
from sequences.device_controller import DeviceController
from sequences.utils import camel_to_snake


class SidebandCooling(HasEnvironment):
    def build(self):
        self.class_name = f'{__class__.__name__}'
        self.class_prefix_name = camel_to_snake(self.class_name)

        self.devices = ('dds_729', 'dds_854', 'dds_866')
        self.dc = DeviceController(self)

        for d in self.devices:
            self.setattr_argument(d, StringValue(default='unk'))
            for dds_attr in self.dc.dds_attrs:
                self.setattr_argument(
                    f'{d}_{dds_attr}',
                    NumberValue(ndecimals=2, default=1))
                self.setattr_argument(
                    f'{self.class_prefix_name}_{d}_{dds_attr}',
                    NumberValue(ndecimals=2, default=self.dc.unset_attr),
                    group=f'{self.class_name}')

        self.setattr_argument(
            'stark_shift', NumberValue(ndecimals=2, default=1),
            group=f'{self.class_name}')
        self.setattr_argument(
            f'sideband_cooling_continuous_time',
            NumberValue(ndecimals=2, default=1, unit='ms'),
            group=f'{self.class_name}')
        self.setattr_argument(
            f'optical_pumping_repump_additional_time',
            NumberValue(ndecimals=2, default=1, unit='ms'),
            group=f'{self.class_name}')
        self.setattr_argument(
            f'sideband_carrier',
            StringValue(default='unk'),
            group=f'{self.class_name}')
        self.setattr_argument(
            f'sideband',
            NumberValue(ndecimals=0, default=1),
            group=f'{self.class_name}')
        self.setattr_argument(
            f'sideband_order',
            NumberValue(ndecimals=2, default=1),
            group=f'{self.class_name}')

    def prepare(self, **kwargs):
        # Test only
        if kwargs.get('test') is True:
            self.dds_729 = 'urukul0_ch0'
            self.dds_854 = 'urukul0_ch1'
            self.dds_866 = 'urukul0_ch2'

        self.attrs = []
        self.active_devices = []
        for device_name in self.devices:
            attrs = []
            global_device_ref = f'self.{device_name}'
            local_device_ref = f'self.{__class__.__name__}_{device_name}'
            physical_device = eval(global_device_ref)
            self.dc.setattr_device(physical_device)
            ref = self.dc.get_device_reference(physical_device)
            self.active_devices.append(ref)

            for attr in self.dc.dds_attrs:
                local_attr_value = eval(f'{local_device_ref}_{attr}')
                # TODO freq translation
                # if device_name == 'dds_729' and attr == 'freq':
                #     attrs.append()
                if local_attr_value == self.dc.unset_attr:
                    attrs.append(eval(f'{global_device_ref}_{attr}'))
                else:
                    attrs.append(local_attr_value)
            self.attrs.append(attrs)

        self.repump_time_854 = (
            self.sideband_cooling_continuous_time
            + self.optical_pumping_repump_additional_time)
        self.repump_time_866 = (
            self.sideband_cooling_continuous_time
            + (2 * self.optical_pumping_repump_additional_time))

        self.durations = [
            self.sideband_cooling_continuous_time,
            self.repump_time_854,
            self.repump_time_866
        ]

    @kernel
    def run(self):
        for idx in range(len(self.sideband_cooling_active_devices)):
            ref = self.dc.init_DDS(
                self.sideband_cooling_active_devices[idx],
                self.sideband_cooling_attrs[idx])

        self.core.break_realtime()

        with parallel:
             for idx in range(len(self.sideband_cooling_active_devices)):
                 self.sideband_cooling_active_devices[idx].sw.on()
                 delay(self.sideband_cooling_durations[idx])
                 self.sideband_cooling_active_devices[idx].sw.off()
