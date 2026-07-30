from artiq.experiment import Experiment, NumberValue
from core.analysis.fit import SinusoidFit
from core.carrier_config import Carrier
from core.experiment_interface import override
from core.scan import Scan
from datasets.experiment_model import ExperimentModel

import logging
import time

__author__ = 'Elia Perego, You-Wei Cheah'


class RamseyScanWaitTime(Scan, Experiment):
    """Schedule Ramsey scans while sweeping the Ramsey wait time."""

    enable_line_triggering = True

    @override
    def exp_parameters(self):
        """Register wait-time scan and fixed Ramsey pulse parameters."""
        self.register_scan_parameter('wait_time',
                                     0, 'ms', 0, 100.e-3, 100)
        self.pm.register_parameter('pi_time',
                                   NumberValue(default=4.e-6, unit='us'))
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
        """Schedule one Ramsey scan for each wait time and fit the resulting fringe."""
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

        params_dict = self.initialize_exp_params_dict()
        expid['arguments'] = params_dict
        expid['arguments'].update({
            f'{_sequence_prefix}_{k}': v
            for k, v in {
                'pi_time': self.pi_time,
                'order': 0,
                'att_729': self.att_729,
                'carrier': Carrier.default_type}
        })

        # Turn scan into scan value
        for wt in self.wait_time:
            expid['arguments'].update({
                f'{_sequence_prefix}_wait_time': wt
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

            # Fit data
            try:
                amplitude = self.sinusoid_fitter.fit(x, y)['phase']
                self.logger.info(f'Fitted amplitude: {amplitude}')

            except Exception as e:
                self.logger.warning(f'Unexpected error during sin fit: {e}')
                return 0
