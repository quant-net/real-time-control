from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.language.units import *
from artiq.experiment import Experiment, kernel
from subsequences.ion_storage import IonStorage
from subsequences.state_readout import StateReadout
from subsequences.turn_off_all import TurnOffAll


class CalDopplerCoolingPower(Scan, Experiment):
    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))
        self.register_sequence(TurnOffAll(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('doppler_cooling_att', 0, 'dB',
                                     30, 10, 20)

    @reimplement
    def exp_prepare(self):
        self.x_label = 'Doppler Cooling Power'
        self.x_units = 'dB'
        self.x_scale = 1

    @reimplement
    def analyze(self):
        att_397s = self.StateReadout._dataset.get('plots.x')
        total_counts = [n[0] for n in self.StateReadout._dataset.get('plots.y')]
        max_value = max(total_counts)
        max_index = total_counts.index(max_value)
        max_att_397 = att_397s[max_index]
        print('Max frequency', max_att_397)
        self.pm.db.update_single_parameter(
            'att_397', max_att_397 / 3, IonStorage(self))

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.StateReadout.SPExcitation.att_397 = scan_value
        counts = self.StateReadout.sequence(idx_scan_value,
                                            scan_value, idx_shot)
        return counts
