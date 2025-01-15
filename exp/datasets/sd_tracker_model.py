from core.analysis.SD_transitions import sdTransitions
from datasets.model import Model
from math import *

import numpy as np


class SDTrackerModel(Model):
    # datasets
    #: Dataset key under which all datasets are created
    namespace = 'SD_Tracker'
    broadcast = True   #: If True all datasets are broadcast when created
    persist = True     #: If True all datasets are persisted
    save = True        #: If True all datasets are save to the hdf5 file

    # settings
    #: If False datasets will not be mirrored to the mirror_namespace
    mirror = False
    #: If True, histogram data is generated for plotting by the current scan
    # histogram applet -- this applet displays a histogram of the data
    # collected at each scan point
    enable_histograms = False
    enable_fit = False

    # plot format configuration
    x_label = 'time'
    y_label = 'y_label'
    x_scale = 1
    y_scale = 1
    x_units = 'x_units'
    y_units = 'y_units'
    plot_title = 'Drift tracker plot'

    def build(self, bind=True, **kwargs):

        self.sd_transitions = sdTransitions()
        # self.fitter = fitter()
        self.t_measure_line_center = np.array([])
        self.line_center = np.array([])
        self.t_measure_B = np.array([])
        self.B_field = np.array([])
        print('initialize SD tracking model')

    def bind(self):
        '''Bind the scan model to it's namespace and additional
        sub-spaces for fits, stats, hists, and defaults.
        '''
        # map and bind the scan model namespace first because
        # child models extend off of our namespace
        super().bind()

        self.stat_model.namespace = self.namespace + '.stats'
        self.stat_model.mirror_namespace = self.mirror_namespace + '.stats'
        self.stat_model.bind()
        if self.enable_histograms:
            self.hist_model.namespace = self.namespace + '.hist'
            self.hist_model.mirror_namespace = 'current_hist'
            self.hist_model.plot_title = 'Histogram of PMT counts'
            self.hist_model.x_label = f"Bins (size: {self.n_bins})"
            self.hist_model.bind()
        # self.defaults_model.namespace = self.namespace + '.defaults'
        # self.defaults_model.bind()

    def attach(self, scan):
        print('attached')

    def store(self, fit):
        ...

    # YWC: Revise after plot is fixed
    def init_datasets(self, n_results):
        """Initializes all datasets pertaining to scans.
        This method is called by the scan during the initialization stage.
        shape and plot_shape are np.int32 values.
        """

        print('initialize SD datasets')
        shape = np.array([n_results])

        self.x_shape = np.array(list(
            range(0, len(self.t_measure_line_center))))
        self.plot_shape = list(self.x_shape)+[1]

        if not self.exists('center_frequencies'):
            try:
                for name in ('center_frequencies', 'B_field', 'T_measure'):
                    self.init(name, shape=shape, varname=name,
                              fill_value=0, dtype=np.float32, broadcast=True)

                self.init_plots()
            except Exception:
                pass

        if not self.exists('fit'):
            try:
                self.init('fit', np.array([0, 0]), broadcast=True)
            except Exception:
                pass

    def init_plots(self):
        # Temporary, capped at 100 for now (need revision)
        _a = np.array(list(range(100)))
        self.set('plots.trigger', 0)

        '''Initialize the plot datasets.
        :param dimension: 0 for initializing dimension 0 plots, 1 for
                          initializing dimension 1 plots
        '''

        # self.init('plots.x', self.x_shape, init_local=False, fill_value=0)
        # self.init('plots.y', self.plot_shape, init_local=False)
        self.init('plots.x',
                  list(_a.shape), varname='x', init_local=True, fill_value=0)
        self.init('plots.y', list(_a.shape)+[1], varname='y', init_local=True)
        self.init('plots.fit',
                  list(np.array([0, 0]))+[1], varname='y', init_local=True)
        self.init('plots.error', self.plot_shape, init_local=False)

        # labels, etc.
        self.set('plots.plot_title', self.plot_title)
        self.set('plots.y_label', self.y_label)
        self.set('plots.x_label', self.x_label)
        self.set('plots.x_scale', self.x_scale)
        self.set('plots.y_scale', self.y_scale)
        self.set('plots.x_units', self.x_units)
        self.set('plots.y_units', self.y_units)

        # draw plots when done writting
        self.set('plots.trigger', 1)

    def mutate_counts(self, idx_scan_value, counts):
        i = ((idx_scan_value, idx_scan_value + 1), (0, len(counts)))
        self.stat_model.mutate('counts', i, counts, update_local=False)

        # mutate the local counts array
        # (so it can be written when a scan resumes)
        self.stat_model.counts[idx_scan_value, 0:len(counts)] = counts

        # histograms
        if self.enable_histograms:
            # bin counts and mutate the histogram at the current scan point
            self.hist_model.reset_bins()
            self.hist_model.mutate(counts)

            # mutate the time series histograms
            # if dim == 1:

            # mutate the hist dataset
            self.stat_model.mutate('hist', idx_scan_value,
                                   self.hist_model.bins, update_local=False)
            # mutate the local hist array
            self.stat_model.hist[idx_scan_value] = self.hist_model.bins

    def mutate_plot(self, idx_scan_value, x, y, is_remove=False):
        """ Mutate the plots.x and plots.y datasets.
        """
        which = 'both'
        if self.broadcast is False:
            which = 'mirror'

        i = idx_scan_value

        if is_remove:
            remove_index = idx_scan_value
            x_dataset = self.get_dataset(f'{self.namespace}.plots.x')
            y_dataset = self.get_dataset(f'{self.namespace}.plots.y')

            x_dataset[remove_index:-1] = x_dataset[remove_index+1:]
            x_dataset[-1] = np.nan

            y_dataset[remove_index:-1] = y_dataset[remove_index+1:]
            y_dataset[-1] = np.nan

            self.set('plots.x', x_dataset)
            self.set('plots.y', y_dataset)
            return

        try:
            self.mutate('plots.x', i, x, varname='x',
                        which=which, update_local=False)
            self.mutate('plots.y', i, y, varname='y',
                        which=which, update_local=False)
        except Exception:

            # This stuff is necessary. If a dataset is not owned by the current
            # experiment, the mutate dataset will fail. We need to get the
            # dataset, modify and reset.
            for plot_value, plot_param in zip((x, y), ('x', 'y')):
                _dataset = self.get_dataset(
                    f'{self.namespace}.plots.{plot_param}')
                _dataset[i] = plot_value
                self.set(f'plots.{plot_param}', _dataset)

        self.set('plots.fit', self.get_dataset(f'{self.namespace}.fit'))

    def get_plot_data(self, mirror):
        """Returns the plots.x and plots.y datasets (always dimension 0)

        :param mirror: True to pull from the current_scan namespace,
                       False to pull from the actual namespace."""
        x_data = self.get('plots.x', mirror=mirror)
        y_data = self.get('plots.y', mirror=mirror)
        errors = self.get('plots.error', mirror=mirror)
        return x_data, y_data, errors

    def mutate_scan_values(self, idx_scan_value, scan_value):
        """Mutate the 'scan_values' dataset with the value of a scan_value
        """
        self.stat_model.mutate('scan_values', idx_scan_value,
                               scan_value, update_local=False)
        self.stat_model.scan_values[idx_scan_value] = scan_value

    def mutate_results(self, idx_scan_value, results):
        self.stat_model.mutate('results', idx_scan_value,
                               results, update_local=False)
        self.stat_model.results[idx_scan_value] = results

    def mutate_errors(self, idx_scan_value, error):
        '''Mutate the 'error' dataset with the error in the mean value
           calculated at the specified scan point

        :param i_point: index of the scan point
        :param error: error in the mean measured value at the given scan point
        '''
        # dim = self._scan._dim
        # if dim == 1:
        # mutate the error dataset

        i = idx_scan_value
        self.stat_model.mutate('error', i, error, update_local=False)

        # mutate the local errors array
        self.stat_model.errors[idx_scan_value] = error

        # else:
        #     # mutate the error dataset
        #     i = ((i_point[0], i_point[0] + 1), (i_point[1], i_point[1] + 1))
        #     self.stat_model.mutate('error', i, error, update_local=False)

        #     # mutate the local errors array
        #     self.stat_model.errors[i_point[0], i_point[1]] = error
