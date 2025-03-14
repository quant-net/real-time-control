from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel, NumberValue, delay, now_mu
from experiments.spectrum import Spectrum
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout
# from subsequences.rabi_excitation import RabiExcitation
from subsequences.trap_frequencies import TrapFrequencies
from subsequences.turn_off_all import TurnOffAll
from artiq.language.units import * 
import numpy as np
import logging

_log = logging.Logger('CalCalibAllLines')

class CalCalibAllLines(Scan, Experiment): 

    n_x_values = np.int32(10000)

    @reimplement
    def exp_sequences(self):
        self.register_sequence(Spectrum(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('carrier_detuning', 0, 'kHz', 
                                     -15.e3, 15.e3, 31)
        
        self.pm.register_parameter('order', NumberValue(0, type='int', precision=0, 
                                                        scale=1, step=1))
        self.pm.register_parameter('duration', NumberValue(default=5e-6, unit='us'))
        self.pm.register_parameter('att_729', NumberValue(0, 'dB'))   
        # # self.pm.db.save_registered_parameters(self)
        
        # # RabiExcitation.register_729_carrier(self.pm)
        # TrapFrequencies.register_trap_sideband(self.pm)

        self.enable_ion_storage = False
        self.enable_turn_off_all = False 

    @reimplement
    def exp_prepare(self):
        self.x_label = 'Frequency detuning' 
        self.x_units = 'kHz' 
        self.x_scale = 1.e3

        # self.RabiExcitation.duration = self.duration
        # self.RabiExcitation.carrier = self.carrier
        # self.RabiExcitation.sideband = self.sideband
        # self.RabiExcitation.order = self.order 
        # self.RabiExcitation.att_729 = self.att_729

        # EP Add here manual freq correction
        # self.freq_729 = self.RabiExcitation.calc_frequency()
        # print('calculated frequency: ', self.freq_729) 

    @kernel 
    def sequence(self, idx_scan_value, scan_value, idx_shot): 
        # self.RabiExcitation.freq_729 = self.freq_729 + scan_value


        # YWC: Test to see if multiple spectrums can be executed here, seems to work?
        d1 = self.Spectrum.sequence(idx_scan_value, scan_value, idx_shot)
        count = 0
        # _log.info(d1)

        delay(3*us)
        # TODO: 
        # Add logic to evaluate frequency population plot.
        #   1. Check if data points above threshold
        #   2. If points present, get highest population frequency
        #   3. Run 2nd scan until we have 2 data points for highest population frequency
        #   4. Do fitting same as drift tracker plot
        #   5. Extrapolate

        while count < 5:
            count += 1
            # _log.info(count)
            # delay(1*us)
            d2 = self.Spectrum.sequence(idx_scan_value, scan_value, idx_shot)
            delay(1*us)
            # _log.info(d2)
        return d1
        
        
