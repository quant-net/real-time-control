from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import NumberValue, parallel, kernel, delay
from artiq.language.units import *


class DopplerCooling(ExperimentInterface):
    @reimplement
    def exp_devices(self):
        self.dm.register_device('dds_866')
        # self.dm.register_device('dds_854')
        self.dm.register_device('dds_397')

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_866')
        # self.pm.register_dds_defaults('dds_854')
        self.pm.register_dds_defaults('dds_397')
        self.pm.register_parameter('duration', NumberValue(0, 'us'))
        self.pm.register_parameter('repumper_duration', NumberValue(0, 'us'))

    @kernel
    def sequence(self):
        # TODO
        # without this delay it RTIO error
        time = 9
        delay(time * us)

        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        delay(time * us)

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        delay(time * us)

        # self.root.dds_854.set_att(self.att_854)
        # self.root.dds_854.set(self.freq_854)
        # delay(time * us)

        with parallel:
            self.root.dds_397.sw.pulse(self.duration)
            self.root.dds_866.sw.pulse(self.repumper_duration)
            # self.root.dds_854.sw.pulse(self.repumpers_duration)
