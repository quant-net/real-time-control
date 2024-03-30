# from control.exp_scaffold import ExpScaffold
# from artiq.experiment import NumberValue, parallel, kernel, delay
# from artiq.language.units import * 


# class DopplerCooling(ExpScaffold):
#     def exp_devices(self): 
#         self.dc.register_device('dds_866')
#         self.dc.register_device('dds_397')
        
#     def exp_parameters(self):
#         self.pdb.register_parameter('DopplerCooling_freq_866',
#                               NumberValue(default=80, unit='MHz'), 
#                               group=self._name)
#         self.pdb.register_parameter('DopplerCooling_att_866',
#                               NumberValue(default=0, unit='dB'),
#                               group=self._name)
#         self.pdb.register_parameter('DopplerCooling_freq_397', 
#                               NumberValue(default=80, unit='MHz'),
#                               group=self._name)
#         self.pdb.register_parameter('DopplerCooling_att_397', 
#                               NumberValue(default=0, unit='dB'),
#                               group=self._name)
#         self.pdb.register_parameter('DopplerCooling_duration', 
#                               NumberValue(default=0, unit='ms'),
#                               group=self._name)
#         self.pdb.register_parameter('DopplerCooling_repump_additional_duration', 
#                               NumberValue(default=0, unit='ms'),
#                               group=self._name)

#     @kernel
#     def sequence(self, idx_scan_value, scan_value, idx_shot):  
#         self.root.dds_866.set_att(self.root.DopplerCooling_att_866)
#         self.root.dds_866.set(self.root.DopplerCooling_freq_866)
#         # delay(10 * ms)
#         self.root.dds_394.set_att(self.root.DopplerCooling_att_394)
#         self.root.dds_394.set(self.root.DopplerCooling_freq_394)
#         # delay(10 * ms)

#         total_time = self.root.DopplerCooling_repump_additional_duration + self.root.DopplerCooling_duration

#         with parallel: 
#             self.root.dds_397.sw.pulse(self.root.DopplerCooling_duration)
#             self.root.dds_866.sw.pulse(total_time)