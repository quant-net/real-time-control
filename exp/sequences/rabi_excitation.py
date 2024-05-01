from artiq.experiment import *
from sequences.device_controller import DeviceController
from sequences.reset_all import Reset
from sequences.utils import camel_to_snake


class RabiExcitation(HasEnvironment):
    def build(self):
        self.class_name = f'{__class__.__name__}'
        self.class_prefix_name = camel_to_snake(self.class_name)

        self.devices = ('dds_729',)
        self.dc = DeviceController(self)

        for d in self.devices:
            self.setattr_argument(d, StringValue(default='unk'))
            for dds_attr in self.dc.dds_attrs:
                self.setattr_argument(
                    f'{d}_{dds_attr}',
                    NumberValue(precision=2, default=1))
                self.setattr_argument(
                    f'{self.class_prefix_name}_{d}_{dds_attr}',
                    NumberValue(precision=2, default=self.dc.unset_attr),
                    group=f'{self.class_name}')

        self.setattr_argument(
            f'rabi_excitation_time',
            NumberValue(precision=2, default=1, unit='us'),
            group=f'{self.class_name}')
        self.setattr_argument(
            f'rabi_excitation_phase',
            NumberValue(precision=2, default=1, unit='us'),
            group=f'{self.class_name}')
        self.setattr_argument(
            'rabi_excitation_use_modified_dds',
            BooleanValue(False),
            group=f'{self.class_name}')

        self.amplitude_off = 0*dB
        self.frequency_advance_time = 6*us

    def prepare(self, **kwargs):
        # Test only
        if kwargs.get('test') is True:
            self.dds_729 = 'urukul0_ch0'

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
                if self.rabi_excitation_use_modified_dds and attr == 'amp':
                    attrs.append(self.amplitude_off)
                else:
                    local_attr_value = eval(f'{local_device_ref}_{attr}')
                    if local_attr_value == self.dc.unset_attr:
                        attrs.append(eval(f'{global_device_ref}_{attr}'))
                    else:
                        attrs.append(local_attr_value)
            self.attrs.append(attrs)

        if self.rabi_excitation_use_modified_dds:
            self.durations = [self.frequency_advance_time]
        else:
            self.durations = [self.rabi_excitation_time]

    @kernel
    def run(self):
        self.core.reset()
        Reset.reset_all(self)
        for idx in range(len(self.rabi_excitation_active_devices)):
            ref = self.dc.init_DDS(
                self.rabi_excitation_active_devices[idx],
                self.rabi_excitation_attrs[idx])

        self.core.break_realtime()

        with parallel:
             for idx in range(len(self.rabi_excitation_active_devices)):
                 self.rabi_excitation_active_devices[idx].sw.on()
                 delay(self.rabi_excitation_durations[idx])
                 self.rabi_excitation_active_devices[idx].sw.off()
