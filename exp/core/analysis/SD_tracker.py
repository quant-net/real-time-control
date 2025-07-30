# from core.analysis.SD_transitions import sdTransitions, fitter
# from core.experiment_interface import ExperimentInterface

# from datasets.model import Model

# from experiments.carrier_config import Carrier
# from datasets.sd_tracker_model import SDTrackerModel
# from datetime import datetime as dt
# from pathlib import Path

# import csv
# import numpy as np
# import time



# # global sdTracker

# class SDTracker(Model): 
#     def __init__(self): 
#         # self.start_time = time.time()
#         self.track_file_path = Path(Path(__file__).parent.parent.parent, 'control', 'sd_tracker.csv')
#         self.sd_transitions = sdTransitions()
#         self.fitter = fitter()
#         self.t_measure_line_center = np.array([])
#         self.line_center = np.array([])
#         self.t_measure_B = np.array([])
#         self.B_field = np.array([])
#         self.carriers = Carrier.carrier_cache
#         self.model = SDTrackerModel(self, 
#                                namespace='drift_tracker', 
#                                mirror=False, 
#                                broadcast=True, 
#                                save=True, 
#                                enable_fit=False,
#                                enable_statistics = False, 
#                                enable_histograms = False)
#         print('Initialize SDTracker')
#         self.model.init_datasets(np.int32(1e6))
#         # if Path.exists(self.track_file_path):
#         #     with open(self.track_file_path, 'r') as f:
#         #         reader = csv.reader(f)
#         #         for row in reader:
#         #             t_measure, freq, B = row  
#         #             t_measure = int(t_measure)
#         #             freq = float(freq)
#         #             self.t_measure_B = np.append(self.t_measure_B , t_measure)
#         #             self.B_field = np.append(self.B_field, B)
#         #             self.t_measure_line_center = np.append(self.t_measure_line_center, t_measure)
#         #             self.line_center = np.append(self.line_center , freq)     
       


#     def set_lines(self, lines):
#         '''takes the names and frequencies of two lines and performs tracking'''
#         if not len(lines) == 2: 
#             raise Exception("Please provide measurement for two lines")
        
#         name1, freq1 = lines[0]
#         name2, freq2 = lines[1]
#         if any(n not in self.sd_transitions.transitions() for n in (name1, name2)):
#             raise Exception("Lines do not match known transitions")
#         if name1 == name2: 
#             raise Exception("Provided mealines = sdTracker.get_current_lines(extrapolated_center_frequency)surements must be of different lines")
#         B, freq = self.sd_transitions.energies_to_magnetic_field( ( (name1,freq1),(name2,freq2) ))
#         self.set_measurements_with_bfield_and_line_center(B, freq)

#     def set_measurements_with_bfield_and_line_center(self, B, freq):
#         '''takes the Bfield and the line center and sets up tracking'''

#         t_measure = time.mktime(time.gmtime())

#         # arrays which contain the time when the measurement was taken
#         self.t_measure_B = np.append(self.t_measure_B , t_measure)
#         self.t_measure_line_center = np.append(self.t_measure_line_center, t_measure)

#         # arrays of B_field and line center
#         self.B_field = np.append(self.B_field , B)
#         self.line_center = np.append(self.line_center , freq)
#         # YWC: Modification (may not be ideal)            
#         # Update sd tracker model 
#         # self.model.mutate_plot(len(self.t_measure_line_center)-1, self.t_measure_line_center[-1], self.line_center[-1])

#     def update_storage(self, remove_idx=None):     
#         if remove_idx is not None:
#             with open(self.track_file_path, 'r') as f:
#                 lines = f.readlines()
#             total_lines = len(lines)
#             with open(self.track_file_path, 'w') as f:
#                 for i, line in enumerate(lines):
#                     if ((remove_idx < 0 and total_lines + remove_idx == i) or
#                         (remove_idx >= 0 and i == remove_idx)):
#                         continue
#                     f.write(line)
#             return

#         t_measure = int(self.t_measure_line_center[-1])
#         freq = self.line_center[-1]
#         B = self.B_field[-1]

#         with open(self.track_file_path, 'a+') as f:
#             f.write(f'{t_measure}, {freq}, {B}\n')

#     def get_current_lines(self, center_frequency):
#         lines = {}
        
#         result = self.sd_transitions.get_transition_energies(float(self.B_field[-1]), center_frequency)
#         print('!!!', result)

#         for name, freq in result:
#             lines[name] = freq
#         print(lines)
#         return lines
    
