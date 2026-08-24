from datasets.scan_framework.model import Model
import numpy as np
from artiq.language.core import portable

__author__ = 'Elia Perego, You-Wei Cheah'


class HistModel(Model):
    """
    Dataset model for managing and storing PMT count histogram data.

    HistModel maintains one or two histogram arrays — a per-point bins array
    that is reset between scan points, and an optional aggregate_bins array that
    accumulates counts across all scan points for the duration of the experiment.
    Both can be mirrored to a live namespace for real-time display in the
    histogram applet.

    Binning behaviour is controlled by the discrete flag:
        discrete=True:  Bins are centred on integer values, with boundaries
                        placed at half-integer offsets (e.g. [-0.5, 0.5, 1.5, ...]).
                        Suitable for PMT photon count data.
        discrete=False: Bins span equal-width intervals across [bin_start, bin_end],
                        with boundaries at the interval edges. Suitable for
                        continuous-valued data.

    Class attributes:
        namespace (str):        Dataset key under which all datasets are created.
        mirror_namespace (str): Live mirror namespace, fixed to 'current_hist'.
        mirror (bool):          If True, datasets are mirrored to mirror_namespace.
        discrete (bool):        If True, bin boundaries are offset by 0.5 to centre
                                bins on integer count values. Default True.
        aggregate (bool):       If True, an additional aggregate histogram is maintained
                                that accumulates counts across all scan points.
                                Default False.

    Class attributes (plot format):
        x_label (str):    x-axis label.
        y_label (str):    y-axis label.
        x_units (int):    x-axis unit scale factor.
        plot_title (str): Title displayed on the histogram applet.

    Inherits:
        Model: Base dataset model providing namespace binding, dataset initialisation,
               mutation, and retrieval primitives.
    """

    namespace = ""
    mirror_namespace = "current_hist"
    mirror = True
    discrete = True
    aggregate = False

    # plots
    x_label = ""
    y_label = ""
    x_units = 1
    plot_title = ""

    def build(self, **kwargs):
        """
        Build the HistModel by delegating to the parent Model build().

        Args:
            **kwargs: Additional keyword arguments forwarded to the parent build().
        """
        super().build(**kwargs)

    def init_bins(self, bin_start, bin_end, nbins):
        """
        Initialise bin boundaries, bin size, and all internal histogram arrays.

        Computes bin boundaries and size based on the discrete flag, then
        allocates zero-filled arrays for per-point bins, aggregate bins, and
        mirror aggregate bins.

        For discrete data (e.g. integer PMT counts):
            bin_size       = (bin_end - bin_start) / (nbins - 1)
            bin_boundaries = linspace(bin_start - 0.5, bin_end + 0.5, nbins + 1)

        For continuous data:
            bin_size       = (bin_end - bin_start) / nbins
            bin_boundaries = linspace(bin_start, bin_end, nbins + 1)

        Args:
            bin_start (int|float):  Value of the first bin centre (discrete) or
                                    left edge (continuous).
            bin_end (int|float):    Value of the last bin centre (discrete) or
                                    right edge (continuous).
            nbins (int):            Number of bins to allocate.

        Side effects:
            Sets self.bin_start, self.bin_end, self.nbins, self.bin_size,
            self.bin_boundaries, self.bins, self.aggregate_bins, and
            self.mirror_aggregate_bins.
            Calls reset_bins() to zero all per-point bin counts.
        """
        self.bin_start = bin_start
        self.bin_end = bin_end
        self.nbins = nbins

        if self.discrete:
            self.bin_size = (self.bin_end - self.bin_start) / (self.nbins - 1)
            self.bin_boundaries = np.linspace(self.bin_start - 0.5,
                                              self.bin_end + 0.5,
                                              self.nbins + 1)
        else:
            self.bin_size = (self.bin_end - self.bin_start) / self.nbins
            self.bin_boundaries = np.linspace(self.bin_start, self.bin_end,
                                              self.nbins + 1)

        self.bins = np.full(self.nbins, fill_value=0, dtype=np.integer)
        self.aggregate_bins = np.full(self.nbins, fill_value=0, dtype=np.integer)
        self.mirror_aggregate_bins = np.full(self.nbins, fill_value=0, dtype=np.integer)
        self.reset_bins()

    @portable
    def reset_bins(self):
        """
        Reset the per-point bins array to all zeros.

        Called between scan points to clear the histogram before accumulating
        counts for the next point. Does not affect aggregate_bins or
        mirror_aggregate_bins.

        Side effects:
            Sets all entries of self.bins to 0.
        """
        for i in range(self.nbins):
            self.bins[i] = 0

    @portable
    def reset_aggregate_bins(self):
        """
        Reset the aggregate histogram arrays to all zeros.

        Called to clear the accumulated cross-point histogram, for example at
        the start of a new scan. Has no effect if aggregate is False.

        Side effects:
            If aggregate is True, sets all entries of self.aggregate_bins
            and self.mirror_aggregate_bins to 0.
        """
        if self.aggregate:
            for i in range(self.nbins):
                self.aggregate_bins[i] = 0
                self.mirror_aggregate_bins[i] = 0

    def init_datasets(self, broadcast=None, persist=None, save=None):
        """
        Initialise all histogram datasets in the dataset store.

        Writes bin boundaries, axis metadata, and zero-filled bin arrays to
        the dataset store. If aggregate is True, also initialises separate
        aggregate bin boundary and count datasets for both the primary and
        mirror namespaces.

        Args:
            broadcast (bool|None):  If True, datasets are broadcast. Passed
                                    through to the underlying set() calls.
            persist (bool|None):    If True, datasets are persisted.
            save (bool|None):       If True, datasets are saved to the HDF5 file.

        Datasets initialised:
            bin_boundaries:           Bin edge array, mirrored.
            x_units:                  x-axis unit scale factor.
            x_label:                  x-axis label string.
            y_label:                  y-axis label string.
            plot_title:               Histogram plot title string.
            bins:                     Per-point bin count array.
            aggregate_bin_boundaries: Bin edge array for aggregate histogram
                                      (if aggregate is True), written to both
                                      primary and mirror namespaces.
            aggregate_bins:           Aggregate bin count array (if aggregate is True),
                                      written to both primary and mirror namespaces.
        """
        self.set('bin_boundaries', self.bin_boundaries, broadcast=broadcast,
                 persist=persist, save=save, mirror=True)
        self.set('x_units', self.x_units, broadcast=broadcast, persist=persist, save=save)
        self.set('x_label', self.x_label, broadcast=broadcast, persist=persist, save=save)
        self.set('y_label', self.y_label, broadcast=broadcast, persist=persist, save=save)
        self.set('plot_title', self.plot_title, broadcast=broadcast, persist=persist, save=save)
        self.set('bins', self.bins, broadcast=broadcast, persist=persist, save=save)

        if self.aggregate:
            self.set('aggregate_bin_boundaries', self.bin_boundaries,
                     which='mirror', mirror=True)
            self.set('aggregate_bin_boundaries', self.bin_boundaries,
                     broadcast=broadcast, persist=persist, save=save,
                     which='main', mirror=False)
            self.set('aggregate_bins', self.mirror_aggregate_bins,
                     which='mirror', mirror=True)
            self.set('aggregate_bins', self.aggregate_bins,
                     broadcast=broadcast, persist=persist, save=save,
                     which='main', mirror=False)

    def mutate(self, values, broadcast=None, persist=None, save=None):
        """
        Bin one or more values and write the updated histogram to the dataset store.

        If aggregate is True, first retrieves the current mirror aggregate bins
        from the dataset store to synchronise with any external updates before
        adding new counts. Accepts a single value, a list, or a numpy array.
        After binning all values, delegates to set_bins() to write the updated
        arrays to the dataset store.

        Args:
            values (int|float|list|np.ndarray): Value or collection of values
                                                to bin. Each value is mapped to
                                                a bin index via bin_value().
            broadcast (bool|None):  Forwarded to set_bins().
            persist (bool|None):    Forwarded to set_bins().
            save (bool|None):       Forwarded to set_bins().

        Side effects:
            Updates self.bins and (if aggregate) self.aggregate_bins and
            self.mirror_aggregate_bins.
            Calls set_bins() to write updated arrays to the dataset store.
        """
        if self.aggregate:
            self.mirror_aggregate_bins = self.get('aggregate_bins', mirror=True)

        if isinstance(values, list) or isinstance(values, np.ndarray):
            for val in values:
                self.bin_value(val)
        else:
            self.bin_value(values)
        self.set_bins(broadcast=broadcast, persist=persist, save=save)

    @portable
    def set_bins(self, broadcast=None, persist=None, save=None):
        """
        Write the current bin arrays to the dataset store.

        Writes the per-point bins array to the primary namespace. If aggregate
        is True, also writes aggregate_bins to the primary namespace and
        mirror_aggregate_bins to the mirror namespace.

        Args:
            broadcast (bool|None):  If True, datasets are broadcast.
            persist (bool|None):    If True, datasets are persisted.
            save (bool|None):       If True, datasets are saved to the HDF5 file.

        Side effects:
            Sets 'bins' in the primary namespace.
            If aggregate: sets 'aggregate_bins' in both primary and mirror namespaces.
        """
        self.set('bins', self.bins, broadcast=broadcast, persist=persist, save=save)
        if self.aggregate:
            self.set('aggregate_bins', self.aggregate_bins, broadcast=broadcast,
                     persist=persist, save=save, which='main')
            self.set('aggregate_bins', self.mirror_aggregate_bins, broadcast=broadcast,
                     persist=persist, save=save, which='mirror', mirror=True)

    @portable
    def bin_value(self, value):
        """
        Map a single value to its bin index and increment the appropriate counters.

        Computes the bin index as:
            bin = int((value - bin_start) / bin_size)

        Values that fall above the last bin boundary are clamped to the last bin
        (nbins - 1) to prevent out-of-bounds indexing. Values below bin_start
        will produce a negative bin index and are not explicitly handled.

        Args:
            value (int|float): The value to bin.

        Side effects:
            Increments self.bins[bin] by 1.
            If aggregate: increments self.aggregate_bins[bin] and
            self.mirror_aggregate_bins[bin] by 1.
        """
        bin = int((value - self.bin_start) / self.bin_size)

        # Clamp to last bin if value exceeds the upper boundary
        if bin >= self.nbins:
            bin = self.nbins - 1
        self.bins[bin] += 1
        if self.aggregate:
            self.aggregate_bins[bin] += 1
            self.mirror_aggregate_bins[bin] += 1
