from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel
from subsequences.state_readout import StateReadout


class CalDopplerCoolingFreq(Scan, Experiment):

    enable_ion_storage = True

    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('doppler_cooling_frequency', 0, 'MHz',
                                     170.e6, 220.e6, 30)

    @reimplement
    def exp_prepare(self):
        self.x_label = 'Doppler Cooling Frequency'
        self.x_units = 'MHz'
        self.x_scale = 1.e6

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.StateReadout.SPExcitation.freq_397 = scan_value

        counts = self.StateReadout.sequence(idx_scan_value,
                                            scan_value,
                                            idx_shot)
        return counts
