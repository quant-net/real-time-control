from datasets.model import Model
from datasets.hist_model import HistModel
from datasets.fit_model import FitModel
import logging
import numpy as np

class TestModel(Model): 
    # datasets
    namespace = ''                     #: Dataset key under which all datasets are created
    mirror_namespace = 'current_scan'  #: Dataset key under which all datasets are mirrored -- datasets under this key are plotted by the current scan applet
    broadcast = True                   #: If True all datasets are broadcast when created
    persist = True                     #: If True all datasets are persisted
    save = True                        #: If True all datasets are save to the hdf5 file

    # settings
    mirror = True                #: If False datasets will not be mirrored to the mirror_namespace
    enable_histograms = True     #: If True, histogram data is generated for plotting by the current scan histogram applet -- this applet displays a histogram of the data collected at each scan point
    enable_fit = True
    
    # aggregate_histogram = True   #: If True, histogram data is generated for plotting by the current scan aggregate histogram applet -- this applet displays a histogram of all data collected, aggregated over all scan points

    # histogram configuration
    bin_start = 0
    bin_end = 'auto'

    # plot format configuration
    x_label = 'x_label'
    y_label = 'y_label'
    x_scale = 1
    y_scale = 1
    x_units = 'x_units'
    y_units = 'y_units'
    plot_title = 'plot_title'
    n_bins = 4000

    def build(self, bind=True, **kwargs):
        # create child datasets
        self.stat_model = Model(self,
                                bind=False,
                                mirror=self.mirror,
                                mirror_namespace=self.mirror_namespace,
                                broadcast=self.broadcast,
                                persist=self.persist,
                                save=self.save)
        
            

        if self.enable_histograms:
            self.hist_model = HistModel(self,
                                        bind=False,
                                        discrete=True,
                                        aggregate=True,
                                        mirror=self.mirror,                                    
                                        broadcast=self.broadcast,
                                        persist=self.persist,
                                        save=self.save)
            
        if self.enable_fit:            
            self.fit_model = Model(self,
                    bind=False,
                    mirror=self.mirror,
                    mirror_namespace=self.mirror_namespace,
                    broadcast=self.broadcast,
                    persist=self.persist,
                    save=self.save)    

        # create a logger
        if self.namespace == '':
            self._logger = logging.getLogger('scan')
        else: 
            self._logger = logging.getLogger(self.namespace)

        # bind the scan model and its child models to their namespaces
        super().build(bind, **kwargs)

    def bind(self):
        """
        Bind the scan model to its namespace and additional sub-spaces for stats, hists.
        """
        # map and bind the scan model namespace first because child models extend off of namespace
        super().bind()

        self.stat_model.namespace = self.namespace + '.stats'
        self.stat_model.mirror_namespace = self.mirror_namespace + '.stats'
        self.stat_model.bind()
    
        if self.enable_histograms:
            self.hist_model.namespace = self.namespace + '.hist'
            self.hist_model.mirror_namespace = 'current_hist'
            self.hist_model.plot_title = 'Histogram of PMT counts'
            self.hist_model.x_label = 'Bins'
            self.hist_model.y_label = 'Counts'
            self.hist_model.bind()

        if self.enable_fit:
            self.fit_model.namespace = f'{self.namespace}.fits'
            self.fit_model.mirror_namespace = f'{self.mirror_namespace}.fits'
            self.fit_model.bind()

    def attach(self, experiment):     
        """
        Connect the model to the ExperimentInterface or Scan instance.
        """   
        self._experiment = experiment

        if not(hasattr(self._experiment, 'n_x_values')):
            raise NotImplementedError(f'n_x_values is undefined! {self._experiment}')
        
        self.n_x_values = self._experiment.n_x_values
        self.n_bins = getattr(self._experiment, 'n_bins', self.n_bins)
        self.n_shots = getattr(self._experiment, 'n_shots', 0)
        self.x_values = getattr(self._experiment, 'scan_values', self.n_x_values)  
        self.n_dataseries = getattr(self._experiment, 'n_dataseries', 1)

        if self.enable_histograms:
            if self.bin_end == 'auto' or self.bin_end is None:
                bin_end = self.n_bins - 1
            else:
                bin_end = self.bin_end
            
            self.hist_model.init_bins(bin_start=self.bin_start, bin_end=bin_end, nbins=self.n_bins)
            self.stat_model.n_bins = self.n_bins
            self.stat_model.n_shots = self.n_shots
            self.stat_model.bins = np.linspace(-0.5, self.n_bins - 0.5, self.n_bins + 1)

        # initialize datasets 
        self.init_datasets()

    def init_datasets(self):
        """Initializes all datasets.  
        This method is called during exp_prepare.
        
        x_list: 1D list of values. In a scan, it's the list of scan values 
        n_y: integer corresponding to the the number of y lists.   
        """
        if isinstance(self.x_values, np.int32): 
            self.x_values = np.arange(0, self.x_values, 1, dtype=np.int32)

        self.x_shape = np.array([len(self.x_values)])
        self.plot_shape = list(self.x_shape)+[self.n_dataseries]
        self.hist_shape = list(self.x_shape)+[self.n_bins]
        self.counts_shape = list(self.x_shape)+[self.n_shots]
        if self.enable_fit:
            self.fit_shape = list(self.x_shape) + [self.n_bins]
        # print('plot_shape', self.plot_shape)
        # print('hists_shape', self.hist_shape)
        # print('counts_shape', self.counts_shape)

        # set experiment rid
        if not(hasattr(self._experiment, 'scheduler')):
            raise NotImplementedError('The scan has no scheduler attribute.'
                                      'Did you forget to call super().build()?')
        self.set('rid', self._experiment.scheduler.rid)
        self.set('run_status', "False!")

        # initialize stats
        self.stat_model.set('scan_values', self.x_values)
        self.stat_model.scan_values = self.x_values
        self.stat_model.init('counts', shape=self.counts_shape, fill_value=0, dtype=np.int32)
        self.stat_model.init('results', shape=self.plot_shape)
                
        if self.enable_histograms:
            self.stat_model.write('n_bins')
            self.stat_model.write('bins')
            self.stat_model.init('hist', shape=self.hist_shape, varname='hist', fill_value=0, dtype=np.int32)
            self.hist_model.init_datasets(broadcast=self.broadcast, persist=self.persist, save=self.save)

        if self.enable_fit:
            self.fit_model.init('fitline', self.plot_shape)

        # initialize plots
        self.init_plots()

    def init_plots(self):
        """
        Initialize the plot datasets.
        This parameters are not saved! 
        """

        # don't draw plots while initializing
        self.set('plots.trigger', 0)

        # data        
        self.init('plots.x', self.x_shape, init_local=False, fill_value=0)
        self.init('plots.y', self.plot_shape, init_local=False)
        if self.enable_fit:
            self.init('plots.fitline', self.x_shape, varname='fitline', init_local=False)

        # labels, etc.
        self.set('plots.plot_title', self.plot_title)
        self.set('plots.y_label', self.y_label)
        self.set('plots.x_label', self.x_label)
        self.set('plots.x_scale', self.x_scale)
        self.set('plots.y_scale', self.y_scale)
        self.set('plots.x_units', self.x_units)
        self.set('plots.y_units', self.y_units)

        # draw plots now
        self.set('plots.trigger', 1)

    def mutate_results(self, idx_scan_value, results):
        self.stat_model.mutate('results', idx_scan_value, results, update_local=False)
        # self.stat_model.mutate('timestamps', idx_scan_value, results, update_local=False)
        self.stat_model.results[idx_scan_value] = results
    
    def mutate_counts(self, idx_scan_value, counts):
        i = ((idx_scan_value, idx_scan_value + 1), (0, len(counts)))     

        # print(i)
        # print(counts)
        # print(self.stat_model.counts)

        self.stat_model.mutate('counts', i, counts, update_local=False)
        self.stat_model.counts[idx_scan_value, 0:len(counts)] = counts

        # histograms
        if self.enable_histograms:
            # bin counts and mutate the histogram at the current scan point
            self.hist_model.reset_bins()
            self.hist_model.mutate(counts)

            # mutate the hist dataset
            self.stat_model.mutate('hist', idx_scan_value, self.hist_model.bins, update_local=False)
            # mutate the local hist array
            self.stat_model.hist[idx_scan_value] = self.hist_model.bins

    def mutate_plot(self, idx_scan_value, x, y):
        which = 'both'
        if self.broadcast is False:
            which = 'mirror'

        self.mutate('plots.x', idx_scan_value, x, which=which, update_local=False)
        self.mutate('plots.y', idx_scan_value, y, which=which, update_local=False)


    def fit_data(self, fit_function, kwargs, use_validation=False):
        
        is_data_fitted = False
        # Main logic to fit data
        fit_model = FitModel(self)

        if use_validation:
            fit_model.validate()

        try:
            fit_model.fit_data(self._logger, fit_function, kwargs)
            is_data_fitted = True
        except Exception as e:
            self._logger.error(f'Data fitting attempt failed with error: {e}')
            raise e
