from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, kernel, NumberValue
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout
from subsequences.rabi_excitation import RabiExcitation
from subsequences.trap_frequencies import TrapFrequencies

from datetime import datetime
import csv
import os


__author__ = 'Elia Perego, You-Wei Cheah'


class Spectrum(Scan, Experiment):
    """Scan 729 nm detuning around a carrier or sideband transition."""

    # enable_line_triggering = True

    @override
    def exp_sequences(self):
        """Register state preparation, Rabi excitation, and readout steps."""
        self.register_sequence(StateReadout(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(RabiExcitation(self))

    @override
    def exp_parameters(self):
        """Register detuning scan and fixed 729 nm excitation parameters."""
        self.register_scan_parameter('detuning', 0, 'kHz', -15.e3, 15.e3, 31)

        self.pm.register_parameter('order', NumberValue(0, type='int', precision=0, scale=1, step=1))
        self.pm.register_parameter('duration', NumberValue(default=500.e-6, unit='us'))
        self.pm.register_parameter('att_729', NumberValue(30., 'dB'))

        # Register parameters defined in other sequences
        RabiExcitation.register_729_carrier(self.pm)
        TrapFrequencies.register_trap_sideband(self.pm)

    @override
    def exp_prepare(self):
        """Configure plot metadata and RabiExcitation parameters."""
        # Plot setup
        self.x_label = 'Frequency detuning'
        self.x_units = 'kHz'
        self.x_scale = 1.e3

        # Assign values to Rabi Excitation
        self.RabiExcitation.duration = self.duration
        self.RabiExcitation.carrier = self.carrier
        self.RabiExcitation.sideband = self.sideband
        self.RabiExcitation.order = self.order
        self.RabiExcitation.att_729 = self.att_729

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Run one spectrum shot at the current detuning.

        Returns:
            int: PMT counts from StateReadout.
        """
        self.RabiExcitation.freq_729_shift = scan_value
        self.StatePreparation.sequence()

        self.RabiExcitation.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)

    def run_after_scan(self):
        """Write completed spectrum data to a dated CSV file."""
        # Get experiment data
        x = self.get_dataset(f'{self.name}.plots.x', archive=False)
        y = self.get_dataset(f'{self.name}.plots.y', archive=False).ravel()

        # Create base path using mmddyy format
        date_str = datetime.now().strftime('%m%d%y')
        base_path = os.path.join('~/Documents', 'data', f'{date_str}', f'{self.name}')
        full_base_dir_path = os.path.expanduser(base_path)
        os.makedirs(full_base_dir_path, exist_ok=True)  # Safe if already exists

        # Build the file path
        file_path = os.path.join(full_base_dir_path, f'{self.start_time}.csv')

        # Avoid overwriting an existing file
        if os.path.exists(file_path):
            self.logger.warning(f'File already exists, skipping write: {file_path}')
            return

        # Write data
        with open(file_path, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['x', 'y'])
            for xi, yi in zip(x, y):
                writer.writerow([xi, yi])
            writer.writerow([])  # Blank line between scans
