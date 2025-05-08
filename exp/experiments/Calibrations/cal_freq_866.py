from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel
from subsequences.doppler_cooling import DopplerCooling
from subsequences.ion_storage import IonStorage
from subsequences.state_readout import StateReadout
from subsequences.turn_off_all import TurnOffAll


class Cal866Freq(Scan, Experiment):

    enable_ion_storage = True

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('866_frequency', 0, 'MHz',
                                     170.e6, 220.e6, 30)

    @reimplement
    def exp_prepare(self):
        self.x_label = '866 Frequency'
        self.x_units = 'MHz'
        self.x_scale = 1.e6

    @reimplement
    def analyze(self):
        freq_866s = self.StateReadout._dataset.get('plots.x')
        total_counts = [n[0] for n in self.StateReadout._dataset.get('plots.y')]
        max_value = max(total_counts)
        max_index = total_counts.index(max_value)
        max_freq_866 = freq_866s[max_index]
        print('Max frequency', max_freq_866)
        self.pm.db.update_single_parameter(
            'freq_866', max_freq_866*MHz, IonStorage(self))
        self.pm.db.update_single_parameter(
            'freq_866', max_freq_866*MHz, DopplerCooling(self))

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.StateReadout.SPExcitation.freq_866 = scan_value
        counts = self.StateReadout.sequence(idx_scan_value,
                                            scan_value, idx_shot)
        return counts
