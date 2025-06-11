from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, kernel
from subsequences.rabi_excitation import RabiExcitation
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout

import numpy as np

__author__ = 'Elia Perego, You-Wei Cheah'


class Cal397FrequencyRabi(Scan, Experiment):
    # enable_line_triggering = True

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StatePreparation(self))
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('freq_397', 0, 'MHz',
                                     150.e6, 210.e6, 40)
        self.pm.register_parameter('att_729', NumberValue(4., 'dB'))
        self.pm.register_parameter('duration', NumberValue(20.e-6, 'us'))

    @reimplement
    def exp_prepare(self):
        self.x_label = 'Frequency'
        self.x_units = 'MHz'
        self.x_scale = 1.e6

        self.StatePreparation.optical_pumping_enabled = True
        self.StatePreparation.axial_cooling_enabled = False

        self.RabiExcitation.carrier = 'S-1/2D-1/2'
        self.RabiExcitation.sideband = ''
        self.RabiExcitation.order = 0
        self.RabiExcitation.att_729 = self.att_729
        self.RabiExcitation.duration = self.duration

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.StatePreparation.DopplerCooling.SPExcitation.freq_397 = scan_value
        self.StatePreparation.sequence()
        self.RabiExcitation.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)

    @reimplement
    def exp_analyze(self):
        x, y = self.results()
        idx = np.argmax(y)
        new_397_freq = x[idx]
        self.logger.info(f'New 397 frequency {new_397_freq}')

        # Update parameter value in parameter database
        for sequence in ('DopplerCooling', 'StateReadout', 'CAl397Att'):
            self.pm.db.update_single_parameter('freq_397',
                                               new_397_freq, sequence)
