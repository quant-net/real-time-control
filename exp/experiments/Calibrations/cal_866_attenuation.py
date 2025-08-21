from core.experiment_interface import ExperimentInterface, override
from core.scan import Scan
from artiq.experiment import Experiment, kernel, delay
from artiq.language.units import ms, us
from subsequences.state_readout import StateReadout

import numpy as np

__author__ = 'Elia Perego, You-Wei Cheah'


class Cal866AttenuationSinglePoint(ExperimentInterface):

    enable_mutating = False

    @override
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @override
    def exp_prepare(self):
        self.StateReadout.readout_mode = 'pmt_total_counts'
        self.StateReadout.readout_duration = 100*ms
        self.StateReadout.exp_per_point = 1
        self.photon_counts = 0

    @kernel
    def sequence(self):
        self.photon_counts = self.StateReadout.sequence(0, 0, 0)


class Cal866AttenuationSinglePointNoRepumpers(ExperimentInterface):

    enable_mutating = False

    @override
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @override
    def exp_prepare(self):
        self.StateReadout.readout_mode = 'pmt_total_counts'
        self.StateReadout.readout_duration = 100*ms
        self.StateReadout.exp_per_point = 1
        self.photon_counts = 0

    @kernel
    def sequence(self):
        duration = self.StateReadout.SPExcitation.duration
        add_repump_duration = self.StateReadout.SPExcitation.additional_repump_duration
        self.StateReadout.SPExcitation.duration = 0.
        self.StateReadout.SPExcitation.additional_repump_duration = 0.
        self.photon_counts = self.StateReadout.sequence(0, 0, 0)
        self.StateReadout.SPExcitation.duration = duration
        self.StateReadout.SPExcitation.additional_repump_duration = add_repump_duration


class Cal866Att(Scan, Experiment):

    @override
    def exp_sequences(self):
        self.register_sequence(Cal866AttenuationSinglePoint(self))
        self.register_sequence(Cal866AttenuationSinglePointNoRepumpers(self))

    @override
    def exp_parameters(self):
        self.register_scan_parameter('att_866', 0, 'dB', 30, 10, 40)

    @override
    def exp_prepare(self):
        self.x_label = '866 Attenuation'
        self.x_units = 'dB'
        self.x_scale = 1

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.Cal866AttenuationSinglePoint.StateReadout.SPExcitation.att_866 = scan_value

        self.Cal866AttenuationSinglePoint.sequence()
        delay(100*us)
        self.Cal866AttenuationSinglePointNoRepumpers.sequence()

        result = (self.Cal866AttenuationSinglePoint.photon_counts
                  - self.Cal866AttenuationSinglePointNoRepumpers.photon_counts)

        return result

    @override
    def exp_analyze(self):
        x, y = self.results()
        max_idx = np.where(y == max(y))[0][0]

        self.logger.info(f'New 866 power is {x[max_idx]}')

        for module in ('DopplerCooling', 'SinglePhotonGeneration', 'StateReadout'):
            self.pm.db.update_single_parameter('att_866', x[max_idx], module)
