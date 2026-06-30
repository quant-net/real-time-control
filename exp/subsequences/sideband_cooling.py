from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import NumberValue, parallel, kernel, delay
from artiq.language.units import ns
from subsequences.rabi_excitation import RabiExcitation

__author__ = 'Elia Perego, You-Wei Cheah'


class SidebandCooling(ExperimentInterface):
    """
    Sideband cooling subsequence with simultaneous 729 nm excitation and repump.

    The sequence drives the first red sideband through RabiExcitation while
    applying 854/866 nm repump light for the cooling and cleanup windows.
    """

    @override
    def exp_devices(self):
        """Register the 854 nm and 866 nm DDS channels."""
        self.dm.register_device('dds_854')
        self.dm.register_device('dds_866')

    @override
    def exp_sequences(self):
        """Register the 729 nm Rabi excitation used for sideband cooling."""
        self.register_sequence(RabiExcitation(self))

    @override
    def exp_parameters(self):
        """Register sideband cooling pulse, power, and DDS parameters."""
        self.pm.register_parameter('sideband', 'axial')
        self.pm.register_parameter('att_729',
                                   NumberValue(4, 'dB'))
        self.pm.register_parameter('duration',
                                   NumberValue(default=1000.e-6, unit='us'))
        self.pm.register_parameter('additional_repump_duration',
                                   NumberValue(default=100.e-6, unit='us'))

        self.pm.register_dds_defaults('dds_854')
        self.pm.register_dds_defaults('dds_866')

    @override
    def exp_prepare(self):
        """Configure child excitation and repump timing before execution."""
        # Assign values to Rabi Excitation
        self.RabiExcitation.carrier = 'S-1/2D-5/2'
        self.RabiExcitation.sideband = 'axial'
        self.RabiExcitation.order = -1
        self.RabiExcitation.duration = self.duration
        self.RabiExcitation.att_729 = self.att_729

        # Assign values to RepumpD
        self.duration_854 = self.duration + self.additional_repump_duration
        self.duration_866 = self.duration + (2*self.additional_repump_duration)

    @kernel
    def sequence(self):
        """Configure repump DDS channels and run cooling pulses in parallel."""
        self.root.dds_854.set(self.freq_854)
        delay(500 * ns)
        self.root.dds_854.set_att(self.att_854)

        self.root.dds_866.set(self.freq_866)
        delay(500 * ns)
        self.root.dds_866.set_att(self.att_866)

        with parallel:
            self.RabiExcitation.sequence()
            self.root.dds_854.sw.pulse(self.duration_854)
            self.root.dds_866.sw.pulse(self.duration_866)
