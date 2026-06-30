from artiq.experiment import Experiment, NumberValue
from core.analysis.fit import SinusoidFit
from core.carrier_config import Carrier
from core.experiment_interface import override
from core.scan import Scan
from datasets.experiment_model import ExperimentModel

import json
import logging
import os
import time

__author__ = 'Elia Perego, You-Wei Cheah'


class RamseyScanTime(Scan, Experiment):
    """Track Ramsey fit phase over repeated scans at fixed time intervals."""

    @override
    def exp_parameters(self):
        """Register repetition count, Ramsey pulse settings, and time interval."""
        self.register_scan_parameter('n_experiments', 0, '', 0, 1000, 1000)
        self.pm.register_parameter('pi_time',
                                   NumberValue(default=4.e-6, unit='us'))
        self.pm.register_parameter('wait_time',
                                   NumberValue(default=100.e-6, unit='ms'))
        self.pm.register_parameter('time_interval',
                                   NumberValue(default=100.e-6, unit='ms'))
        self.pm.register_parameter('att_729', NumberValue(4, 'dB'))

    @override
    def exp_prepare(self):
        """Initialize fitter, dataset model, and plot metadata."""
        self.sinusoid_fitter = SinusoidFit()
        self.root.n_dataseries = 1

        self.x_label = 'time'
        self.x_units = 'ms'
        self.x_scale = 1.e-3

        # Register dataset
        self.exp_model = ExperimentModel(self,
                                         namespace=f'{self.root.name}',
                                         mirror=True,
                                         broadcast=True,
                                         save=True,
                                         persist=True,
                                         enable_histograms=True,
                                         enable_fit=True,
                                         x_label=self.x_label,
                                         x_units=self.x_units,
                                         x_scale=self.x_scale,
                                         y_label='Population',
                                         y_units='',
                                         plot_title=f'{self.root.name}')
        self.register_dataset(self.exp_model)

    def initialize_exp_params_dict(self):
        """
        Collect registered shared sequence parameters for scheduled Ramsey runs.

        Returns:
            dict: Parameter arguments copied from the parameter database cache.
        """
        param_dict = {}
        for k, v in self.pm.db._registered_params.items():
            if k.startswith(('DC_', 'SR_', 'SP_', 'IS_', 'TF_', 'OP_')):
                param_dict[k] = v
        return param_dict

    def run(self):
        """Schedule Ramsey scans, fit each fringe, and store phase versus time."""
        # Sequence details
        _file = 'experiments/ramsey.py'
        _class_name = 'Ramsey'
        _sequence_prefix = self.pm.db.get_sequence_prefix(_class_name)

        # Create experiment ID
        expid = dict(
            file=_file,
            class_name=_class_name,
            log_level=logging.WARNING
        )

        for idx in self.n_experiments:
            params_dict = self.initialize_exp_params_dict()
            expid['arguments'] = params_dict
            expid['arguments'].update({
                f'{_sequence_prefix}_{k}': v
                for k, v in {
                    'pi_time': self.pi_time,
                    'wait_time': self.wait_time,
                    'order': 0,
                    'att_729': self.att_729,
                    'carrier': Carrier.default_type}
            })

            # Submit experiment
            current_rid = self.scheduler.rid
            current_priority = self.scheduler.get_status().get(
                current_rid)['priority']
            rid = self.scheduler.submit(pipeline_name='main',
                                        expid=expid,
                                        priority=current_priority+1)

            # Wait until rid is done
            while rid in self.scheduler.get_status().keys():
                time.sleep(.1)
                self.scheduler.pause()

            # Get experiment data for analysis
            x = self.get_dataset('Ramsey.stats.scan_values', archive=False)
            y = self.get_dataset('Ramsey.stats.results', archive=False).ravel()

            # Fit data to lorentian
            try:
                amplitude = self.sinusoid_fitter.fit(x, y)['phase']
                self._call_exp_datasets_rpc(
                    idx, idx*self.time_interval, amplitude)

            except Exception as e:
                self.logger.warning(f'Unexpected error during sin fit: {e}')
                return 0

            # Wait
            time.sleep(self.time_interval)

    def exp_datasets(self, idx_scan_value, scan_value, result):
        """Mutate the dataset and append one result to the JSON-lines output."""
        self.root.dataset.mutate_results(int(idx_scan_value), result)

        file_path = os.path.expanduser('~/Documents/RST.json')
        with open(file_path, 'a') as f:
            f.write(json.dumps({'x': scan_value, 'y': result}) + '\n')
