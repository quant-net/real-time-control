from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import (
    BooleanValue,
    NumberValue,
    StringValue,
    EnumerationValue,
    delay,
    kernel,
    parallel
)
from artiq.language.units import dB, MHz, us
from subsequences.pmt_counter import PmtCounter
from subsequences.sp_excitation import SPExcitation
from datasets.experiment_model import ExperimentModel
import numpy as np


class StateReadout(Scan):
    """
    PMT-based state readout scan subsequence.

    StateReadout configures readout excitation, collects PMT counts for each
    scan point, analyzes counts according to the selected readout mode, and
    mutates the root experiment dataset for plotting and storage.
    """

    @override
    def exp_sequences(self):
        """Register PMT counting and 397/866 nm excitation subsequences."""
        self.register_sequence(PmtCounter(self))
        self.register_sequence(SPExcitation(self))

    @override
    def exp_parameters(self):
        """Register readout timing, threshold, mode, shot count, and DDS parameters."""
        self.pm.register_parameter('readout_duration',
                                   NumberValue(default=1e-3, unit='us'))
        self.pm.register_parameter('additional_repump_duration',
                                   NumberValue(default=5e-6, unit='us'))
        self.pm.register_parameter('readout_threshold',
                                   StringValue('0'))
        self.pm.register_parameter('readout_mode',
                                   EnumerationValue([
                                       'pmt_states',
                                       'pmt_parity',
                                       'pmt_excitation',
                                       'pmt_total_counts',
                                       'pmt_total_counts_average'],
                                       default='pmt_total_counts'))
        self.pm.register_parameter('exp_per_point',
                                   NumberValue(default=100, type='int',
                                               precision=0, scale=1,
                                               step=1, min=1))
        self.pm.register_parameter('enable_866_diff_mode', BooleanValue(True))

        self.pm.register_dds_defaults('dds_397')
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_854')

        self.root.n_shots = self.exp_per_point

    @override
    def exp_datasets(self, idx_scan_value, scan_value, readouts):
        """
        Analyze and store readouts for a completed scan point.

        Args:
            idx_scan_value (int): Scan point index.
            scan_value (float): Scan x value.
            readouts (array-like): PMT counts collected for the point.

        Side effects:
            Mutates result, count, and plot datasets, then pulses the mirror
            plot trigger.
        """
        results = self._pmt_counts_analysis(readouts)
        self.root.dataset.mutate_results(idx_scan_value, results)
        self.root.dataset.mutate_counts(idx_scan_value, readouts)
        self.root.dataset.mutate_plot(idx_scan_value, scan_value, results)

        # tell the current_scan applet to redraw itself
        self.root.dataset.set('plots.trigger', 1, which='mirror')
        self.root.dataset.set('plots.trigger', 0, which='mirror')

    @override
    def exp_prepare(self):
        """Initialize the experiment dataset and propagate readout parameters."""
        print(self.exp_per_point)
        # Register dataset
        self.root.n_dataseries = self._n_dataseries()
        x_label = getattr(self.root, 'x_label', '')
        x_units = getattr(self.root, 'x_units', '')
        x_scale = getattr(self.root, 'x_scale', 1)
        plot_title = getattr(self.root, 'plot_title', f'{self.root.name}')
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
                                         plot_title=plot_title)
        self.register_dataset(self.exp_model)

        # Assign parameters
        self.SPExcitation.duration = self.readout_duration
        self.SPExcitation.repumper_extra_duration = \
            self.additional_repump_duration

        self.SPExcitation.att_397 = self.att_397
        self.SPExcitation.freq_397 = self.freq_397

        self.SPExcitation.att_866 = self.att_866
        self.SPExcitation.freq_866 = self.freq_866

        self.SPExcitation.att_854 = self.att_854
        self.SPExcitation.freq_854 = self.freq_854

        self.PmtCounter.readout_duration = self.readout_duration
        self.PmtCounter.enable_866_diff_mode = self.enable_866_diff_mode

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Execute a single readout shot.

        Args:
            idx_scan_value (int): Scan point index.
            scan_value (float): Scan x value.
            idx_shot (int): Shot index within the scan point.

        Returns:
            int: PMT counts collected during the readout gate.
        """
        self.core.break_realtime()  # YWC needed to not have RTIO errors?
        # start doppler cooling hard-code block
        tmp_397 = self.SPExcitation.freq_397
        tmp_att_397 = self.SPExcitation.att_397
        self.SPExcitation.freq_397 = 222.56 * MHz
        self.SPExcitation.att_397 = 16.5 * dB

        self.SPExcitation.sequence()  # doppler cooling required here maybe?
        delay(1 * us)
        self.SPExcitation.freq_397 = tmp_397
        self.SPExcitation.att_397 = tmp_att_397
        # end doppler cooling hard-code block

        with parallel:
            self.SPExcitation.sequence()
            counts = self.PmtCounter.sequence()
        return counts

    def _n_dataseries(self):
        """
        Return the number of result series produced by the readout mode.

        Returns:
            int: Number of result values stored per scan point.
        """
        n_res = 1
        if self.readout_mode == 'pmt_states':
            n_res = 1 + len(self.readout_threshold.split(','))
        elif self.readout_mode == 'pmt_parity':
            n_res = 2 + len(self.readout_threshold.split(','))
        return n_res

    def _pmt_counts_analysis(self, readouts):
        """
        Convert raw PMT counts into the configured readout result.

        Args:
            readouts (array-like): Raw PMT counts from all shots at a scan point.

        Returns:
            list|np.ndarray: Population, parity, excitation, or total-count
            result values according to self.readout_mode.
        """
        threshold_list = [int(float(x))
                          for x in self.readout_threshold.split(',')]

        if len(readouts) != 0:
            if len(threshold_list) == 1:
                excited_percentage = [
                    np.count_nonzero(readouts <= threshold_list[0])
                    / float(len(readouts))]
            else:
                threshold_list = sorted(threshold_list)
                binned = np.histogram(readouts, bins=[0]+threshold_list)[0]
                excited_percentage = binned/float(len(readouts))
        else:
            excited_percentage = [0]

        zero_dark_ion_prob = 1 - sum(excited_percentage)

        if self.readout_mode == 'pmt_states':
            excited_percentage = np.append(excited_percentage,
                                           [zero_dark_ion_prob])

        elif self.readout_mode == 'pmt_parity':
            ion_num = len(excited_percentage)
            excited_percentage = np.append(excited_percentage,
                                           [zero_dark_ion_prob])
            # Parity id defined to be Poevev-Podd
            # (even number of S ions SSS-> negative parity )
            parity = [(-1.0)**(ion_num-i) * excited_percentage[i]
                      for i in range(len(excited_percentage))]
            parity = np.sum(np.array(parity))
            excited_percentage = np.append(excited_percentage, [parity])

        elif self.readout_mode == 'pmt_excitation':
            # Add calculation for excitation (DD+1/2(SD+DS))
            ion_num = len(excited_percentage)
            excitation = [((ion_num-i)*excited_percentage[i]) / ion_num
                          for i in range(len(excited_percentage))]
            excitation = np.sum(np.array(excitation))
            excited_percentage = [excitation]

        elif self.readout_mode.startswith('pmt_total_counts'):
            total_counts = np.sum([readouts[i] for i in range(len(readouts))])
            excited_percentage = [total_counts]
            if self.readout_mode == 'pmt_total_counts_average':
                excited_percentage = [total_counts / self.exp_per_point]

        return excited_percentage
