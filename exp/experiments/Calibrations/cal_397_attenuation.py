from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, parallel, kernel, delay
from artiq.language.units import ns
from datasets.experiment_model import ExperimentModel
from subsequences.pmt_counter import PmtCounter
from subsequences.sp_excitation import SPExcitation

import numpy as np

__author__ = 'Elia Perego, You-Wei Cheah'


def first_local_maximum(arr):
    """
    Find the first local maximum in an array.

    A local maximum is defined as an element strictly greater than both its
    immediate left and right neighbors.

    Args:
        arr (array-like): 1D sequence of numeric values to search.

    Returns:
        tuple(int, float): Index and value of the first local maximum.
        tuple(None, None): If no local maximum is found.
    """
    for i in range(1, len(arr) - 1):
        if arr[i] > arr[i - 1] and arr[i] > arr[i + 1]:
            return i, arr[i]
    return None, None


class Cal397Att(Scan, Experiment):
    """
    Calibrates the 397 nm laser attenuation for Doppler cooling and state readout.

    The experiment scans the 397 nm beam attenuation while measuring PMT counts
    under two conditions per scan point:
        - Shot 0 (background): 866 nm repumper off — measures scattered light
          and dark counts with no ion fluorescence.
        - Shot 1 (total):      866 nm repumper on  — measures full ion fluorescence.

    The difference (total − background) produces a fluorescence curve as a function
    of 397 nm power. Two attenuation values are extracted from this curve:

        - Cooling attenuation:  The first point where the signal reaches 33% of
                                the peak, representing the onset of efficient
                                Doppler cooling.
        - Readout attenuation:  The attenuation at the first local maximum,
                                where fluorescence is highest for state discrimination.

    Both values are written back to the parameter database for their respective
    downstream sequences.

    Inherits:
        Scan:       Custom scan infrastructure for parameter iteration,
                    data collection, and result storage.
        Experiment: ARTIQ base experiment class.
    """

    @override
    def exp_sequences(self):
        """
        Register PMT counting and 397/866 nm excitation subsequences.

        PmtCounter:   Collects photon counts over a fixed readout window.
        SPExcitation: Drives the 397 nm and 866 nm beams for fluorescence excitation.
        """
        self.register_sequence(PmtCounter(self))
        self.register_sequence(SPExcitation(self))

    @override
    def exp_parameters(self):
        """
        Register scan and fixed parameters for the experiment.

        Scan parameter:
            att_397: 397 nm beam attenuation scanned from 30 dB to 14 dB
                     across 40 evenly spaced points (higher attenuation = lower power).

        Fixed parameters:
            readout_duration: PMT integration window, default 100 ms.
            freq_397:         397 nm laser frequency, default 185 MHz.
            dds_866 defaults: Frequency and attenuation defaults for the 866 nm DDS channel.

        Scan configuration:
            n_dataseries: 3 — stores total counts, background counts, and
                          their difference as separate data series.
            n_shots:      2 — one background shot and one fluorescence shot per point.
        """
        self.register_scan_parameter('att_397', 0, 'dB', 30, 14, 40)

        self.pm.register_parameter('readout_duration',
                                   NumberValue(default=100.e-3, unit='ms'))
        self.pm.register_parameter('freq_397',
                                   NumberValue(default=185.e6, unit='MHz'))
        self.pm.register_dds_defaults('dds_866')

        self.n_dataseries = 3

        # Two shots per scan point: shot 0 = background, shot 1 = fluorescence
        self.root.n_shots = 2

    @override
    def exp_prepare(self):
        """
        Configure the dataset model and assign fixed parameter values before the scan.

        Dataset model:
            - Mirrored, broadcast, saved, and persisted.
            - Histograms and fitting enabled.
            - x-axis: 397 attenuation in dB.
            - y-axis: Population (normalised fluorescence, dimensionless).
            - Stores 3 data series: total counts, background counts, difference.

        Fixed subsequence parameters assigned here:
            PmtCounter.readout_duration: Integration window duration.
            SPExcitation.duration:       Excitation pulse duration (matches readout window).
            SPExcitation.att_866:        866 nm beam attenuation from parameter database.
            SPExcitation.freq_866:       866 nm laser frequency from parameter database.
            SPExcitation.freq_397:       397 nm laser frequency from parameter database.
        """
        self.root.n_dataseries = self.n_dataseries

        x_label = '397 Attenuation'
        x_units = 'dB'
        x_scale = 1

        self.exp_model = ExperimentModel(self,
                                         namespace=f'{self.root.name}',
                                         mirror=True,
                                         broadcast=True,
                                         save=True,
                                         persist=True,
                                         enable_histograms=True,
                                         enable_fit=True,
                                         x_label=x_label,
                                         x_units=x_units,
                                         x_scale=x_scale,
                                         y_label='Population',
                                         y_units='',
                                         plot_title=f'{self.root.name}')
        self.register_dataset(self.exp_model)

        # Assign fixed (non-scanned) parameters to subsequences
        self.PmtCounter.readout_duration = self.readout_duration
        self.SPExcitation.duration = self.readout_duration
        self.SPExcitation.att_866 = self.att_866
        self.SPExcitation.freq_866 = self.freq_866
        self.SPExcitation.freq_397 = self.freq_397

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Scan sequence executed on the ARTIQ kernel for each scan point.

        Both shots begin with the same DDS configuration:
            - dds_397 set to freq_397 and attenuated to the current scan value.
            - dds_866 set to freq_866 and its fixed attenuation.
            - dds_397 beam switched on.

        Shot 0 (background, idx_shot == 0):
            866 nm repumper is switched OFF. The ion is shelved in the
            metastable D state and produces no fluorescence. PMT counts
            reflect only background scatter and detector dark counts.

        Shot 1 (fluorescence, idx_shot == 1):
            866 nm repumper is switched ON. The ion cycles on the
            397 nm transition and produces fluorescence. PMT counts
            reflect total signal (background + ion fluorescence).

        In both shots, the DDS updates and PMT counting are parallelised
        to minimise dead time.

        Args:
            idx_scan_value (int):   Index of the current attenuation step.
            scan_value (float):     Current 397 nm attenuation in dB.
            idx_shot (int):         Shot index within the scan point (0 or 1).

        Returns:
            int: PMT counts collected during the readout window.
        """
        # Configure 397 nm DDS: frequency then attenuation (scan value)
        self.root.dds_397.set(frequency=self.freq_397)
        delay(500*ns)
        self.root.dds_397.set_att(scan_value)

        # Configure 866 nm DDS: frequency and fixed attenuation
        self.root.dds_866.set(frequency=self.freq_866)
        delay(500*ns)
        self.root.dds_866.set_att(self.att_866)

        self.root.dds_397.sw.on()

        if idx_shot == 0:
            # Background shot: repumper off, ion dark — measure scatter only
            with parallel:
                self.root.dds_866.sw.off()
                counts = self.PmtCounter.sequence()
            return counts

        # Fluorescence shot: repumper on, ion bright — measure total signal
        with parallel:
            self.root.dds_866.sw.on()
            counts = self.PmtCounter.sequence()
        return counts

    @override
    def exp_datasets(self, idx_scan_value, scan_value, readouts):
        """
        Compute and store per-point results after both shots complete.

        Separates the two readouts into background and total counts, computes
        their difference as the net fluorescence signal, and writes all three
        series to the dataset. Triggers an applet redraw after each point.

        Args:
            idx_scan_value (int):       Index of the current attenuation step.
            scan_value (float):         Current 397 nm attenuation in dB.
            readouts (list[int]):       PMT counts from each shot:
                                            readouts[0] — background (866 off),
                                            readouts[1] — total (866 on).

        Side effects:
            Writes (total, background, diff) to dataset results and plot arrays.
            Pulses plots.trigger to force an applet redraw.
        """
        background = readouts[0]
        total = readouts[1]
        diff = total - background

        results = (total, background, diff)
        self.root.dataset.mutate_results(idx_scan_value, results)
        self.root.dataset.mutate_plot(idx_scan_value, scan_value, results)

        # Pulse trigger dataset to force applet redraw
        self.root.dataset.set('plots.trigger', 1, which='mirror')
        self.root.dataset.set('plots.trigger', 0, which='mirror')

    @override
    def exp_analyze(self):
        """
        Extract optimal cooling and readout attenuations and update the parameter database.

        Algorithm:
            1. Retrieve the attenuation scan values and the three result series
               (total, background, diff) from the dataset.
            2. Find the first local maximum of the difference (fluorescence) curve.
               This is the readout attenuation, where fluorescence is highest
               for state discrimination.
            3. Find the first attenuation where the fluorescence signal reaches
               33% of the peak value. This is the cooling attenuation, chosen to
               balance scattering rate and cooling efficiency.
            4. Log both values and write them to the parameter database.

        Attenuation targets:
            Cooling attenuation:  First point where diff >= 0.33 * peak_diff.
            Readout attenuation:  Attenuation at the first local maximum of diff.

        Side effects:
            Logs new attenuation values via self.logger.
            Updates 'att_397' in the parameter database:
                - 'DopplerCooling' sequence receives the cooling attenuation.
                - 'StateReadout'   sequence receives the readout attenuation.
        """
        x = self.root.dataset.get('stats.scan_values')
        total, background, diff = np.transpose(
            self.root.dataset.get('stats.results'))

        # Readout attenuation: first local maximum of the fluorescence curve
        idx_max, y_max = first_local_maximum(diff)

        # Cooling attenuation: first point at 33% of the fluorescence peak
        target = y_max * .33
        idx_cool = np.argwhere(diff >= target)[0][0]

        new_397_cool = x[idx_cool]
        new_397_readout = x[idx_max]

        self.logger.info(f'New 397 Atts: Cooling {new_397_cool} and '
                         f'Readout {new_397_readout}')

        # Write calibrated attenuation values to the parameter database
        self.pm.db.update_single_parameter('att_397', new_397_cool,
                                           'DopplerCooling')
        self.pm.db.update_single_parameter('att_397', new_397_readout,
                                           'StateReadout')
