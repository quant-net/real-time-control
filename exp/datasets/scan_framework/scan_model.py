# SPDX-License-Identifier: LGPL-3.0-only

from .model import Model
from datasets.hist_model import HistModel
import numpy as np
import logging

__author__ = 'Elia Perego, You-Wei Cheah'


class ScanModel(Model):
    """
    Dataset model for managing, storing, and visualising data collected during a parameter scan.

    ScanModel extends Model to handle the full lifecycle of scan data: initialisation of
    datasets before the scan, per-point mutation of counts, results, errors, and plot arrays
    during the scan, and retrieval of data afterwards. It also manages an optional histogram
    sub-model (HistModel) for per-point and aggregate photon count distributions.

    All datasets are organised under two namespaces:
        namespace:        Persistent storage namespace (e.g. 'experiment_name').
        mirror_namespace: Live mirror namespace ('current_scan') read by the applet layer
                          for real-time plotting during the scan.

    Child models:
        stat_model (Model):     Stores scan statistics — scan values, raw counts, processed
                                results, and errors — under '<namespace>.stats'.
        hist_model (HistModel): Stores per-point and aggregate PMT count histograms under
                                '<namespace>.hist'. Only created if enable_histograms is True.

    Class attributes (dataset settings):
        namespace (str):        Dataset key under which all datasets are created.
        mirror_namespace (str): Dataset key under which all datasets are mirrored.
                                Datasets under this key are plotted by the current scan applet.
        broadcast (bool):       If True, all datasets besides the main fit dataset are
                                broadcast when created.
        persist (bool):         If True, all datasets besides the main fit dataset are persisted.
        save (bool):            If True, all datasets besides the main fit dataset are saved
                                to the HDF5 file.

    Class attributes (feature flags):
        mirror (bool):              If False, datasets will not be mirrored to mirror_namespace.
        enable_histograms (bool):   If True, histogram data is generated for plotting by the
                                    current scan histogram applet, which displays a histogram
                                    of the data collected at each scan point.
        aggregate_histogram (bool): If True, histogram data is generated for plotting by the
                                    current scan aggregate histogram applet, which displays a
                                    histogram of all data collected, aggregated over all scan points.

    Class attributes (histogram configuration):
        bin_start (int):  First bin edge for PMT count histograms.
        bin_end (int|str): Last bin edge. 'auto' sets it to n_bins - 1.

    Class attributes (plot format):
        x_label (str):    x-axis label.
        y_label (str):    y-axis label.
        x_scale (float):  x-axis scale factor.
        y_scale (float):  y-axis scale factor.
        x_units (str):    x-axis unit string.
        y_units (str):    y-axis unit string.
        plot_title (str): Title displayed on the plot applet.
        n_bins (int):     Number of histogram bins, default 50.

    Inherits:
        Model: Base dataset model providing namespace binding, dataset initialisation,
               mutation, and retrieval primitives.
    """

    # datasets
    namespace = ""
    mirror_namespace = 'current_scan'
    broadcast = True
    persist = True
    save = True

    # settings
    mirror = True
    enable_histograms = True
    aggregate_histogram = True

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
    n_bins = 50

    counts = None

    def build(self, bind=True, **kwargs):
        """
        Construct child models and bind all models to their namespaces.

        Creates the stat_model (always) and hist_model (if enable_histograms is True),
        initialises a logger under the 'scan' name, then delegates to the parent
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

        self._logger = logging.getLogger('scan')

        # Bind the scan model and its child models to their namespaces
        super().build(bind, **kwargs)

    def bind(self):
        """
        Bind the scan model and all child models to their namespaces.

        The scan model's own namespace is bound first via the parent bind(), since
        child model namespaces are constructed by extending it. Sub-namespaces are
        assigned as follows:

            stat_model:  '<namespace>.stats'        / '<mirror_namespace>.stats'
            hist_model:  '<namespace>.hist'          / 'current_hist'

        hist_model is only bound if enable_histograms is True. Its plot title and
        x-axis label are also set here to reflect the configured bin size.
        """
        # Bind the scan model namespace first; child namespaces extend from it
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

    def attach(self, scan):
        """
        Attach a scan object to this model and synchronise shot and bin configuration.

        Reads n_shots and n_bins from the scan object (falling back to model defaults
        if not present), propagates them to stat_model, and computes the bin edge array
        used for per-point histograms. If enable_histograms is True, initialises the
        hist_model bin configuration.

        Args:
            scan: The scan object to attach. Expected to optionally expose
                  n_bins (int) and n_shots (int) attributes.

        Side effects:
            Sets self.n_shots, self.n_bins, self.bins and their stat_model counterparts.
            Initialises hist_model bins if enable_histograms is True.
        """
        self._scan = scan
        n_bins = getattr(self._scan, 'n_bins', self.n_bins)
        n_shots = getattr(self._scan, 'n_shots', 0)
        print("Shots", n_shots)
        self.n_shots = self.stat_model.n_shots = n_shots
        print("Shots", self.stat_model.n_shots)

        self.n_bins = self.stat_model.n_bins = n_bins
        self.bins = self.stat_model.bins = np.linspace(-0.5, self.n_bins - 0.5, self.n_bins + 1)

        if self.enable_histograms:
            if self.bin_end == 'auto' or self.bin_end is None:
                bin_end = self.n_bins - 1
            else:
                bin_end = self.bin_end
            self.hist_model.init_bins(bin_start=self.bin_start, bin_end=bin_end, nbins=self.n_bins)

    def init_datasets(self, scan_values, n_results):
        """
        Initialise all datasets required for a scan run.

        Called by the scan framework during the initialisation stage, before any
        scan points are executed. Creates and zeros all dataset arrays sized to
        the number of scan points and result series. Also stores the run ID,
        suppresses plot drawing during initialisation, and initialises child model
        datasets.

        Args:
            scan_values (array-like): Ordered array of scan parameter values,
                                      one entry per scan point.
            n_results (int):          Number of result series stored per scan point
                                      (e.g. 3 for total, background, and difference).

        Raises:
            NotImplementedError: If the attached scan object has no 'scheduler' attribute,
                                 indicating that super().build() was not called.

        Datasets initialised:
            rid:                   Run ID of the current experiment.
            plots.trigger:         Plot redraw trigger, initialised to 0.
            stats.scan_values:     Array of scan parameter values.
            stats.counts:          Raw PMT count array, shape [n_points, n_results], int32.
            stats.results:         Processed result array, shape [n_points, n_results].
            stats.errors:          Error array, shape [n_points, n_results].
            stats.n_bins:          Number of histogram bins (if histograms enabled).
            stats.bins:            Bin edge array (if histograms enabled).
            stats.hist:            Per-point histogram array, shape [n_points, n_bins] (if enabled).
            hist model datasets:   Aggregate histogram datasets (if histograms enabled).
            plots.*:               Plot data and metadata arrays (via init_plots).
        """
        shape = np.array([len(scan_values)])
        shape = list(shape)
        self.plot_shape = shape + [n_results]
        print("N_results", n_results)

        if not hasattr(self._scan, 'scheduler'):
            raise NotImplementedError('The scan has no scheduler attribute.'
                                      'Did you forget to call super().build()?')

        self.set('rid', self._scan.scheduler.rid)

        # Suppress plot redraws during initialisation
        self.set('plots.trigger', 0)

        # Initialise scan point values
        self.stat_model.set('scan_values', scan_values)
        self.stat_model.scan_values = scan_values

        self.init_plots()

        print("Shots", self.n_shots)
        self.stat_model.init('counts', shape=shape + [n_results], fill_value=0, dtype=np.int32)
        self.stat_model.init('results', shape=shape + [n_results], varname='results')
        self.stat_model.init('errors', shape=shape + [n_results])

        if self.enable_histograms:
            self.stat_model.write('n_bins')
            self.stat_model.write('bins')
            self.stat_model.init('hist', shape=shape + [self.n_bins], varname='hist', fill_value=0, dtype=np.int32)
            self.hist_model.init_datasets(broadcast=self.broadcast, persist=self.persist, save=self.save)

    def init_plots(self):
        """
        Initialise all plot data and metadata datasets.

        Creates zero-filled arrays for x, y, y2, and error plot data, sized to
        plot_shape (n_points × n_results). Also writes axis labels, scale factors,
        unit strings, and the plot title to their respective datasets.

        Datasets initialised:
            plots.x:          x-axis data array.
            plots.y:          Primary y-axis data array.
            plots.y2:         Secondary y-axis data array.
            plots.error:      Error bar array (not initialised locally).
            plots.plot_title: Plot title string.
            plots.y_label:    y-axis label string.
            plots.x_label:    x-axis label string.
            plots.x_scale:    x-axis scale factor.
            plots.y_scale:    y-axis scale factor.
            plots.x_units:    x-axis unit string.
            plots.y_units:    y-axis unit string.
        """
        self.init('plots.x', self.plot_shape, varname='x', init_local=True)
        self.init('plots.y', self.plot_shape, varname='y', init_local=True)
        self.init('plots.y2', self.plot_shape, varname='y', init_local=True)
        self.init('plots.error', self.plot_shape, init_local=False)

        self.set('plots.plot_title', self.plot_title)
        self.set('plots.y_label', self.y_label)
        self.set('plots.x_label', self.x_label)
        self.set('plots.x_scale', self.x_scale)
        self.set('plots.y_scale', self.y_scale)
        self.set('plots.x_units', self.x_units)
        self.set('plots.y_units', self.y_units)

    def mutate_counts(self, idx_scan_value, counts):
        """
        Store raw PMT counts for a scan point and update the per-point histogram.

        Writes the count array to the 'counts' dataset at the given scan point index,
        updates the local counts array for resumption support, and (if histograms are
        enabled) bins the counts and writes the resulting histogram to both the
        per-point hist dataset and the hist_model for aggregate display.

        Args:
            idx_scan_value (int):       Index of the current scan point.
            counts (array-like[int]):   Raw PMT counts from all shots at this scan point.

        Side effects:
            Mutates stats.counts at idx_scan_value.
            Updates stat_model.counts local array.
            If enable_histograms:
                Resets and repopulates hist_model bins from counts.
                Mutates stats.hist at idx_scan_value.
                Updates stat_model.hist local array.
        """
        i = ((idx_scan_value, idx_scan_value + 1), (0, len(counts)))
        self.stat_model.mutate('counts', i, counts, update_local=False)

        # Update local counts array to support scan resumption
        self.stat_model.counts[idx_scan_value, 0:len(counts)] = counts

        if self.enable_histograms:
            # Bin the counts and update the per-point histogram dataset
            self.hist_model.reset_bins()
            self.hist_model.mutate(counts)

            self.stat_model.mutate('hist', idx_scan_value, self.hist_model.bins, update_local=False)
            self.stat_model.hist[idx_scan_value] = self.hist_model.bins

    def mutate_datasets(self, idx_scan_value, scan_value, results):
        """
        Update scan value and result datasets for a completed scan point.

        Convenience method that calls mutate_scan_values() and mutate_results()
        in sequence. Intended to be called by the scan framework after each point.

        Args:
            idx_scan_value (int):           Index of the current scan point.
            scan_value (float):             Scan parameter value at this point.
            results (array-like[float]):    Processed results for this scan point,
                                            one value per result series.
        """
        self.mutate_scan_values(idx_scan_value, scan_value)
        self.mutate_results(idx_scan_value, results)

    def mutate_plot(self, idx_scan_value, x, y, error=None):
        """
        Update the live plot datasets for a completed scan point.

        Writes x and y values to plots.x and plots.y at the given index, and
        optionally writes error bar data to plots.error. Mutations are applied
        to both the primary namespace and the mirror namespace ('current_scan')
        unless broadcast is False, in which case only the mirror namespace is
        updated.

        Args:
            idx_scan_value (int):           Index of the current scan point.
            x (float):                      x-axis value for this scan point
                                            (typically the scan parameter value).
            y (array-like[float]):          y-axis values for this scan point,
                                            one value per result series.
            error (array-like[float]|None): Error bar values for this scan point.
                                            If None, plots.error is not updated.

        Side effects:
            Mutates plots.x at idx_scan_value.
            Mutates plots.y at idx_scan_value.
            Mutates plots.error at idx_scan_value if error is not None.
        """
        which = 'both'
        if self.broadcast is False:
            which = 'mirror'

        i = idx_scan_value
        self.mutate('plots.x', i, x, varname='x', which=which)
        self.mutate('plots.y', i, y, varname='y', which=which)
        if error is not None:
            self.mutate('plots.error', i, error, which=which, update_local=False)

    def get_plot_data(self, mirror):
        """
        Retrieve the current plot data arrays from the dataset.

        Args:
            mirror (bool): If True, pulls data from the mirror namespace
                           ('current_scan'). If False, pulls from the primary
                           namespace.

        Returns:
            tuple(array-like, array-like, array-like): A tuple of
                (x_data, y_data, errors) arrays corresponding to plots.x,
                plots.y, and plots.error respectively.
        """
        x_data = self.get('plots.x', mirror=mirror)
        y_data = self.get('plots.y', mirror=mirror)
        errors = self.get('plots.error', mirror=mirror)
        return x_data, y_data, errors

    def mutate_scan_values(self, idx_scan_value, scan_value):
        """
        Update the scan values dataset at the given scan point index.

        Writes the scan parameter value to the 'scan_values' dataset in the
        stats namespace and updates the local scan_values array to support
        scan resumption.

        Args:
            idx_scan_value (int):   Index of the current scan point.
            scan_value (float):     Scan parameter value at this point.

        Side effects:
            Mutates stats.scan_values at idx_scan_value.
            Updates stat_model.scan_values local array.
        """
        self.stat_model.mutate('scan_values', idx_scan_value, scan_value, update_local=False)
        self.stat_model.scan_values[idx_scan_value] = scan_value

    def mutate_results(self, idx_scan_value, results):
        """
        Update the results dataset at the given scan point index.

        Writes the processed results for the current scan point to the
        'results' dataset in the stats namespace and updates the local
        results array to support scan resumption.

        Args:
            idx_scan_value (int):           Index of the current scan point.
            results (array-like[float]):    Processed results for this scan point,
                                            one value per result series.

        Side effects:
            Mutates stats.results at idx_scan_value.
            Updates stat_model.results local array.
        """
        self.stat_model.mutate('results', idx_scan_value, results, update_local=False)
        self.stat_model.results[idx_scan_value] = results

    def mutate_errors(self, idx_scan_value, error):
        """
        Update the errors dataset at the given scan point index.

        Writes the error in the mean value at the current scan point to the
        'error' dataset in the stats namespace and updates the local errors
        array to support scan resumption.

        Args:
            idx_scan_value (int):   Index of the current scan point.
            error (float):          Error in the mean measured value at
                                    this scan point.

        Side effects:
            Mutates stats.error at idx_scan_value.
            Updates stat_model.errors local array.
        """
        i = idx_scan_value
        self.stat_model.mutate('error', i, error, update_local=False)
        self.stat_model.errors[idx_scan_value] = error
