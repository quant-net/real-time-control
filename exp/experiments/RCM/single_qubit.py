from core.carrier_config import Carrier
from core.experiment_interface import ExperimentInterface, override
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, kernel, delay
from artiq.language.units import ns
from artiq.coredevice.ad9910 import PHASE_MODE_CONTINUOUS

from datetime import datetime
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout
from subsequences.rabi_excitation import RabiExcitation

import csv
import os

__author__ = 'Elia Perego, You-Wei Cheah'


class RX(RabiExcitation):
    """Parameterized single-qubit X/Y rotation implemented with the 729 nm DDS."""

    @override
    def exp_prepare(self):
        """Translate tomography pulse parameters into RabiExcitation settings."""
        # EP Remember to define duration and power when instanciating
        self.carrier = Carrier.default_type
        self.sideband = ''
        self.order = 0
        self.freq_729_shift = 0.
        self.phase_729 = self.phase
        self.att_729 = self.power * self.power_factor
        self.duration = self.pi_time * self.pi_time_factor

    @kernel
    def sequence(self):
        """Pulse the 729 nm DDS for the configured rotation."""
        self.root.dds_729.set(self.freq_729 + (.5*self.freq_729_shift),
                              phase=self.phase_729,
                              phase_mode=PHASE_MODE_CONTINUOUS)
        delay(500 * ns)

        self.root.dds_729.set_att(self.att_729)
        self.root.dds_729.sw.pulse(self.duration)


class ID(ExperimentInterface):
    """Idle gate implemented as a timeline delay."""

    @override
    def exp_parameters(self):
        """Register the idle duration parameter."""
        self.pm.register_parameter('duration', 0.)

    @override
    def exp_prepare(self):
        """Calculate idle duration from tomography timing factors."""
        self.duration = self.pi_time * self.pi_time_factor

    @kernel
    def sequence(self):
        """Delay for the configured idle-gate duration."""
        delay(self.duration)


class SingleTomographyCircuit(ExperimentInterface):
    """Three-phase tomography circuit built from RX and ID subsequences."""

    def initialize_experiment(self, *args, **kwargs):
        """Store circuit templates and phase names before build()."""
        self.id_map = []
        self.rx_map = []

        self.circuit = kwargs.get('circuit')
        self.phases = kwargs.get('phases')

    @override
    def exp_sequences(self):
        """Register RX and ID implementations for each circuit phase."""
        for idx, phase in enumerate(self.phases):
            phase_sequence = self.circuit[phase]
            if phase_sequence['ty'] in ['RX', 'RY', 'RXby2', 'RYby2']:
                self.rx_map.append(idx)
            elif phase_sequence['ty'] == 'ID':
                self.id_map.append(idx)
            self.register_sequence(RX(self, alias=f'{phase}_rx'))
            self.register_sequence(ID(self, alias=f'{phase}_id'))

    @override
    def exp_prepare(self):
        """Copy circuit parameters onto each phase's RX or ID subsequence."""
        for _, phase in enumerate(self.phases):
            phase_sequence = self.circuit[phase]
            for k in ['pi_time', 'pi_time_factor',
                      'power', 'power_factor', 'phase']:

                phase_name = f'{phase}_rx'

                # Default needs to be set for RX values
                setattr(getattr(self, phase_name), k,
                        phase_sequence.get(k, 0.))

                phase_name = f'{phase}_id'
                if k in phase_sequence:
                    setattr(getattr(self, phase_name), k,
                            phase_sequence.get(k, 0.))

    @kernel
    def sequence(self):
        """Execute pre, gate, and post phases for this tomography circuit."""
        # Pre
        if 0 in self.id_map:
            self.pre_id.sequence()
        else:
            self.pre_rx.sequence()

        # Gate
        if 1 in self.id_map:
            self.gate_id.sequence()
        else:
            self.gate_rx.sequence()

        # Post
        if 2 in self.id_map:
            self.post_id.sequence()
        else:
            self.post_rx.sequence()


TEMPLATES = {
    'ID':   {'ty': 'ID',
             'pi_time': 0.,
             'pi_time_factor': 1.},

    'RX':   {'ty': 'RX',
             'pi_time': 0.,
             'pi_time_factor': 1.,
             'power': 30.,
             'power_factor': 1.0,
             'phase': 0.},

    'RY':   {'ty': 'RX',
             'pi_time': 0.,
             'pi_time_factor': 1.,
             'power': 30.,
             'phase': 0.125},

    'RXby2':   {'ty': 'RX',
                'pi_time': 0.,
                'pi_time_factor': 0.5,
                'power': 30.,
                'phase': 0.},

    'RYby2':   {'ty': 'RX',
                'pi_time': 0.,
                'pi_time_factor': 0.5,
                'power': 30.,
                'phase': 0.125}
}

TOMOGRAPHY = [
    ['ID', 'ID'],
    ['ID', 'RYby2'],
    ['ID', 'RXby2'],

    ['RYby2', 'ID'],
    ['RYby2', 'RYby2'],
    ['RYby2', 'RXby2'],

    ['RX', 'ID'],
    ['RX', 'RYby2'],
    ['RX', 'RXby2'],

    ['RXby2', 'ID'],
    ['RXby2', 'RYby2'],
    ['RXby2', 'RXby2'],
]


GATES = ['RX', 'ID']


class Tomography(Scan, Experiment):
    """Scan over generated single-qubit tomography circuits."""

    enable_line_triggering = True

    circuits = []
    _tomography_sequences = []
    phases = tuple(('pre', 'gate', 'post'))

    @override
    def exp_parameters(self):
        """Register the circuit index scan and shared pulse parameters."""
        self.register_scan_parameter('circuits_number', 0, '',  0, 23, 24)
        self.pm.register_parameter('pi_time', NumberValue(6.9e-6, 'us'))
        self.pm.register_parameter('att_729', NumberValue(4., 'dB'))

    @override
    def exp_sequences(self):
        """Build tomography circuit templates and register their subsequences."""
        self.register_sequence(StateReadout(self))
        self.register_sequence(StatePreparation(self))

        for pre_ty, post_ty in TOMOGRAPHY:
            for gate_ty in GATES:
                circuit = {
                    'pre':  TEMPLATES[pre_ty].copy(),
                    'gate': TEMPLATES[gate_ty].copy(),
                    'post': TEMPLATES[post_ty].copy()
                }
                self.circuits.append(circuit)
        # for pre_ty, post_ty in TOMOGRAPHY:

        #     for gate_ty in GATES:
        #         circuit = {phase: TEMPLATES[f'{phase}_ty'].copy()
        #                    for phase in self.phases}
        #         self.circuits.append(circuit)

        for idx, circuit in enumerate(self.circuits):
            name = f'Circuit{idx}'
            seq = SingleTomographyCircuit(self, alias=name, circuit=circuit,
                                          phases=self.phases)
            self.register_sequence(seq)
            self._tomography_sequences.append(seq)

    def update_all_params_of(self, circuit_phase, param_name, value):
        """Update one parameter across every circuit containing that phase key."""
        for circuit in self.circuits:
            if param_name in circuit[circuit_phase]:
                circuit[circuit_phase][param_name] = value

    @override
    def exp_prepare(self):
        """Configure plot metadata and propagate shared pulse values to circuits."""
        self.x_label = 'Circuits'
        self.x_units = ''
        self.x_scale = 1.

        for phase in self.phases:
            print(phase)
            self.update_all_params_of(phase, 'pi_time', self.pi_time)
            self.update_all_params_of(phase, 'power', self.att_729)

    def run_before_scan(self):
        """Log resolved tomography circuit parameters before the scan begins."""

        for i in range(24):
            circuit_name = f'Circuit{i}'
            circuit_reference = vars(vars(self)[circuit_name])

            for phase in self.phases:
                sequence_name = getattr(self, circuit_name)
                phase_type = circuit_reference['circuit'][phase]['ty']
                if phase_type == 'ID':
                    sequence_reference = getattr(sequence_name, f'{phase}_id')
                    print(f'\t {phase} - ID duration '
                          f'{sequence_reference.duration}')
                elif phase_type == 'RX':
                    sequence_reference = getattr(sequence_name, f'{phase}_rx')
                    print(f'\t {phase} - RX duration '
                          f'{sequence_reference.duration}, '
                          f'att_729 {sequence_reference.att_729}, '
                          f'phase {sequence_reference.phase}')

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Run state preparation, one tomography circuit, and state readout.

        Returns:
            int: PMT counts from StateReadout.
        """

        if idx_shot == 0:
            self.core.break_realtime()
        self.StatePreparation.sequence()
        self._tomography_sequences[idx_scan_value].sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)

    def run_after_scan(self):
        """Save tomography scan data to a dated CSV file."""

        # Get experiment data
        x = self.get_dataset(f'{self.name}.plots.x', archive=False)
        y = self.get_dataset(f'{self.name}.plots.y', archive=False).ravel()

        # Create base path using mmddyy format
        date_str = datetime.now().strftime('%m%d%y')
        dir_path = f'~/Documents/data/{date_str}/{self.name}'
        base_dir = os.path.expanduser(dir_path)
        os.makedirs(base_dir, exist_ok=True)

        # Build the file path
        file_path = os.path.join(base_dir, f'{self.start_time}.csv')

        # Avoid overwriting an existing file
        if os.path.exists(file_path):
            self.logger.warning('File already exists, '
                                f'skipping write: {file_path}')
            return

        # Write data
        with open(file_path, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['x', 'y'])
            for xi, yi in zip(x, y):
                writer.writerow([xi, yi])
            writer.writerow([])  # Blank line between scans
