from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel
from subsequences.state_readout import StateReadout
from subsequences.turn_off_all import TurnOffAll
from artiq.language.units import *


class Cal866Power(Scan, Experiment):

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))
        self.register_sequence(TurnOffAll(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('866_att', 0, 'dB',
                                     30, 10, 20)

    @reimplement
    def exp_prepare(self):
        self.x_label = '866 Attenuation'
        self.x_units = 'dB'
        self.x_scale = 1

    @reimplement
    def analyze(self):
        att_866s = self.StateReadout._dataset.get('plots.x')
        total_counts = [n[0] for n in self.StateReadout._dataset.get('plots.y')]
        max_value = max(total_counts)
        max_index = total_counts.index(max_value)
        max_att_866 = att_866s[max_index]
        self.pm.db.update_single_parameter(
            'att_866', max_att_866, IonStorage(self))

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.StateReadout.SPExcitation.att_866 = scan_value
        counts = self.StateReadout.sequence(idx_scan_value,
                                            scan_value, idx_shot)
        return counts
