# from datasets.model import Model
# from datasets.fit_model import FitModel
# from core.analysis.SD_transitions import sdTransitions, fitter
# import logging
# import numpy as np

# class SDTrackerModel(Model): 
#     # datasets
#     namespace = 'SD_Tracker'           #: Dataset key under which all datasets are created
#     broadcast = True                   #: If True all datasets are broadcast when created
#     persist = True                     #: If True all datasets are persisted
#     save = True                        #: If True all datasets are save to the hdf5 file

#     # settings
#     mirror = False                #: If False datasets will not be mirrored to the mirror_namespace
#     enable_histograms = False     #: If True, histogram data is generated for plotting by the current scan histogram applet -- this applet displays a histogram of the data collected at each scan point
#     enable_fit = True

#     # plot format configuration
#     x_label = 'time'
#     y_label = 'y_label'
#     x_scale = 1
#     y_scale = 1
#     x_units = 'x_units'
#     y_units = 'y_units'
#     plot_title = 'Drift tracker plot'

#     def build(self, bind=True, **kwargs):

#         self.sd_transitions = sdTransitions()
#         # self.fitter = fitter()
#         self.t_measure_line_center = np.array([])
#         self.line_center = np.array([])
#         self.t_measure_B = np.array([])
#         self.B_field = np.array([])
#         # self.carriers = Carrier.carrier_cache       
#         print('Initialize SDTracker')
#         # self.model.init_datasets(np.int32(1e6))

#         # create child datasets
      
            
#         if self.enable_fit:            
#             self.fit_model = Model(self,
#                     bind=False,
#                     mirror=self.mirror,
#                     mirror_namespace=self.mirror_namespace,
#                     broadcast=self.broadcast,
#                     persist=self.persist,
#                     save=self.save)    

#         # create a logger
#         if self.namespace == '':
#             self._logger = logging.getLogger('SD_Tracker')
#         else: 
#             self._logger = logging.getLogger(self.namespace)

#         # bind the scan model and its child models to their namespaces
#         super().build(bind, **kwargs)

#     def bind(self):
#         """
#         Bind the scan model to its namespace and additional sub-spaces for stats, hists.
#         """
#         # map and bind the scan model namespace first because child models extend off of namespace
#         super().bind()

#         self.sd_tracker.namespace = self.namespace + '.sd_tracker'
#         self.sd_tracker.mirror_namespace = self.mirror_namespace + '.sd_tracker'
#         self.sd_tracker.bind()

#         if self.enable_fit:
#             self.fit_model.namespace = f'{self.namespace}.fits'
#             self.fit_model.mirror_namespace = f'{self.mirror_namespace}.fits'
#             self.fit_model.bind()

#     def init_datasets(self, x_values):
#         """Initializes all datasets.  
#         This method is called during exp_prepare.
        
#         x_list: 1D list of values. In a scan, it's the list of scan values 
#         n_y: integer corresponding to the the number of y lists.   
#         """
#         if isinstance(x_values, np.int32) or isinstance(x_values, int): 
#             # self.x_values = x_values
#             self.x_values = np.arange(0, x_values, 1, dtype=np.int32)

#         # print(self.x_values, x_values)
#         self.x_shape = np.array([x_values])
#         self.plot_shape = list(self.x_shape) + [1]
#         if self.enable_fit:
#             self.fit_shape = list(self.x_shape) + [1]

#         # # initialize sd_tracker
#         # self.sd_tracker.set('t_line_center', SDTracker.t_measure_line_center)
#         # self.sd_tracker.set('t_magnetic_field', SDTracker.t_measure_B)
#         # self.sd_tracker.set('line_center', SDTracker.line_center)
#         # self.sd_tracker.set('b_field', SDTracker.B_field)

#         if self.enable_fit:
#             self.fit_model.init('fitline', self.plot_shape)
        

#         # initialize plots
#         self.init_plots()

#     def init_plots(self):
#         """
#         Initialize the plot datasets.
#         This parameters are not saved! 
#         """

#         # don't draw plots while initializing
#         self.set('plots.trigger', 0)

#         # data        
#         self.init('plots.x', self.x_shape, init_local=False, fill_value=0)
#         self.init('plots.y', self.plot_shape, init_local=False)
#         if self.enable_fit:
#             self.init('plots.fitline', self.x_shape, varname='fitline', init_local=False)

#         # labels, etc.
#         self.set('plots.plot_title', self.plot_title)
#         self.set('plots.y_label', self.y_label)
#         self.set('plots.x_label', self.x_label)
#         self.set('plots.x_scale', self.x_scale)
#         self.set('plots.y_scale', self.y_scale)
#         self.set('plots.x_units', self.x_units)
#         self.set('plots.y_units', self.y_units)

#         # draw plots now
#         self.set('plots.trigger', 1)

#     def mutate_plot(self, idx_scan_value, x, y):
#         # print('mutate_plot values', idx_scan_value, x, y)
#         which = 'both'
#         if self.broadcast is False:
#             which = 'mirror'

#         self.mutate('plots.x', idx_scan_value, x, which=which, update_local=False)
#         self.mutate('plots.y', idx_scan_value, y, which=which, update_local=False)


#     def fit_data(self, fit_function, kwargs, use_validation=False):
#         is_data_fitted = False
#         # Main logic to fit data
#         fit_model = FitModel(self)

#         if use_validation:
#             fit_model.validate()

#         try:
#             fit_model.fit_data(self._logger, fit_function, kwargs)
#             is_data_fitted = True
#         except Exception as e:
#             self._logger.error(f'Data fitting attempt failed with error: {e}')
#             raise e
