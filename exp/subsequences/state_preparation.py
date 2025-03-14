from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import BooleanValue, kernel
from artiq.language.units import *
from subsequences.optical_pumping import OpticalPumping
from subsequences.doppler_cooling import DopplerCooling
from subsequences.repump_D import RepumpD


class StatePreparation(ExperimentInterface):
    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter(
            'optical_pumping_enabled', BooleanValue(True))

    @reimplement
    def exp_sequences(self):
        self.register_sequence(OpticalPumping(self))
        self.register_sequence(DopplerCooling(self))
        self.register_sequence(RepumpD(self))

    @kernel
    def sequence(self):        
        self.RepumpD.sequence()
        # self.DopplerCooling.sequence()

        # if self.optical_pumping_enabled:
        #     self.OpticalPumping.sequence()
