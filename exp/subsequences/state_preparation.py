from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import BooleanValue, NumberValue, kernel
from subsequences.optical_pumping import OpticalPumping
from subsequences.doppler_cooling import DopplerCooling
from subsequences.sideband_cooling import SidebandCooling
from subsequences.repump_D import RepumpD

__author__ = 'Elia Perego, You-Wei Cheah'


class StatePreparation(ExperimentInterface):
    """
    Composite state-preparation subsequence.

    StatePreparation runs D-state repumping and Doppler cooling every time, then
    conditionally applies optical pumping and repeated axial sideband cooling
    according to the enabled flags.
    """

    @override
    def exp_sequences(self):
        """Register repump, cooling, optical-pumping, and sideband-cooling steps."""
        self.register_sequence(RepumpD(self))
        self.register_sequence(DopplerCooling(self))
        self.register_sequence(OpticalPumping(self))
        self.register_sequence(
            SidebandCooling(self, alias='SidebandCoolingAxial'))
        self.register_sequence(
            SidebandCooling(self, alias='SidebandCoolingRadialOne'))
        self.register_sequence(
            SidebandCooling(self, alias='SidebandCoolingRadialTwo'))

    @override
    def exp_parameters(self):
        """Register preparation mode flags and repump DDS parameters."""
        self.pm.register_parameter('optical_pumping_enabled',
                                   BooleanValue(False))
        self.pm.register_parameter('axial_cooling_enabled',
                                   BooleanValue(False))
        self.pm.register_parameter('radial_1_cooling_enabled',
                                   BooleanValue(False))
        self.pm.register_parameter('radial_2_cooling_enabled',
                                   BooleanValue(False))
        self.pm.register_parameter('repump_duration',
                                   NumberValue(200.e-6, 'us'))

        self.pm.register_dds_defaults('dds_854')
        self.pm.register_dds_defaults('dds_866')

        # Experimental value:
        # Not much gain after exceeding 6 cycles
        self.n_axial_cooling_cycles = 6

    @override
    def exp_prepare(self):
        """Propagate repump parameters and assign sideband labels to child steps."""
        # Assign values to not-scannable parameters
        self.RepumpD.duration_854 = self.repump_duration
        self.RepumpD.duration_866 = self.repump_duration

        self.RepumpD.att_854 = self.att_854
        self.RepumpD.freq_854 = self.freq_854

        self.RepumpD.att_866 = self.att_866
        self.RepumpD.freq_866 = self.freq_866

        self.SidebandCoolingAxial.sideband = 'axial'
        self.SidebandCoolingRadialOne.sideband = 'radial_1'
        self.SidebandCoolingRadialTwo.sideband = 'radial_2'

    @kernel
    def sequence(self):
        """Run the configured state-preparation sequence on the core device."""
        self.RepumpD.sequence()
        self.DopplerCooling.sequence()

        if self.optical_pumping_enabled:
            self.OpticalPumping.sequence()

        if self.axial_cooling_enabled:
            for n in range(self.n_axial_cooling_cycles):
                self.SidebandCoolingAxial.sequence()

                self.OpticalPumping.duration = 200.e-6
                self.OpticalPumping.sequence()
