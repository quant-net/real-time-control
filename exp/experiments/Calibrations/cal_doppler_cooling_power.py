from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel
from subsequences.state_readout import StateReadout


class CalDopplerCoolingPower(Scan, Experiment):

    enable_ion_storage = True

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('doppler_cooling_att', 0, 'dB',
                                     30, 10, 20)

    @reimplement
    def exp_prepare(self):
        self.x_label = 'Doppler Cooling Power'
        self.x_units = 'dB'
        self.x_scale = 1

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.StateReadout.SPExcitation.att_397 = scan_value

        counts = self.StateReadout.sequence(idx_scan_value,
                                            scan_value,
                                            idx_shot)
        return counts
