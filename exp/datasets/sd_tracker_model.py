from core.analysis.SD_transitions import SDTransitions
from datasets.scan_framework.model import Model
import numpy as np

__author__ = 'Elia Perego, You-Wei Cheah'


class SDTrackerModel(Model):
    """
    Dataset model for the Shelving-Deshelving (SD) line drift tracker.

    SDTrackerModel manages the storage and visualisation of line center frequency
    and magnetic field measurements collected by the SD tracker over time. It tracks
    two physical quantities derived from pairs of SD transition measurements:

        line_center (Hz):   The optical transition frequency at the current time,
                            used to correct for slow laser or cavity frequency drifts.
        B_field (T):        The magnetic field strength derived from the Zeeman
                            splitting between SD transitions.

    Measurements are accumulated in memory as time-stamped arrays and written to
    persistent datasets for display in the drift tracker plot applet. Unlike
    ScanModel and ExperimentModel, SDTrackerModel does not mirror datasets to
    'current_scan' and does not use histograms or fitting infrastructure.

    Child models and features:
        Histograms: Disabled (enable_histograms = False).
        Fitting:    Disabled (enable_fit = False).
        Mirroring:  Disabled (mirror = False).

    Class attributes (dataset settings):
        namespace (str):  Dataset key under which all datasets are created.
                          Fixed to 'SD_Tracker'.
        broadcast (bool): If True, all datasets are broadcast when created.
        persist (bool):   If True, all datasets are persisted.
        save (bool):      If True, all datasets are saved to the HDF5 file.

    Class attributes (feature flags):
        mirror (bool):            Disabled — datasets are not mirrored to a
                                  mirror namespace.
        enable_histograms (bool): Disabled — no per-point histogram data is generated.
        enable_fit (bool):        Disabled — no fit model is created.

    Class attributes (plot format):
        x_label (str):    x-axis label, fixed to 'time'.
        y_label (str):    y-axis label.
        x_scale (float):  x-axis scale factor.
        y_scale (float):  y-axis scale factor.
        x_units (str):    x-axis unit string.
        y_units (str):    y-axis unit string.
        plot_title (str): Fixed to 'Drift tracker plot'.

    Inherits:
        Model: Base dataset model providing namespace binding, dataset initialisation,
               mutation, and retrieval primitives.
    """

    # datasets
    namespace = 'SD_Tracker'
    broadcast = True
    persist = True
    save = True

    # settings
    mirror = False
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
        """
        Initialise the SD tracker model and its in-memory measurement arrays.

        Creates an SDTransitions instance for computing line center and magnetic
        field from raw transition frequency measurements. Initialises four empty
        arrays for accumulating time-stamped line center and B-field measurements
        as the tracker runs.

        Args:
            bind (bool):    Unused in this implementation; present for interface
                            compatibility with the parent class.
            **kwargs:       Additional keyword arguments (unused).

        Side effects:
            Creates self.sd_transitions (SDTransitions).
            Initialises self.t_measure_line_center, self.line_center,
            self.t_measure_B, and self.B_field as empty numpy arrays.
        """
        self.sd_transitions = SDTransitions()
        self.t_measure_line_center = np.array([])
        self.line_center = np.array([])
        self.t_measure_B = np.array([])
        self.B_field = np.array([])
        print('initialize SD tracking model')

    def bind(self):
        """
        Bind the SD tracker model and child models to their namespaces.

        The SD tracker model's own namespace is bound first via the parent bind(),
        since child model namespaces are constructed by extending it.
        Sub-namespaces are assigned as follows:

            stat_model:  '<namespace>.stats'   / '<mirror_namespace>.stats'
            hist_model:  '<namespace>.hist'    / 'current_hist'  (only if enable_histograms)

        Note:
            enable_histograms is False by default, so hist_model binding is
            skipped under normal operation.
        """
        # Bind the SD tracker namespace first; child namespaces extend from it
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
        Connect the model to a scan instance.

        Currently a stub — no configuration is read from the scan object and
        no datasets are initialised here. Dataset initialisation is handled
        separately via init_datasets().

        Args:
            scan: The scan or experiment object to attach (currently unused).
        """
        print('attached')

    def store(self, fit):
        """
        Store a fit result in the model.

        Currently a stub reserved for future implementation of fit result
        persistence and dataset writing.

        Args:
            fit: Fit result object to store (currently unused).
        """
        ...

    def init_datasets(self, n_results):
        """
        Initialise all datasets required for SD tracker operation.

        Called during the SD tracker initialisation stage. Creates persistent
        datasets for center frequencies, B-field, and measurement timestamps
        if they do not already exist, then initialises plot datasets. Also
        creates a fit result dataset of shape (1, 2) if not already present.

        Dataset initialisation is skipped silently if datasets already exist,
        allowing the tracker to resume across experiment runs without overwriting
        previously accumulated data.

        Args:
            n_results (int): Number of result entries to allocate, corresponding
                             to the number of SD transition measurements expected.

        Datasets initialised (if not already present):
            center_frequencies: Line center frequency array, shape [n_results], float32.
            B_field:            Magnetic field array, shape [n_results], float32.
            T_measure:          Measurement timestamp array, shape [n_results], float32.
            fit:                Fit result array, shape (1, 2), float32.
            plots.*:            Plot data and metadata arrays (via init_plots).

        Side effects:
            Sets self.x_shape and self.plot_shape from the current length of
            t_measure_line_center.
        """
        print('initialize SD datasets')
        shape = np.array([n_results])

        self.x_shape = np.array(list(range(0, len(self.t_measure_line_center))))
        self.plot_shape = list(self.x_shape) + [1]

        if not self.exists('center_frequencies'):
            try:
                for name in ('center_frequencies', 'B_field', 'T_measure'):
                    self.init(name, shape=shape, varname=name, fill_value=0,
                              dtype=np.float32, broadcast=True)
                self.init_plots()
            except Exception:
                pass

        if not self.exists('fit'):
            print('attempt to initialize fit')
            try:
                name = 'fit'
                self.init(name, shape=(1, 2), varname=name, fill_value=0.,
                          dtype=np.float32, broadcast=True)
            except Exception as e:
                print('Initialization fit', e)
                pass

    def init_plots(self):
        """
        Initialise all plot data and metadata datasets for the drift tracker.

        Creates zero-filled arrays for x, y, fit curve, and error plot data,
        all sized to a fixed length of 100 points to provide a scrolling display
        window in the drift tracker applet. Also writes axis labels, scale factors,
        unit strings, and the plot title to their respective datasets, then
        triggers an initial plot draw.

        Note:
            Plot arrays are fixed at length 100 regardless of n_results, providing
            a rolling window view of the most recent tracker measurements. As new
            measurements arrive, older entries are shifted out via mutate_plot().

        Datasets initialised:
            plots.x:          x-axis (time) data array, shape [100], locally cached.
            plots.y:          y-axis data array, shape [100, 1], locally cached.
            plots.fit:        Fitted drift curve array, shape [0, 1].
            plots.error:      Error bar array, shape plot_shape.
            plots.plot_title: Plot title string.
            plots.y_label:    y-axis label string.
            plots.x_label:    x-axis label string.
            plots.x_scale:    x-axis scale factor.
            plots.y_scale:    y-axis scale factor.
            plots.x_units:    x-axis unit string.
            plots.y_units:    y-axis unit string.
            plots.trigger:    Redraw trigger, set to 1 on completion.
        """
        _a = np.array(list(range(100)))

        self.init('plots.x', list(_a.shape), varname='x', init_local=True, fill_value=0)
        self.init('plots.y', list(_a.shape) + [1], varname='y', init_local=True)
        self.init('plots.fit', list(np.array([0, 0])) + [1], varname='y', init_local=True)
        self.init('plots.error', self.plot_shape, init_local=False)

        self.set('plots.plot_title', self.plot_title)
        self.set('plots.y_label', self.y_label)
        self.set('plots.x_label', self.x_label)
        self.set('plots.x_scale', self.x_scale)
        self.set('plots.y_scale', self.y_scale)
        self.set('plots.x_units', self.x_units)
        self.set('plots.y_units', self.y_units)

        # Trigger initial plot draw
        self.set('plots.trigger', 1)

    def mutate_counts(self, idx_scan_value, counts):
        """
        Store raw PMT counts for a tracker measurement point and optionally
        update the per-point histogram.

        Writes the count array to the 'counts' dataset at the given index,
        updates the local counts array for resumption support, and (if histograms
        are enabled) bins the counts and writes the resulting histogram.

        Note:
            enable_histograms is False by default for SDTrackerModel, so the
            histogram branch is not executed under normal operation.

        Args:
            idx_scan_value (int):       Index of the current measurement point.
            counts (array-like[int]):   Raw PMT counts from all shots at this point.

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

    def mutate_datasets(self, idx_value, scan_value):
        """
        Update datasets for a completed tracker measurement point.

        Currently a stub — no dataset mutations are performed. Reserved for
        future implementation of per-point dataset updates in the SD tracker.

        Args:
            idx_value (int):    Index of the current measurement point.
            scan_value (float): Tracker parameter value at this point.
        """
        pass

    def mutate_plot(self, idx_scan_value, x, y, is_remove=False):
        """
        Update the live drift tracker plot datasets for a measurement point.

        In normal operation, mutates plots.x and plots.y at the given index
        and refreshes plots.fit from the current fit dataset. If the primary
        mutate call fails (e.g. because the dataset is owned by a different
        experiment), falls back to a get-modify-set pattern to apply the update.

        If is_remove is True, shifts all entries after the given index one
        position to the left and sets the last entry to NaN, effectively removing
        the measurement at that index from the scrolling plot window.

        Args:
            idx_scan_value (int):   Index of the measurement point to update
                                    or remove.
            x (float):              x-axis (time) value for this measurement.
            y (float|array-like):   y-axis value(s) for this measurement.
            is_remove (bool):       If True, remove the entry at idx_scan_value
                                    by left-shifting subsequent entries and filling
                                    the last position with NaN. Default False.

        Side effects:
            Mutates or sets plots.x and plots.y in the dataset store.
            Sets plots.fit from the current 'SD_Tracker.fit' dataset.
        """
        which = 'both'
        if self.broadcast is False:
            which = 'mirror'

        i = idx_scan_value

        if is_remove:
            # Shift all entries after remove_index left by one, fill last with NaN
            remove_index = idx_scan_value
            x_dataset = self.get_dataset(f'{self.namespace}.plots.x')
            y_dataset = self.get_dataset(f'{self.namespace}.plots.y')

            x_dataset[remove_index:-1] = x_dataset[remove_index + 1:]
            x_dataset[-1] = np.nan

            y_dataset[remove_index:-1] = y_dataset[remove_index + 1:]
            y_dataset[-1] = np.nan

            self.set('plots.x', x_dataset)
            self.set('plots.y', y_dataset)
            return

        try:
            self.mutate('plots.x', i, x, varname='x', which=which, update_local=False)
            self.mutate('plots.y', i, y, varname='y', which=which, update_local=False)

        except Exception:
            # Fallback: if the dataset is owned by a different experiment,
            # mutate will fail — use get-modify-set instead
            for plot_value, plot_param in zip((x, y), ('x', 'y')):
                print(plot_value, plot_param)
                _dataset = self.get_dataset(f'{self.namespace}.plots.{plot_param}')
                _dataset[i] = plot_value
                self.set(f'plots.{plot_param}', _dataset)
                print(_dataset.shape)

        self.set('plots.fit', self.get_dataset(f'{self.namespace}.fit'))

    def get_plot_data(self, mirror):
        """
        Retrieve the current drift tracker plot data arrays.

        Args:
            mirror (bool): If True, pulls data from the mirror namespace.
                           If False, pulls from the primary 'SD_Tracker' namespace.

        Returns:
            tuple(array-like, array-like, array-like): A tuple of
                (x_data, y_data, errors) corresponding to plots.x, plots.y,
                and plots.error respectively.
        """
        x_data = self.get('plots.x', mirror=mirror)
        y_data = self.get('plots.y', mirror=mirror)
        errors = self.get('plots.error', mirror=mirror)
        return x_data, y_data, errors

    def mutate_scan_values(self, idx_scan_value, scan_value):
        """
        Update the scan values dataset at the given measurement index.

        Writes the tracker parameter value to the 'scan_values' dataset in the
        stats namespace and updates the local scan_values array to support
        resumption across experiment runs.

        Args:
            idx_scan_value (int):   Index of the current measurement point.
            scan_value (float):     Tracker parameter value at this point.

        Side effects:
            Mutates stats.scan_values at idx_scan_value.
            Updates stat_model.scan_values local array.
        """
        self.stat_model.mutate('scan_values', idx_scan_value, scan_value, update_local=False)
        self.stat_model.scan_values[idx_scan_value] = scan_value

    def mutate_results(self, idx_scan_value, results):
        """
        Update the results dataset at the given measurement index.

        Writes the processed results for the current tracker measurement to the
        'results' dataset in the stats namespace and updates the local results
        array to support resumption across experiment runs.

        Args:
            idx_scan_value (int):           Index of the current measurement point.
            results (array-like[float]):    Processed results for this point,
                                            one value per result series.

        Side effects:
            Mutates stats.results at idx_scan_value.
            Updates stat_model.results local array.
        """
        self.stat_model.mutate('results', idx_scan_value, results, update_local=False)
        self.stat_model.results[idx_scan_value] = results

    def mutate_errors(self, idx_scan_value, error):
        """
        Update the errors dataset at the given measurement index.

        Writes the error in the mean value at the current tracker measurement
        to the 'error' dataset in the stats namespace and updates the local
        errors array to support resumption across experiment runs.

        Args:
            idx_scan_value (int):   Index of the current measurement point.
            error (float):          Error in the mean measured value at this point.

        Side effects:
            Mutates stats.error at idx_scan_value.
            Updates stat_model.errors local array.
        """
        i = idx_scan_value
        self.stat_model.mutate('error', i, error, update_local=False)
        self.stat_model.errors[idx_scan_value] = error
