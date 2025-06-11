from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, parallel, kernel, delay
from subsequences.rabi_excitation import RabiExcitation
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout

__author__ = 'Elia Perego, You-Wei Cheah'


class CalSidebandCoolingAttenuation(Scan, Experiment):
    enable_line_triggering = True

    @reimplement
    def exp_sequences(self):
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(StateReadout(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('att_854', 0, 'dB', 10., 0, 15)
        self.pm.register_parameter('att_729', NumberValue(4., 'dB'))
        self.pm.register_parameter('duration', NumberValue(20.e-6, 'us'))

    @reimplement
    def exp_prepare(self):
        self.x_label = 'Power'
        self.x_units = 'dB'
        self.x_scale = 1.

        self.StatePreparation.optical_pumping_enabled = True
        self.StatePreparation.axial_cooling_enabled = True

        self.RabiExcitation.carrier = 'S-1/2D-1/2'
        self.RabiExcitation.sideband = 'axial'
        self.RabiExcitation.order = -1
        self.RabiExcitation.att_729 = self.att_729
        self.RabiExcitation.duration = self.duration

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.StatePreparation.SidebandCoolingAxial.att_854 = scan_value
        self.StatePreparation.sequence()
        self.RabiExcitation.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)
