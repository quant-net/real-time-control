# from control.exp_scaffold import ExpScaffold
# from control.repump_D import RepumpD
# from control.pmt_counter import PmtCounter
# from artiq.experiment import EnvExperiment, NumberValue, parallel, kernel, delay
# from artiq.language.units import * 


# class StateReadout(ExpScaffold):
#     def exp_devices(self): 
#         self.dc.register_device('dds_397')
#         self.dc.register_device('dds_866')
             
#     def exp_parameters(self):
#         self.pdb.register_parameter('StateReadout_freq_397',
#                               NumberValue(default=80, unit='MHz'), 
#                               group=self._name)
#         self.pdb.register_parameter('StateReadout_att_397',
#                               NumberValue(default=0, unit='dB'),
#                               group=self._name)
#         self.pdb.register_parameter('StateReadout_freq_866',
#                               NumberValue(default=80, unit='MHz'), 
#                               group=self._name)
#         self.pdb.register_parameter('StateReadout_att_866',
#                               NumberValue(default=0, unit='dB'),
#                               group=self._name)
#         self.pdb.register_parameter('StateReadout_freq_854', 
#                               NumberValue(default=80, unit='MHz'),
#                               group=self._name)
#         self.pdb.register_parameter('StateReadout_att_854', 
#                               NumberValue(default=0, unit='dB'),
#                               group=self._name)
#         self.pdb.register_parameter('StateReadout_duration', 
#                               NumberValue(default=0, unit='ms'),
#                               group=self._name)

#     def exp_sequences(self):
#         self.register_sequence(PmtCounter(self.root))
#         self.register_sequence(RepumpD(self.root))

#         print(dir(self))
#         print(dir(self.RepumpD))

#     @kernel
#     def sequence(self, idx_scan_value, scan_value, idx_shot):

#         self.core.break_realtime()
#         self.root.dds_866.set_att(self.root.StateReadout_att_866)
#         self.root.dds_866.set(self.root.StateReadout_freq_866)
        
#         # TODO 
#         # I have to put here some dalay otherwise I get RTIO underflow error
#         delay(10 * ms)
#         # self.dev.dds_397.set_att(self.dev.StateReadout_att_397)
#         # self.dev.dds_397.set(self.dev.StateReadout_freq_397)    
#         # delay(10 * ms)
        
#         # with parallel:
#         #     self.dev.dds_866.sw.pulse(self.dev.StateReadout_duration)
#         #     self.dev.dds_397.sw.pulse(self.dev.StateReadout_duration)

#         counts = self.root.PmtCounter.sequence(idx_scan_value, scan_value, idx_shot)
        
#         #delay(10 * ms)
#         #self.dev.RepumpD.sequence(idx_scan_value, scan_value, idx_shot)
#         return counts