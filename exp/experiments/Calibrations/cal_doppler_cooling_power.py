# from core.experiment_interface import ExperimentInterface, reimplement
# from core.scan import Scan
# from artiq.experiment import Experiment, kernel, delay
# from subsequences.state_readout import StateReadout
# from artiq.language.units import * 

# class CalDopplerCoolingPowerSinglePoint(ExperimentInterface, Experiment):
    
#     enable_mutating = False

#     @reimplement
#     def exp_sequences(self):
#         self.register_sequence(StateReadout(self))

#     @reimplement
#     def exp_prepare(self):
#         self.StateReadout.readout_mode = 'pmt_total_counts'
#         self.StateReadout.exp_per_point = 1
#         self.photon_counts = 0

#     @kernel 
#     def sequence(self): 
#         self.photon_counts = self.StateReadout.sequence(0, 0, 0)

# class CalDopplerCoolingPowerSinglePointNoRepumpers(ExperimentInterface, Experiment):
    
#     enable_mutating = False

#     @reimplement
#     def exp_sequences(self):
#         self.register_sequence(StateReadout(self))

#     @reimplement
#     def exp_prepare(self):
#         self.StateReadout.readout_mode = 'pmt_total_counts'
#         self.StateReadout.exp_per_point = 1
#         self.photon_counts = 0

#     @kernel 
#     def sequence(self):
#         duration = self.StateReadout.SPExcitation.RepumpD.duration
#         self.StateReadout.SPExcitation.RepumpD.duration = 0.
#         self.photon_counts = self.StateReadout.sequence(0, 0, 0)
#         self.StateReadout.SPExcitation.RepumpD.duration = duration

# class CalDopplerCoolingPower(Scan, Experiment):

#     @reimplement
#     def exp_sequences(self):
#         self.register_sequence(CalDopplerCoolingPowerSinglePoint(self))
#         self.register_sequence(CalDopplerCoolingPowerSinglePointNoRepumpers(self))

#     @reimplement
#     def exp_parameters(self):
#         self.register_scan_parameter('doppler_cooling_att', 0, 'dB',
#                                      30, 10, 20)
        
#     @reimplement
#     def exp_prepare(self):
#         self.x_label = 'Doppler Cooling Power' 
#         self.x_units = 'dB' 
#         self.x_scale = 1

#     @kernel 
#     def sequence(self, idx_scan_value, scan_value, idx_shot): 
#         self.CalDopplerCoolingPowerSinglePoint.StateReadout.SPExcitation.att_397 = scan_value
#         self.CalDopplerCoolingPowerSinglePointNoRepumpers.StateReadout.SPExcitation.att_397 = scan_value
        
#         self.CalDopplerCoolingPowerSinglePoint.sequence()
#         delay(100*us)
#         self.CalDopplerCoolingPowerSinglePointNoRepumpers.sequence()

#         print(self.CalDopplerCoolingPowerSinglePoint.photon_counts)
#         print(self.CalDopplerCoolingPowerSinglePointNoRepumpers.photon_counts)

#         result = self.CalDopplerCoolingPowerSinglePoint.photon_counts - self.CalDopplerCoolingPowerSinglePointNoRepumpers.photon_counts

#         return result 






# # class CalDopplerCoolingPower(Scan, Experiment):

# #     @reimplement
# #     def exp_sequences(self):
# #         self.register_sequence(StateReadout(self))

# #     @reimplement
# #     def exp_parameters(self):
# #         self.register_scan_parameter('doppler_cooling_att', 0, 'dB',
# #                                      30, 10, 20)
        
# #     @reimplement
# #     def exp_prepare(self):
# #         self.x_label = 'Doppler Cooling Power' 
# #         self.x_units = 'dB' 
# #         self.x_scale = 1

# #         self.StateReadout.readout_mode = 'pmt_total_counts'

# #     @kernel 
# #     def sequence(self, idx_scan_value, scan_value, idx_shot): 
# #         self.StateReadout.SPExcitation.att_397 = float(scan_value)
# #         counts = self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)
# #         return counts 