from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, parallel, kernel, delay
from artiq.language.units import ns
from datasets.test_model import TestModel
from subsequences.pmt_counter import PmtCounter
from subsequences.sp_excitation import SPExcitation

import numpy as np

__author__ = 'Elia Perego, You-Wei Cheah'


def first_local_maximum(arr):
    for i in range(1, len(arr) - 1):
        if arr[i] > arr[i - 1] and arr[i] > arr[i + 1]:
            return i, arr[i]
    return None, None  # No local max found


class Cal397Att(Scan, Experiment):
    @reimplement
    def exp_sequences(self):
        self.register_sequence(PmtCounter(self))
        self.register_sequence(SPExcitation(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('att_397', 0, 'dB', 30, 14, 40)

        self.pm.register_parameter('readout_duration',
                                   NumberValue(default=100.e-3, unit='ms'))
        self.pm.register_parameter('freq_397',
                                   NumberValue(default=185.e6, unit='MHz'))
        self.pm.register_dds_defaults('dds_866')

        self.n_dataseries = 3

        # The number of shots must be set here.
        self.root.n_shots = 2

    @reimplement
    def exp_prepare(self):
        self.root.n_dataseries = self.n_dataseries

        x_label = '397 Attenuation'
        x_units = 'dB'
        x_scale = 1

        self.dataset_model = TestModel(self,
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
        self.register_dataset(self.dataset_model)

        # Assign values to not-scannable parameters
        self.PmtCounter.readout_duration = self.readout_duration
        self.SPExcitation.duration = self.readout_duration
        self.SPExcitation.att_866 = self.att_866
        self.SPExcitation.freq_866 = self.freq_866
        self.SPExcitation.freq_397 = self.freq_397

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):

        self.root.dds_397.set(frequency=self.freq_397)
        delay(500*ns)
        self.root.dds_397.set_att(scan_value)

        self.root.dds_866.set(frequency=self.freq_866)
        delay(500*ns)
        self.root.dds_866.set_att(self.att_866)

        self.root.dds_397.sw.on()

        if idx_shot == 0:
            with parallel:
                self.root.dds_866.sw.off()
                counts = self.PmtCounter.sequence()
            return counts

        with parallel:
            self.root.dds_866.sw.on()
            counts = self.PmtCounter.sequence()
        return counts

    @reimplement
    def exp_datasets(self, idx_scan_value, scan_value, readouts):
        background = readouts[0]
        total = readouts[1]
        diff = total - background

        results = (total, background, diff)
        self.root.dataset.mutate_results(idx_scan_value, results)
        self.root.dataset.mutate_plot(idx_scan_value, scan_value, results)

        # Redraw current_scan applet
        self.root.dataset.set('plots.trigger', 1, which='mirror')
        self.root.dataset.set('plots.trigger', 0, which='mirror')

    @reimplement
    def exp_analyze(self):
        x = self.root.dataset.get('stats.scan_values')
        total, background, diff = np.transpose(
            self.root.dataset.get('stats.results'))

        idx_max, y_max = first_local_maximum(diff)
        target = y_max*.33
        idx_cool = np.argwhere(diff >= target)[0][0]
        new_397_cool = x[idx_cool]
        new_397_readout = x[idx_max]

        self.logger.info(f'New 397 Atts: Cooling {new_397_cool} and '
                         f'Readout {new_397_readout}')

        # Update parameter value in parameter database
        self.pm.db.update_single_parameter('att_397', new_397_cool,
                                           'DopplerCooling')
        self.pm.db.update_single_parameter('att_397', new_397_readout,
                                           'StateReadout')
