from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel, NumberValue, delay, now_mu
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout
from subsequences.rabi_excitation import RabiExcitation
from subsequences.trap_frequencies import TrapFrequencies
from subsequences.turn_off_all import TurnOffAll
from artiq.language.units import * 


class RabiFlopping(Scan, Experiment): 
    @reimplement
    def exp_sequences(self):
        self.register_sequence(StateReadout(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(TurnOffAll(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('duration', 0, 'us', 
                                    0., 300.e-6, 901)
        
        self.pm.register_parameter('order', NumberValue(0, type='int', precision=0, 
                                                        scale=1, step=1))
        self.pm.register_parameter('att_729', NumberValue(0, 'dB'))
        #self.pm.db.save_registered_parameters(self)
        
        RabiExcitation.register_729_carrier(self.pm)
        TrapFrequencies.register_trap_sideband(self.pm)

    @reimplement
    def exp_prepare(self):
        self.x_label = 'Time' 
        self.x_units = 'us' 
        self.x_scale = 1.e-6

        self.RabiExcitation.freq_729 = self.RabiExcitation.calc_frequency()
        self.RabiExcitation.carrier = self.carrier
        self.RabiExcitation.sideband = self.sideband
        self.RabiExcitation.order = self.order 
        self.RabiExcitation.att_729 = self.att_729

    @reimplement
    def exp_analyze(self):
        print('here')

    @kernel 
    def sequence(self, idx_scan_value, scan_value, idx_shot): 
        self.RabiExcitation.duration = scan_value

        self.TurnOffAll.sequence()
        self.StatePreparation.sequence()
        self.RabiExcitation.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)    