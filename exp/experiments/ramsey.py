from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, kernel, NumberValue, delay

from subsequences.rabi_excitation import RabiExcitation
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout
from subsequences.trap_frequencies import TrapFrequencies

import csv
import os


__author__ = 'Elia Perego, You-Wei Cheah'


class Ramsey(Scan, Experiment):
    """Ramsey phase scan with two 729 nm half-pi pulses."""

    enable_line_triggering = True

    @override
    def exp_sequences(self):
        """Register preparation, readout, and first/second Rabi pulses."""
        self.register_sequence(StateReadout(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(RabiExcitation(self, alias='FirstPulse'))
        self.register_sequence(RabiExcitation(self, alias='SecondPulse'))

    @override
    def exp_parameters(self):
        """Register phase scan and pulse/wait/transition parameters."""
        # 1->2 oscillations due to double pass. Better for fitting
        self.register_scan_parameter('phase_729', 0, '', 0., 1., 20)

        self.pm.register_parameter('pi_time',
                                   NumberValue(default=4.e-6, unit='us'))
        self.pm.register_parameter('wait_time',
                                   NumberValue(default=1000.e-6, unit='ms'))
        self.pm.register_parameter('order',
                                   NumberValue(0, type='int',
                                               precision=0, scale=1, step=1))
        self.pm.register_parameter('att_729', NumberValue(5, 'dB'))
        self.pm.register_parameter('first_pulse_freq_729_shift',
                                   NumberValue(0., ''))
        self.pm.register_parameter('second_pulse_freq_729_shift',
                                   NumberValue(0., ''))

        RabiExcitation.register_729_carrier(self.pm)
        TrapFrequencies.register_trap_sideband(self.pm)

    @override
    def exp_prepare(self):
        """Configure plot metadata and both Ramsey pulse subsequences."""
        self.x_label = 'Phase'
        self.x_units = 'turns'
        self.x_scale = 1.

        self.FirstPulse.duration = self.pi_time * 0.5
        self.FirstPulse.carrier = self.carrier
        self.FirstPulse.sideband = self.sideband
        self.FirstPulse.order = self.order
        self.FirstPulse.att_729 = self.att_729
        self.FirstPulse.freq_729_shift = self.first_pulse_freq_729_shift

        self.SecondPulse.duration = self.pi_time * 0.5
        self.SecondPulse.carrier = self.carrier
        self.SecondPulse.sideband = self.sideband
        self.SecondPulse.order = self.order
        self.SecondPulse.att_729 = self.att_729
        self.SecondPulse.freq_729_shift = self.second_pulse_freq_729_shift

    def run_before_scan(self):
        """Log resolved Ramsey and readout parameters before scanning."""
        first_pulse_vars = vars(self.FirstPulse)
        second_pulse_vars = vars(self.SecondPulse)
        optical_pumping_vars = vars(self.StatePreparation.OpticalPumping)
        rabi_excitation_vars = vars(
            self.StatePreparation.OpticalPumping.RabiExcitation)
        sp_excitation_vars = vars(self.StateReadout.SPExcitation)
        state_readout_vars = vars(self.StateReadout)

        self.logger.info("--------- PARAMETERS --------")
        self.logger.info(f"carrier {first_pulse_vars['carrier']}")
        self.logger.info(f"freq_729 {first_pulse_vars['freq_729']}")
        self.logger.info(f"carrier {second_pulse_vars['carrier']}")
        self.logger.info(f"freq_729 {second_pulse_vars['freq_729']}")
        self.logger.info(f"carrier OP {rabi_excitation_vars['carrier']}")
        self.logger.info(f"freq_729 OP {rabi_excitation_vars['freq_729']}")
        self.logger.info(f"--------- OP {optical_pumping_vars}")
        self.logger.info("--------- OP Rabi excitation "
                         f"{rabi_excitation_vars}")
        self.logger.info(f"--------- SR {state_readout_vars}")
        self.logger.info(f"--------- SR Rabi excitation {sp_excitation_vars}")
        self.logger.info("--------- ---------- --------")

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Run one Ramsey shot with the second pulse phase set by the scan value.

        Returns:
            int: PMT counts from StateReadout.
        """
        self.StatePreparation.sequence()
        self.FirstPulse.phase_729 = 0.
        self.FirstPulse.sequence()

        delay(self.wait_time)

        self.SecondPulse.phase_729 = scan_value
        self.SecondPulse.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)

    def run_after_scan(self):
        """Append Ramsey scan data to a CSV file in Documents."""
        # Get experiment data for analysis
        x = self.get_dataset('Ramsey.plots.x', archive=False)
        y = self.get_dataset('Ramsey.plots.y', archive=False).ravel()

        file_path = "~/Documents/"+self.start_time+"_"+self.name+".csv"
        full_path = os.path.expanduser(file_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, mode='a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["x", "y"])
            for xi, yi in zip(x, y):
                writer.writerow([xi, yi])
            writer.writerow([])  # Blank line between scans
