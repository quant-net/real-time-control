from artiq.experiment import *
from exp.control.device_controller import DeviceController
from sequences.utils import camel_to_snake


class StateReadout(HasEnvironment):
    def build(self):
        self.class_name = camel_to_snake(f'{__class__.__name__}')
        self.dds = ('dds_397', 'dds_854', 'dds_866')
        self.ttl = ('pmt')
        self.dc = DeviceController(self)

        for d in self.dds:
            self.setattr_argument(d, StringValue(default='unk'))
            for dds_attr in self.dc.dds_attrs:
                self.setattr_argument(
                    f'{d}_{dds_attr}',
                    NumberValue(ndecimals=2, default=1))
                self.setattr_argument(
                    f'{__class__.__name__}_{d}_{dds_attr}',
                    NumberValue(ndecimals=2, default=self.dc.unset_attr))

        for t in self.ttl:
            self.setattr_argument(t, StringValue(default='unk'))
            
        self.setattr_argument(
            'pmt_readout_time',
            NumberValue(ndecimals=2, default=1, unit='ms'))


    def prepare(self, **kwargs):
        if kwargs.get('test') is True:
            self.dds_397 = 'urukul2_ch0'
            self.dds_854 = 'urukul0_ch1'
            self.dds_866 = 'urukul0_ch2'
            self.pmt = 'ttl6'

        self.repump_additional = 0 # dopplercoolingrepumpadditional
        self.repump_dur_854 = 0 #(optical_pumping_continuous_duration +
                           # optical_pumping_continuous_repump_additional)

        self.dds_attrs = []
        self.active_dds = []
        self.active_ttl = []
        for idx, devices in enumerate((self.dds, self.ttl)):
            for device_name in devices:
                attrs = []
                global_device_ref = f'self.{device_name}'
                local_device_ref = f'self.{class_name}_{device_name}'
                physical_device = eval(global_device_ref)
                self.dc.setattr_device(physical_device)
                ref = self.dc.get_device_reference(physical_device)

                if idx == 0:
                    self.active_dds.append(ref)
                    for attr in self.dc.dds_attrs:
                        local_attr_value = eval(f'{local_device_ref}_{attr}')
                        if local_attr_value == self.dc.unset_attr:
                            attrs.append(eval(f'{global_device_ref}_{attr}'))
                        else:
                            attrs.append(local_attr_value)
                    self.dds_attrs.append(attrs)
                else:
                    if not self.use_camera and device_name == 'camera':
                        continue
                    self.active_ttl.append(ref)

        self.duration_397 = self.pmt_readout_time
        self.duration_866 = self.pmt_readout_time + self.repump_additional
        self.duration_854 = 5.0*us
        self.ttl_durations = [self.pmt_readout_time]

        self.dds_durations = [
            self.duration_397,
            self.duration_854,
            self.duration_866
        ]

    @kernel
    def run(self):
        self.core.reset()
        for idx in range(len(self.state_readout_active_dds)):
            ref = self.dc.init_DDS(
                self.state_readout_active_dds[idx],
                self.state_readout_dds_attrs[idx])
        self.core.break_realtime()

        with parallel:
            for idx in range(len(self.state_readout_active_dds)):
                self.state_readout_active_dds[idx].sw.on()
                delay(self.state_readout_dds_durations[idx])
                self.state_readout_active_dds[idx].sw.off()

            for idx in range(len(self.state_readout_active_ttl)):
                self.state_readout_active_ttl[idx].pulse(
                    self.state_readout_ttl_durations[idx])




# class StateReadout(HasEnvironment):
#     def build(self):
#         self.class_name = camel_to_snake(f'{__class__.__name__}')
#         self.dds = ('dds_397', 'dds_854', 'dds_866')
#         # self.ttl = ('camera', 'readout_counter')
#         self.ttl = ('pmt')
#         self.dc = DeviceController(self)

#         for d in self.dds:
#             self.setattr_argument(d, StringValue(default='unk'))
#             for dds_attr in self.dc.dds_attrs:
#                 self.setattr_argument(
#                     f'{d}_{dds_attr}',
#                     NumberValue(ndecimals=2, default=1))
#                 self.setattr_argument(
#                     f'{__class__.__name__}_{d}_{dds_attr}',
#                     NumberValue(ndecimals=2, default=self.dc.unset_attr))

#         for t in self.ttl:
#             self.setattr_argument(t, StringValue(default='unk'))

#         # self.setattr_argument(
#         #     'use_camera', BooleanValue(False))
#         # self.setattr_argument(
#         #     'camera_readout_time',
#         #     NumberValue(ndecimals=2, default=1, unit='ms'))
#         # self.setattr_argument(
#         #     'camera_transfer_additional_time',
#         #     NumberValue(ndecimals=2, default=1, unit='ms'))
#         # self.setattr_argument(
#         #     'camera_trigger_time',
#         #     NumberValue(ndecimals=2, default=1, unit='ms'))
            
#         self.setattr_argument(
#             'pmt_readout_time',
#             NumberValue(ndecimals=2, default=1, unit='ms'))

#         # print('!s', self.dds_854_freq, self.StateReadout_dds_854_freq)


#     def prepare(self, **kwargs):
#         # Test only
#         if kwargs.get('test') is True:
#             self.dds_397 = 'urukul2_ch0'
#             self.dds_854 = 'urukul0_ch1'
#             self.dds_866 = 'urukul0_ch2'
#             self.camera = 'ttl5'
#             self.readout_counter = 'ttl6'

#         self.repump_additional = 0 # dopplercoolingrepumpadditional
#         self.repump_dur_854 = 0 #(optical_pumping_continuous_duration +
#                            # optical_pumping_continuous_repump_additional)

#         self.dds_attrs = []
#         self.active_dds = []
#         self.active_ttl = []
#         for idx, devices in enumerate((self.dds, self.ttl)):
#             for device_name in devices:
#                 attrs = []
#                 global_device_ref = f'self.{device_name}'
#                 local_device_ref = f'self.{class_name}_{device_name}'
#                 physical_device = eval(global_device_ref)
#                 self.dc.setattr_device(physical_device)
#                 ref = self.dc.get_device_reference(physical_device)

#                 if idx == 0:
#                     self.active_dds.append(ref)
#                     for attr in self.dc.dds_attrs:
#                         local_attr_value = eval(f'{local_device_ref}_{attr}')
#                         if local_attr_value == self.dc.unset_attr:
#                             attrs.append(eval(f'{global_device_ref}_{attr}'))
#                         else:
#                             attrs.append(local_attr_value)
#                     self.dds_attrs.append(attrs)
#                 else:
#                     if not self.use_camera and device_name == 'camera':
#                         continue
#                     self.active_ttl.append(ref)

#         if self.use_camera:
#             self.duration_397 = (
#                 self.camera_readout_time
#                 + self.camera_transfer_additional_time)
#             self.duration_866 = (
#                 self.camera_readout_time
#                 + self.repump_additional
#                 + self.camera_transfer_additional_time)
#             self.ttl_durations = [
#                 self.camera_trigger_time,
#                 self.camera_readout_time,
#             ]
#         else:
#             self.duration_397 = self.pmt_readout_time
#             self.duration_866 = (
#                 self.pmt_readout_time
#                 + self.repump_additional)
#             self.ttl_durations = [
#                 self.pmt_readout_time
#             ]
#         self.duration_854 = 5.0*us

#         self.dds_durations = [
#             self.duration_397,
#             self.duration_854,
#             self.duration_866
#         ]

#     @kernel
#     def run(self):
#         self.core.reset()
#         for idx in range(len(self.state_readout_active_dds)):
#             ref = self.dc.init_DDS(
#                 self.state_readout_active_dds[idx],
#                 self.state_readout_dds_attrs[idx])
#         self.core.break_realtime()

#         with parallel:
#             for idx in range(len(self.state_readout_active_dds)):
#                 self.state_readout_active_dds[idx].sw.on()
#                 delay(self.state_readout_dds_durations[idx])
#                 self.state_readout_active_dds[idx].sw.off()

#             for idx in range(len(self.state_readout_active_ttl)):
#                 self.state_readout_active_ttl[idx].pulse(
#                     self.state_readout_ttl_durations[idx])
