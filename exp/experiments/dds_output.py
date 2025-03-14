from core.experiment_interface import *
from artiq.coredevice import urukul
from artiq.experiment import EnvExperiment, kernel, delay
from core.parameter_defaults import *
from artiq.language.units import *


class DdsOutput(ExperimentInterface, EnvExperiment):
    laser_name = ['729', '397', '866', '854']

    @reimplement
    def exp_devices(self):
        for laser in self.laser_name:
            self.dm.register_device('dds_'+laser)
        self.urukul_cpld = self.get_device('urukul0_cpld')
        self.urukul_cpld1 = self.get_device('urukul1_cpld')

    @reimplement
    def exp_parameters(self):
        for laser in self.laser_name:
            self.pm.register_dds_defaults('dds_'+laser)
            self.pm.register_parameter('on_off_'+laser, on_off)

    @reimplement
    def exp_analyze(self):
        print('Analyze!')

    @kernel
    def sequence(self):
        self.core.break_realtime()
        self.dm.init_DDS()

        # TODO: set_frequency does not work as intended
        # But set(...) changes a lot of things, perhaps
        # better to set each parameter separately

        self.dds_866.set(self.freq_866)
        self.dds_866.set_att(self.att_866)
        if(self.on_off_866):
            self.dds_866.sw.on()
        else:
            self.dds_866.sw.off()

        self.dds_397.set(self.freq_397)
        self.dds_397.set_att(self.att_397)
        if(self.on_off_397):
            self.dds_397.sw.on()
        else:
            self.dds_397.sw.off()

        self.dds_729.set(self.freq_729)
        self.dds_729.set_att(self.att_729)
        if(self.on_off_729):
            self.dds_729.sw.on()
        else:
            self.dds_729.sw.off()

        self.dds_854.set(self.freq_854)
        self.dds_854.set_att(self.att_854)
        if(self.on_off_854):
            self.dds_854.sw.on()
        else:
            self.dds_854.sw.off()
