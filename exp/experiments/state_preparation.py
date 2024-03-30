# from artiq.experiment import *
# from exp.control.device_controller import DeviceController
# from subsequences.doppler_cooling import DopplerCooling
# from subsequences.empty_sequence import EmptySequence
# from subsequences.optical_pumping import OpticalPumping
# from subsequences.sideband_cooling import SidebandCooling
# from subsequences.repumpD import RepumpD
# from subsequences.reset_all import Reset
# from utils.rtc_utils import RTCUtils


# class StatePreparation(EnvExperiment):
#     def build(self):
#         self.setattr_device('core')
#         self.dc = DeviceController(self)
#         self.dc.setup_devices()
#         self.sp = StatePreparationEnv(self, self.dc)

#     def prepare(self):
#         self.sp.dc = self.dc
#         self.sp.prepare(test=True)

#     @kernel
#     def run(self):
#         self.sp.run()


# class StatePreparationEnv(HasEnvironment):

#     def build(self, dc=None):
#         self.setattr_device('core')
#         if dc is None:
#             self.dc = DeviceController(self)
#             self.dc.setup_devices()
#         else:
#             self.dc = dc
#         self.doppler_cooling = DopplerCooling(self)
#         self.optical_pumping = OpticalPumping(self)
#         self.empty_sequence = EmptySequence(self)
#         self.sideband_cooling = SidebandCooling(self)
#         self.repumpD = RepumpD(self)

#         self.setattr_argument(
#             'enable_precooling_sideband_option_0', BooleanValue(default=True))
#         self.setattr_argument(
#             'enable_precooling_sideband_option_1', BooleanValue(default=True))
#         self.setattr_argument(
#             'enable_precooling_sideband_option_2', BooleanValue(default=True))
#         self.setattr_argument(
#             'enable_precooling_optical_pumping', BooleanValue(default=True))
#         self.setattr_argument(
#             'enable_precooling_sideband', BooleanValue(default=True))
#         self.setattr_argument(
#             'enable_cooling_sideband', BooleanValue(default=True))

#         self.setattr_argument(
#             f'precooling_sideband_cycles',
#             NumberValue(ndecimals=0, scale=1, step=1, default=1, type='int', min=1))
#         self.setattr_argument(
#             f'sideband_cooling_cycles',
#             NumberValue(ndecimals=0, scale=1, step=1, default=1, type='int', min=1))

#     def prepare(self, **kwargs):
#         sequences_with_devices = (self.repumpD, self.doppler_cooling, self.optical_pumping, self.sideband_cooling)
#         for sequence in sequences_with_devices:
#             if kwargs.get('test') is True:
#                 sequence.prepare(test=True)
#             else:
#                 sequence.prepare()
#             sequence_ref = RTCUtils.convert_class_name_to_ref_name(
#                 self, sequence)
#             for e in ('durations', 'active_devices', 'attrs'):
#                 assign_stmt = f'self.{sequence_ref}_{e} = sequence.{e}'
#                 exec(assign_stmt)

#         # Additional sequence parameters
#         self.sideband_cooling_stark_shift = self.sideband_cooling.stark_shift
#         self.sideband_cooling_stark_shift = 2
#         self.idle_time = self.empty_sequence.idle_time

#         self.has_precooling_optical_pumping = self.enable_precooling_optical_pumping
#         self.has_precooling_sideband = self.enable_precooling_sideband
#         self.has_cooling_sideband = self.enable_cooling_sideband
#         self.has_precooling_sideband_option_0 = self.enable_precooling_sideband_option_0
#         self.has_precooling_sideband_option_1 = self.enable_precooling_sideband_option_1
#         self.has_precooling_sideband_option_2 = self.enable_precooling_sideband_option_2

#     @kernel
#     def run(self):
#         self.core.reset()
#         Reset.reset_all(self)
#         RepumpD.run(self)
#         DopplerCooling.run(self)

#         if self.has_precooling_optical_pumping:
#             OpticalPumping.run(self)

#         if self.has_precooling_sideband:
#             if self.has_precooling_sideband_option_1:
#                 # TODO set parameters here for option
#                 for i in range(self.precooling_sideband_cycles):
#                     print('Sequential side band cooling mode 1')
#                     print('Cycle number', i)
#                     SidebandCooling.run(self)
#                     OpticalPumping.run(self)

#             if self.has_precooling_sideband_option_2:
#                 # TODO set parameters here for option
#                 for i in range(self.precooling_sideband_cycles):
#                     print('Sequential side band cooling mode 2')
#                     print('Cycle number', i)

#                     SidebandCooling.run(self)
#                     OpticalPumping.run(self)

#         if self.has_cooling_sideband:
#             for i in range(self.sideband_cooling_cycles):
#                 print('Sequential side band cooling')
#                 if self.has_precooling_sideband_option_0:
#                     # TODO set parameters here for option
#                     SidebandCooling.run(self)
#                     OpticalPumping.run(self)

#                 if self.has_precooling_sideband_option_2:
#                     # TODO set parameters here for option
#                     SidebandCooling.run(self)
#                     OpticalPumping.run(self)

#                 SidebandCooling.run(self)
#                 OpticalPumping.run(self)

#         # Add empty sequence
#         EmptySequence.run(self)
