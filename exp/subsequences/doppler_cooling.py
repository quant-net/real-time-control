from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import NumberValue, kernel
from subsequences.sp_excitation import SPExcitation

__author__ = 'Elia Perego, You-Wei Cheah'


class DopplerCooling(ExperimentInterface):
    """
    ARTIQ experiment implementing Doppler laser cooling of trapped ions.

    This class orchestrates a Single-Photon (SP) Excitation sequence across
    three DDS channels corresponding to the cooling, repump, and quench
    transitions used in calcium-ion (Ca+) trapping experiments:
    """

    @override
    def exp_sequences(self):
        """
        Register subsequences used by this experiment.
        """
        self.register_sequence(SPExcitation(self))

    @override
    def exp_parameters(self):
        """
        Register experiment parameters with the parameter manager.

        Registers default DDS settings for all three laser channels, as well
        as the timing parameters that control the duration of the cooling
        and repump windows.

        DDS Channels:
            dds_397: Cooling laser DDS channel.
            dds_854: Quench laser DDS channel.
            dds_866: Repump laser DDS channel.

        Parameters:
            duration (float):
                Total duration of the Doppler cooling sequence.
                Default: 200 us.
            additional_repump_duration (float):
                Additional time allocated for the repump pulse after the
                main cooling window, used to clear population from dark
                states. Default: 100 us.
        """
        self.pm.register_dds_defaults('dds_397')
        self.pm.register_dds_defaults('dds_854')
        self.pm.register_dds_defaults('dds_866')

        self.pm.register_parameter('duration', NumberValue(200.e-6, 'us'))
        self.pm.register_parameter('additional_repump_duration',
                                   NumberValue(100.e-6, 'us'))

    @override
    def exp_prepare(self):
        """
        Prepare the experiment by propagating parameters to SPExcitation.

        Parameters:
            duration:                   Cooling sequence duration.
            additional_repump_duration: Additional repump pulse duration.
            att_397, freq_397:          Attenuation and frequency for 397 nm.
            att_854, freq_854:          Attenuation and frequency for 854 nm.
            att_866, freq_866:          Attenuation and frequency for 866 nm.
        """
        # Assign timing parameters
        self.SPExcitation.duration = self.duration
        self.SPExcitation.additional_repump_duration = \
            self.additional_repump_duration

        # Assign 397 nm cooling beam parameters
        self.SPExcitation.att_397 = self.att_397
        self.SPExcitation.freq_397 = self.freq_397

        # Assign 854 nm quench beam parameters
        self.SPExcitation.att_854 = self.att_854
        self.SPExcitation.freq_854 = self.freq_854

        # Assign 866 nm repump beam parameters
        self.SPExcitation.att_866 = self.att_866
        self.SPExcitation.freq_866 = self.freq_866

    @kernel
    def sequence(self):
        """
        Real-time kernel sequence for Doppler cooling.
        """
        self.SPExcitation.sequence()
