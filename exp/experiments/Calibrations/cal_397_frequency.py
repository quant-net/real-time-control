from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel
from subsequences.state_readout import StateReadout
from artiq.language.units import ms

__author__ = 'Elia Perego, You-Wei Cheah'


class Cal397Freq(Scan, Experiment):

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('freq_397', 0, 'MHz',
                                     150.e6, 210.e6, 40)

    @reimplement
    def exp_prepare(self):
        self.x_label = '397 Frequency'
        self.x_units = 'MHz'
        self.x_scale = 1.e6

        # Override parameters
        self.StateReadout.readout_mode = 'pmt_total_counts'
        self.StateReadout.readout_duration = 100.0*ms
        self.StateReadout.exp_per_point = 1
        self.StateReadout.att_397 = 23.

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.StateReadout.SPExcitation.freq_397 = scan_value
        counts = self.StateReadout.sequence(idx_scan_value,
                                            scan_value,
                                            idx_shot)
        return counts

    @reimplement
    def exp_analyze(self):
        x, y = self.results()
        idx = 0
        target = (max(y)-y[0])*.5
        while idx < len(y) and y[idx]-y[0] < target:
            idx += 1

        new_397_freq = x[idx]
        self.logger.info(f'New 397 frequency {new_397_freq}')

        # Update parameter value in parameter database
        for sequence in ('DopplerCooling', 'StateReadout', 'CAl397Att'):
            self.pm.db.update_single_parameter('freq_397',
                                               new_397_freq, sequence)
