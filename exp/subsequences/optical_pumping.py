from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import NumberValue, parallel, kernel
from subsequences.rabi_excitation import RabiExcitation
from subsequences.trap_frequencies import TrapFrequencies
from subsequences.repump_D import RepumpD

__author__ = 'Elia Perego, You-Wei Cheah'


class OpticalPumping(ExperimentInterface):
    """
    Optical pumping subsequence using 729 nm excitation and D-state repumping.

    The sequence drives a configured 729 nm transition while simultaneously
    applying 854/866 nm repump light to move population out of the D manifolds.
    """

    @override
    def exp_parameters(self):
        """
        Register optical pumping transition, timing, and DDS parameters.

        Registers the 729 nm carrier/sideband selection, the 729 nm
        attenuation, the excitation and extra repump durations, and 854/866 nm
        DDS defaults.
        """
        self.pm.register_parameter('att_729', NumberValue(0, 'dB'))
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_854')
        self.pm.register_parameter('duration',
                                   NumberValue(default=5e-6, unit='us'))
        self.pm.register_parameter('additional_repump_duration',
                                   NumberValue(default=5e-6, unit='us'))
        self.pm.register_parameter('order',
                                   NumberValue(0, type='int',
                                               precision=0, scale=1, step=1))

        RabiExcitation.register_729_carrier(self.pm)
        TrapFrequencies.register_trap_sideband(self.pm)

    @override
    def exp_sequences(self):
        """Register the 729 nm Rabi excitation and D-state repump subsequences."""
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(RepumpD(self))

    @override
    def exp_prepare(self):
        """
        Propagate registered parameters into child subsequences.

        Configures RabiExcitation with the selected transition and pulse
        settings, and configures RepumpD with the total repump duration and
        854/866 nm DDS values.
        """
        self.RabiExcitation.duration = self.duration
        self.RabiExcitation.carrier = self.carrier
        self.RabiExcitation.sideband = self.sideband
        self.RabiExcitation.order = self.order
        self.RabiExcitation.att_729 = self.att_729

        total_duration = self.duration + self.additional_repump_duration
        self.RepumpD.duration = total_duration
        self.RepumpD.freq_866 = self.freq_866
        self.RepumpD.freq_854 = self.freq_854
        self.RepumpD.att_866 = self.att_866
        self.RepumpD.att_854 = self.att_854

    @kernel
    def sequence(self):
        """Run 729 nm excitation and D-state repumping in parallel."""
        with parallel:
            self.RabiExcitation.sequence()
            self.RepumpD.sequence()
