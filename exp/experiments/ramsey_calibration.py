from artiq.experiment import Experiment, NumberValue, rpc
from core.carrier_config import Carrier
from core.experiment_interface import override
from core.scan import Scan
from datasets.experiment_model import ExperimentModel
from datetime import datetime

import csv
import logging
import time
import os


# Complex experiment that runs a Ramsey sequence with a wait time scan,
# and then runs a spectrum scan for each wait time value.
# The results are saved in a dataset and also exported to CSV files.
__author__ = 'Elia Perego, You-Wei Cheah'


class RamseyCalibration(Scan, Experiment):
    """Orchestrate repeated Ramsey and spectrum calibration runs."""

    @override
    def exp_parameters(self):
        """Register scheduling, pulse, wait-time, attenuation, and detuning parameters."""
        self.register_scan_parameter('n_experiments', 0, '', 0, 1000, 1000)
        self.pm.register_parameter('pi_time',
                                   NumberValue(default=4.e-6, unit='us'))
        self.pm.register_parameter('wait_time',
                                   NumberValue(default=100.e-6, unit='ms'))
        self.pm.register_parameter('schedule_time',
                                   NumberValue(default=1., unit='s'))
        self.pm.register_parameter('att_729', NumberValue(4, 'dB'))
        self.pm.register_parameter('detuning', NumberValue(1.e3, 'kHz'))

    @override
    def exp_prepare(self):
        """Create the calibration dataset and output naming metadata."""
        self.save_directory = '~/Documents'
        self.x_label = 'time'
        self.x_units = 'ms'
        self.x_scale = 1.e-3

        now = datetime.now()
        # Format start time as 'hhmm'
        self.start_time = now.strftime('%H%M')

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

        self.root.n_x_values = 1000
        self.register_dataset(self.exp_model)

    def initialize_exp_params_dict(self):
        """
        Collect registered shared sequence parameters for scheduled child experiments.

        Returns:
            dict: Parameter arguments copied from the parameter database cache.
        """
        param_dict = {}
        for k, v in self.pm.db._registered_params.items():
            if k.startswith(('DC_', 'SR_', 'SP_', 'IS_', 'TF_', 'OP_')):
                param_dict[k] = v
        return param_dict

    def run(self):
        """
        Schedule Ramsey and spectrum experiments and save calibration outputs."""
        # Sequence details
        _ramsey_exp_file = 'experiments/ramsey.py'
        _ramsey_class_name = 'Ramsey'
        _ramsey_sequence_prefix = self.pm.db.get_sequence_prefix(
            _ramsey_class_name)

        _spectrum_exp_file = 'experiments/spectrum.py'
        _spectrum_class_name = 'Spectrum'
        _spectrum_sequence_prefix = self.pm.db.get_sequence_prefix(
            _spectrum_class_name)

        # Create experiment ID
        expid = dict(
            file=_ramsey_exp_file,
            class_name=_ramsey_class_name,
            log_level=logging.WARNING
        )

        params_dict = self.initialize_exp_params_dict()
        expid['arguments'] = params_dict
        expid['arguments'].update({
            f'{_ramsey_sequence_prefix}_{k}': v
            for k, v in {
                    'pi_time': self.pi_time,
                    'wait_time': self.wait_time,
                    'order': 0,
                    'att_729': self.att_729,
                    'carrier': Carrier.default_type,
                    'phase_729': {'ty': 'NoScan',
                                  'value': 0.,
                                  'repetitions': 1}
            }})

        # Create experiment ID
        expid2 = dict(
            file=_spectrum_exp_file,
            class_name=_spectrum_class_name,
            log_level=logging.WARNING
        )

        for i in self.n_experiments:
            for pulse in ('first', 'second'):
                expid['arguments']. update({
                    f'{_ramsey_sequence_prefix}_{pulse}_pulse_freq_729_shift':
                    self.detuning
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
                y = self.get_dataset(
                    'Ramsey.stats.results', archive=False).ravel()[0]
                setattr(self, f'y_{pulse}', y)

            delta_pop = self.y_second - self.y_first
            self.save_dataset(i, i*self.schedule_time, delta_pop)

            # Add Spectrum
            for line in ('1', '2'):
                params_dict = self.initialize_exp_params_dict()
                expid2['arguments'] = params_dict
                expid2['arguments'].update({
                    f'{_spectrum_sequence_prefix}_{k}': v
                    for k, v in {
                            'detuning': {
                                'ty': 'RangeScan',
                                'start': -15.e3,
                                'stop': 15.e3,
                                'npoints': 30},
                            'carrier': Carrier.default_type if line == '1'
                            else 'S-1/2D-5/2',
                            'duration': 150.e-6 if line == '1' else 250.e-6,
                            'att_729': 26. if line == '1' else 25.,
                            'order': 0}
                })

                # Submit experiment
                current_rid = self.scheduler.rid
                current_priority = self.scheduler.get_status().get(
                    current_rid)['priority']
                rid = self.scheduler.submit(
                    pipeline_name='main',
                    expid=expid2, priority=current_priority+1)

                # Wait until rid is done
                while rid in self.scheduler.get_status().keys():
                    time.sleep(.1)
                    self.scheduler.pause()

                # Get experiment data for analysis
                x = self.get_dataset('Spectrum.plots.x', archive=False)
                y = self.get_dataset('Spectrum.plots.y', archive=False).ravel()

                self.save_spectrum_dataset(line, rid, x, y)

            time.sleep(self.schedule_time)

    @rpc(flags={'async'})
    def save_dataset(self, idx_scan_value, scan_value, result):
        """Append one Ramsey calibration result to the main CSV file."""
        file_name = f'{self.start_time}_{self._name}.csv'

        file_path = os.path.join(self.save_directory, file_name)
        full_path = os.path.expanduser(file_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, mode='a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([int(scan_value), result])

    @rpc(flags={'async'})
    def save_spectrum_dataset(self, line, rid, x, y):
        """Append one scheduled spectrum result to its line-specific CSV file."""
        file_name = f'{self.start_time}_spectrum_{line}.csv'

        file_path = os.path.join(self.save_directory, file_name)
        full_path = os.path.expanduser(file_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        with open(full_path, mode='a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([f'RID: {rid}'])
            writer.writerow([x, y])
            writer.writerow([])  # Blank line between entries
