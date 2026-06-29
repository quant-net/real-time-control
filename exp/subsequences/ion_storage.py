from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import delay, kernel, parallel
from artiq.experiment import ns

__author__ = 'Elia Perego, You-Wei Cheah'


class IonStorage(ExperimentInterface):
    """
    ARTIQ experiment implementing ion storage for a trapped calcium-ion (Ca+)
    system.

    This class configures and activates the two laser beams required to keep
    a trapped ion in a stable, illuminated state without performing any
    deliberate cooling or state manipulation:

        - 397 nm: Near-resonant with the S_1/2 -> P_1/2 transition, used for
          ion fluorescence and coarse cooling during storage.
        - 866 nm: Repump beam resonant with the D_3/2 -> P_1/2 transition,
          preventing population from being trapped in the D_3/2 dark state.

    The sequence configures both DDS channels with their default attenuation
    and frequency settings, then simultaneously activates both beams to begin
    ion illumination.
    """

    @override
    def exp_devices(self):
        """
        Register the hardware devices required for ion storage.

        Registers the two DDS channels used to drive the storage and repump
        laser beams:
            dds_866: DDS channel for the 866 nm repump laser.
            dds_397: DDS channel for the 397 nm storage/fluorescence laser.
        """
        self.dm.register_device('dds_866')
        self.dm.register_device('dds_397')

    @override
    def exp_parameters(self):
        """
        Register experiment parameters with the parameter manager.

        Registers the default DDS parameters (frequency and attenuation) for
        both laser channels. These defaults are loaded from the system
        configuration and can be overridden as scannable parameters if needed.

            dds_866: Default frequency and attenuation for the 866 nm repump.
            dds_397: Default frequency and attenuation for the 397 nm beam.
        """
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_397')

    @kernel
    def sequence(self):
        """
        Real-time kernel sequence for ion storage.

        Sequence steps:
            1. Set attenuation and frequency for the 866 nm repump DDS, then
               wait 50 ns.
            2. Set attenuation and frequency for the 397 nm storage DDS, then
               wait 50 ns.
            3. Simultaneously switch on both the 397 nm and 866 nm beams using
               a parallel context, then wait 50 ns.
        """
        time = 50

        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        delay(time * ns)

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        delay(time * ns)

        with parallel:
            self.root.dds_397.sw.on()
            self.root.dds_866.sw.on()

        delay(time * ns)
