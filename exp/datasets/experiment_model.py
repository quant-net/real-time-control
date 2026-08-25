from datasets.scan_framework.model import Model
from datasets.hist_model import HistModel
from datasets.fit_model import FitModel
import logging
import numpy as np

__author__ = 'Elia Perego, You-Wei Cheah'


class ExperimentModel(Model):
    """
    Dataset model for managing, storing, and visualising data collected during
    an experiment or parameter scan.

    ExperimentModel extends Model to handle the full lifecycle of experiment data:
    initialisation of datasets before the experiment, per-point mutation of counts,
    results, and plot arrays during the experiment, optional histogram tracking, and
    optional curve fitting of results. It coordinates three child models:

        stat_model (Model):     Stores raw counts, processed results, and scan values
                                under '<namespace>.stats'.
        hist_model (HistModel): Stores per-point PMT count histograms under
                                '<namespace>.hist'. Only created if enable_histograms
                                is True.
        fit_model (Model):      Stores fitted curve data under '<namespace>.fits'.
                                Only created if enable_fit is True.

    All datasets are organised under two namespaces:
        namespace:        Persistent storage namespace (e.g. 'experiment_name').
        mirror_namespace: Live mirror namespace ('current_scan') read by the applet
                          layer for real-time plotting during the experiment.

    Class attributes (dataset settings):
        namespace (str):        Dataset key under which all datasets are created.
        mirror_namespace (str): Dataset key under which all datasets are mirrored.
                                Datasets under this key are plotted by the current
                                scan applet.
        broadcast (bool):       If True, all datasets are broadcast when created.
        persist (bool):         If True, all datasets are persisted.
        save (bool):            If True, all datasets are saved to the HDF5 file.

    Class attributes (feature flags):
        mirror (bool):            If False, datasets will not be mirrored to
                                  mirror_namespace.
        enable_histograms (bool): If True, histogram data is generated for plotting
                                  by the current scan histogram applet, which displays
                                  a histogram of the data collected at each scan point.
        enable_fit (bool):        If True, a fit_model is created and fitline datasets
                                  are initialised for curve fitting support.

    Class attributes (histogram configuration):
        bin_start (int):      First bin edge for PMT count histograms.
        bin_end (int|str):    Last bin edge. 'auto' sets it to n_bins - 1.
        n_bins (int):         Number of histogram bins, default 4000.

    Class attributes (plot format):
        x_label (str):    x-axis label.
        y_label (str):    y-axis label.
        x_scale (float):  x-axis scale factor.
        y_scale (float):  y-axis scale factor.
        x_units (str):    x-axis unit string.
        y_units (str):    y-axis unit string.
        plot_title (str): Title displayed on the plot applet.

    Inherits:
        Model: Base dataset model providing namespace binding, dataset initialisation,
               mutation, and retrieval primitives.
    """

    # datasets
    namespace = ''
    mirror_namespace = 'current_scan'
    broadcast = True
    persist = True
    save = True

    # settings
    mirror = True
    enable_histograms = True
    enable_fit = True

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
        """
        Construct child models and bind all models to their namespaces.

        Creates stat_model (always), hist_model (if enable_histograms is True),
        and fit_model (if enable_fit is True). Initialises a logger named after
        the namespace, or 'scan' if no namespace is set. Delegates to the parent
        build() to bind all models to their dataset namespaces.

        Args:
            bind (bool):    If True, immediately bind this model and its children
                            to their namespaces. Default True.
            **kwargs:       Additional keyword arguments forwarded to the parent build().
        """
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

        # Logger is named after the namespace, or 'scan' if no namespace is set
        if self.namespace == '':
            self._logger = logging.getLogger('scan')
        else:
            self._logger = logging.getLogger(self.namespace)

        # Bind the experiment model and its child models to their namespaces
        super().build(bind, **kwargs)

    def bind(self):
        """
        Bind the experiment model and all child models to their namespaces.

        The experiment model's own namespace is bound first via the parent bind(),
        since child model namespaces are constructed by extending it.
        Sub-namespaces are assigned as follows:

            stat_model:  '<namespace>.stats'   / '<mirror_namespace>.stats'
            hist_model:  '<namespace>.hist'    / 'current_hist'
            fit_model:   '<namespace>.fits'    / '<mirror_namespace>.fits'

        hist_model and fit_model are only bound if their respective feature flags
        are True. hist_model axis labels and plot title are also set here.
        """
        # Bind the experiment model namespace first; child namespaces extend from it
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
        Connect the model to an ExperimentInterface or Scan instance and
        initialise all datasets.

        Reads scan configuration from the experiment object (number of x values,
        bins, shots, scan values, and data series count), propagates them to child
        models, configures histogram bin edges if enabled, and calls init_datasets()
        to create all dataset arrays.

        Args:
            experiment: The experiment or scan object to attach. Must expose
                        n_x_values (int). Optionally exposes n_bins, n_shots,
                        scan_values, and n_dataseries.

        Raises:
            NotImplementedError: If the experiment object has no 'n_x_values'
                                 attribute.

        Side effects:
            Sets self.n_x_values, n_bins, n_shots, x_values, and n_dataseries.
            Propagates bin configuration to stat_model and hist_model if enabled.
            Calls init_datasets() to create all dataset arrays.
        """
        self._experiment = experiment

        if not hasattr(self._experiment, 'n_x_values'):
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

            self.hist_model.init_bins(bin_start=self.bin_start,
                                      bin_end=bin_end,
                                      nbins=self.n_bins)
            self.stat_model.n_bins = self.n_bins
            self.stat_model.n_shots = self.n_shots
            self.stat_model.bins = np.linspace(-0.5, self.n_bins - 0.5, self.n_bins + 1)

        self.init_datasets()

    def init_datasets(self):
        """
        Initialise all datasets required for an experiment run.

        Called automatically by attach() during experiment preparation. Derives
        array shapes from x_values, n_dataseries, n_bins, and n_shots, then
        creates and zeros all dataset arrays. Also stores the run ID and a
        run_success flag, and delegates plot initialisation to init_plots().

        If x_values is a scalar np.int32, it is converted to an integer range
        array [0, x_values) before any shapes are computed.

        Dataset shapes:
            x_shape:      [n_points]
            plot_shape:   [n_points, n_dataseries]
            hist_shape:   [n_points, n_bins]
            counts_shape: [n_points, n_shots]
            fit_shape:    [n_points, n_bins]  (only if enable_fit is True)

        Raises:
            NotImplementedError: If the attached experiment has no 'scheduler'
                                 attribute, indicating super().build() was not called.

        Datasets initialised:
            rid:                Run ID of the current experiment.
            run_success:        Boolean flag, initialised to False.
            stats.scan_values:  Array of x-axis scan values.
            stats.counts:       Raw PMT count array, shape counts_shape, int32.
            stats.results:      Processed result array, shape plot_shape.
            stats.n_bins:       Number of histogram bins (if histograms enabled).
            stats.bins:         Bin edge array (if histograms enabled).
            stats.hist:         Per-point histogram array, shape hist_shape (if enabled).
            fits.fitline:       Fitted curve array, shape plot_shape (if fit enabled).
            hist model datasets: Aggregate histogram datasets (if histograms enabled).
            plots.*:            Plot data and metadata arrays (via init_plots).
        """
        # Convert scalar x_values to an integer range array if necessary
        if isinstance(self.x_values, np.int32):
            self.x_values = np.arange(0, self.x_values, 1, dtype=np.int32)

        self.x_shape = np.array([len(self.x_values)])
        self.plot_shape = list(self.x_shape) + [self.n_dataseries]
        self.hist_shape = list(self.x_shape) + [self.n_bins]
        self.counts_shape = list(self.x_shape) + [self.n_shots]
        if self.enable_fit:
            self.fit_shape = list(self.x_shape) + [self.n_bins]

        if not hasattr(self._experiment, 'scheduler'):
            raise NotImplementedError('The scan has no scheduler attribute.'
                                      'Did you forget to call super().build()?')

        self.set('rid', self._experiment.scheduler.rid)
        self.set('run_success', False)

        # Initialise statistics datasets
        self.stat_model.set('scan_values', self.x_values)
        self.stat_model.scan_values = self.x_values
        self.stat_model.init('counts', shape=self.counts_shape, fill_value=0, dtype=np.int32)
        self.stat_model.init('results', shape=self.plot_shape)

        if self.enable_histograms:
            self.stat_model.write('n_bins')
            self.stat_model.write('bins')
            self.stat_model.init('hist', shape=self.hist_shape, varname='hist',
                                 fill_value=0, dtype=np.int32)
            self.hist_model.init_datasets(broadcast=self.broadcast,
                                          persist=self.persist,
                                          save=self.save)

        if self.enable_fit:
            self.fit_model.init('fitline', self.plot_shape)

        self.init_plots()

    def init_plots(self):
        """
        Initialise all plot data and metadata datasets.

        Suppresses plot redraws during initialisation by setting plots.trigger
        to 0, creates zero-filled arrays for x, y, and optionally fitline data,
        writes axis labels, scale factors, unit strings, and the plot title, then
        re-enables plot drawing by setting plots.trigger to 1.

        Note:
            Plot datasets are not saved to the HDF5 file (init_local=False).

        Datasets initialised:
            plots.trigger:    Redraw trigger; set to 0 during init, 1 on completion.
            plots.x:          x-axis data array, shape x_shape.
            plots.y:          y-axis data array, shape plot_shape.
            plots.fitline:    Fitted curve array, shape x_shape (if enable_fit is True).
            plots.plot_title: Plot title string.
            plots.y_label:    y-axis label string.
            plots.x_label:    x-axis label string.
            plots.x_scale:    x-axis scale factor.
            plots.y_scale:    y-axis scale factor.
            plots.x_units:    x-axis unit string.
            plots.y_units:    y-axis unit string.
        """
        # Suppress plot redraws during initialisation
        self.set('plots.trigger', 0)

        self.init('plots.x', self.x_shape, init_local=False, fill_value=0)
        self.init('plots.y', self.plot_shape, init_local=False)
        if self.enable_fit:
            self.init('plots.fitline', self.x_shape, varname='fitline', init_local=False)

        self.set('plots.plot_title', self.plot_title)
        self.set('plots.y_label', self.y_label)
        self.set('plots.x_label', self.x_label)
        self.set('plots.x_scale', self.x_scale)
        self.set('plots.y_scale', self.y_scale)
        self.set('plots.x_units', self.x_units)
        self.set('plots.y_units', self.y_units)

        # Re-enable plot drawing
        self.set('plots.trigger', 1)

    def mutate_results(self, idx_scan_value, results):
        """
        Update the results dataset at the given scan point index.

        Writes the processed results for the current scan point to the 'results'
        dataset in the stats namespace and updates the local results array to
        support scan resumption.

        Args:
            idx_scan_value (int):           Index of the current scan point.
            results (array-like[float]):    Processed results for this scan point,
                                            one value per data series.

        Side effects:
            Mutates stats.results at idx_scan_value.
            Updates stat_model.results local array.
        """
        self.stat_model.mutate('results', idx_scan_value, results, update_local=False)
        self.stat_model.results[idx_scan_value] = results

    def mutate_counts(self, idx_scan_value, counts):
        """
        Store raw PMT counts for a scan point and update the per-point histogram.

        Writes the count array to the 'counts' dataset at the given scan point
        index, updates the local counts array for resumption support, and (if
        histograms are enabled) bins the counts and writes the resulting histogram
        to both the per-point hist dataset and the hist_model for aggregate display.

        idx_scan_value is explicitly cast to int to avoid PYON serialisation errors
        that can occur when numpy integer types are passed directly.

        Args:
            idx_scan_value (int):       Index of the current scan point.
            counts (array-like[int]):   Raw PMT counts from all shots at this
                                        scan point.

        Side effects:
            Mutates stats.counts at idx_scan_value.
            Updates stat_model.counts local array.
            If enable_histograms:
                Resets and repopulates hist_model bins from counts.
                Mutates stats.hist at idx_scan_value.
                Updates stat_model.hist local array.
        """
        # Explicit cast to int to prevent PYON serialisation errors from numpy types
        idx_scan_value = int(idx_scan_value)
        i = ((idx_scan_value, idx_scan_value + 1), (0, len(counts)))

        self.stat_model.mutate('counts', i, counts, update_local=False)
        self.stat_model.counts[idx_scan_value, 0:len(counts)] = counts

        if self.enable_histograms:
            # Bin the counts and update the per-point histogram dataset
            self.hist_model.reset_bins()
            self.hist_model.mutate(counts)

            self.stat_model.mutate('hist', idx_scan_value, self.hist_model.bins, update_local=False)
            self.stat_model.hist[idx_scan_value] = self.hist_model.bins

    def mutate_plot(self, idx_scan_value, x, y):
        """
        Update the live plot datasets for a completed scan point.

        Writes x and y values to plots.x and plots.y at the given index.
        Mutations are applied to both the primary namespace and the mirror
        namespace ('current_scan') unless broadcast is False, in which case
        only the mirror namespace is updated.

        Args:
            idx_scan_value (int):           Index of the current scan point.
            x (float):                      x-axis value for this scan point
                                            (typically the scan parameter value).
            y (array-like[float]):          y-axis values for this scan point,
                                            one value per data series.

        Side effects:
            Mutates plots.x at idx_scan_value.
            Mutates plots.y at idx_scan_value.
        """
        which = 'both'
        if self.broadcast is False:
            which = 'mirror'

        self.mutate('plots.x', idx_scan_value, x, which=which, update_local=False)
        self.mutate('plots.y', idx_scan_value, y, which=which, update_local=False)

    def fit_data(self, fit_function, kwargs, use_validation=False):
        """
        Fit the collected scan data using the specified fit function.

        Instantiates a FitModel, optionally validates the data, and delegates
        to FitModel.fit_data() using the provided fit function name and arguments.
        Any exception raised during fitting is logged and re-raised.

        Args:
            fit_function (str):         Name of the fit function to use
                                        (case-insensitive, resolved via core.analysis.fit).
            kwargs (dict):              Keyword arguments forwarded to the fit class,
                                        filtered internally to those relevant to the
                                        chosen fit function.
            use_validation (bool):      If True, calls fit_model.validate() before
                                        attempting the fit. Default False.

        Returns:
            None: is_data_fitted is set to True on success but not returned.
                  This is reserved for future use.

        Raises:
            Exception: Re-raises any exception thrown by FitModel.fit_data(),
                       after logging the error.

        Side effects:
            Logs an error message if fitting fails.
        """
        is_data_fitted = False

        fit_model = FitModel(self)

        if use_validation:
            fit_model.validate()

        try:
            fit_model.fit_data(self._logger, fit_function, kwargs)
            is_data_fitted = True
            return is_data_fitted

        except Exception as e:
            self._logger.error(f'Data fitting attempt failed with error: {e}')
            raise e
