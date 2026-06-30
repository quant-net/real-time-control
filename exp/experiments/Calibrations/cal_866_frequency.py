from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, kernel
from artiq.language.units import ms
from subsequences.doppler_cooling import DopplerCooling
from subsequences.ion_storage import IonStorage
from subsequences.state_readout import StateReadout

__author__ = 'Elia Perego, You-Wei Cheah'


class Cal866Freq(Scan, Experiment):
    """Scan the 866 nm repumper frequency and maximize readout fluorescence."""

    enable_ion_storage = True

    @override
    def exp_sequences(self):
        """Register StateReadout for fluorescence detection."""
        self.register_sequence(StateReadout(self))

    @override
    def exp_parameters(self):
        """Register the 866 nm frequency scan parameter."""
        self.register_scan_parameter('866_frequency', 0, 'MHz',
                                     170.e6, 220.e6, 30)

    @override
    def exp_prepare(self):
        """Configure plot metadata and StateReadout defaults for the scan."""
        self.x_label = '866 Frequency'
        self.x_units = 'MHz'
        self.x_scale = 1.e6

        # Override parameters
        self.StateReadout.readout_mode = 'pmt_total_counts'
        self.StateReadout.readout_duration = 100*ms
        self.StateReadout.exp_per_point = 1
        self.StateReadout.SPExcitation.att_866 = 23.

    @override
    def exp_analyze(self):
        """Find the maximum-count frequency and update storage/cooling parameters."""
        freq_866s = self.root.dataset.get('plots.x')
        total_counts = [n[0] for n in self.root.dataset.get('plots.y')]
        max_value = max(total_counts)
        max_index = total_counts.index(max_value)
        max_freq_866 = freq_866s[max_index]
        print('Max frequency', max_freq_866)
        self.pm.db.update_single_parameter(
            'freq_866', max_freq_866, IonStorage(self))
        self.pm.db.update_single_parameter(
            'freq_866', max_freq_866, DopplerCooling(self))

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Run one readout shot at the current 866 nm frequency.

        Returns:
            int: PMT counts from StateReadout.
        """
        self.StateReadout.SPExcitation.freq_866 = scan_value
        counts = self.StateReadout.sequence(idx_scan_value,
                                            scan_value, idx_shot)
        return counts
