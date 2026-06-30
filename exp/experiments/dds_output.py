from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import BooleanValue, EnvExperiment, NumberValue, kernel
from artiq.coredevice.ad9910 import PHASE_MODE_ABSOLUTE


class DdsOutput(ExperimentInterface, EnvExperiment):
    """Manual DDS output experiment for the 729, 397, 866, and 854 nm channels."""

    laser_name = ['729', '397', '866', '854']

    @override
    def exp_devices(self):
        """Register all controlled laser DDS channels."""
        for laser in self.laser_name:
            self.dm.register_device('dds_'+laser)

    @override
    def exp_parameters(self):
        """Register frequency, attenuation, phase, and on/off controls."""
        for laser in self.laser_name:
            self.pm.register_dds_defaults(f'dds_{laser}')
            self.pm.register_parameter(f'phase_{laser}',
                                       NumberValue(0.,
                                                   unit="turns",
                                                   scale=1.0))
            self.pm.register_parameter(f'on_off_{laser}',
                                       BooleanValue(default=False))

    @kernel
    def sequence(self):
        """Apply configured DDS settings and switch each channel on or off."""
        self.core.break_realtime()
        self.dm.init_DDS()

        self.dds_729.set(self.freq_729, phase=self.phase_729,
                         phase_mode=PHASE_MODE_ABSOLUTE)
        self.dds_729.set_att(self.att_729)
        if self.on_off_729:
            self.dds_729.sw.on()
        else:
            self.dds_729.sw.off()

        self.dds_397.set(self.freq_397, phase=self.phase_397,
                         phase_mode=PHASE_MODE_ABSOLUTE)
        self.dds_397.set_att(self.att_397)

        if self.on_off_397:
            self.dds_397.sw.on()
        else:
            self.dds_397.sw.off()

        self.dds_866.set(self.freq_866, phase=self.phase_866,
                         phase_mode=PHASE_MODE_ABSOLUTE)
        self.dds_866.set_att(self.att_866)

        if self.on_off_866:
            self.dds_866.sw.on()
        else:
            self.dds_866.sw.off()

        self.dds_854.set(self.freq_854, phase=self.phase_854,
                         phase_mode=PHASE_MODE_ABSOLUTE)
        self.dds_854.set_att(self.att_854)
        if self.on_off_854:
            self.dds_854.sw.on()
        else:
            self.dds_854.sw.off()
