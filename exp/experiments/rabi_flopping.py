# from artiq.experiment import *
# from state_preparation_clone import StatePreparationEnv
# from exp.control.device_controller import DeviceController
# from subsequences.rabi_excitation import RabiExcitation
# from exp.control.state_readout import StateReadout
# from utils.rtc_utils import RTCUtils


# class RabiFlopping(EnvExperiment):
#     def build(self):
#         self.setattr_device('core')
#         self.dc = DeviceController(self)
#         self.dc.setup_devices()
#         self.state_preparation_env = StatePreparationEnv(self)
#         self.rabi_excitation = RabiExcitation(self)
#         self.state_readout = StateReadout(self)

#     def prepare(self):
#         self.state_preparation_env.dc = self.dc
#         self.state_preparation_env.prepare(test=True)

#         dds_and_ttl_modules = (self.state_readout,)
#         dds_only_modules = (self.rabi_excitation,)
#         dds_and_ttl_related_vars = (
#             'dds_durations', 'active_dds', 'dds_attrs',
#             'ttl_durations', 'active_ttl')
#         dds_only_related_vars = ('durations', 'active_devices', 'attrs')

#         for sequences, sequence_vars in zip(
#                 (dds_and_ttl_modules, dds_only_modules),
#                 (dds_and_ttl_related_vars, dds_only_related_vars)):
#             for sequence in sequences:
#                 sequence.prepare(test=True)
#                 sequence_ref = RTCUtils.convert_class_name_to_ref_name(
#                     self, sequence)
#                 for e in sequence_vars:
#                     assign_stmt = f'self.{sequence_ref}_{e} = sequence.{e}'
#                     exec(assign_stmt)
#         RTCUtils.merge_params_to_parent(self, [self.state_preparation_env])

#     @kernel
#     def run(self):
#         StatePreparationEnv.run(self)
#         RabiExcitation.run(self)
#         StateReadout.run(self)
