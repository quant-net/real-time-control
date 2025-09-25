from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import BooleanValue, delay, kernel, parallel
from artiq.experiment import ns

__author__ = 'Elia Perego, You-Wei Cheah'


class IonStorage(ExperimentInterface):
    @override
    def exp_devices(self):
        self.dm.register_device('dds_866')
        self.dm.register_device('dds_397')
        try:
            self.dm.register_device('dds_397_far_detuned')
        except Exception:
            pass

    @override
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_397')
        try:
            self.pm.register_dds_defaults('dds_397_far_detuned')
        except Exception:
            pass
        self.pm.register_parameter('enable_397_sos', BooleanValue(False))

    @kernel
    def sequence(self):

        time = 50
        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        delay(time * ns)

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        delay(time * ns)

        if self.enable_397_sos:
            try:
                self.root.dds_397_far_detuned.set_att(self.att_397_far_detuned)
                self.root.dds_397_far_detuned.set(self.freq_397_far_detuned)
                delay(time * ns)
            except Exception:
                pass

        with parallel:
            self.root.dds_397.sw.on()
            self.root.dds_866.sw.on()

        try:
            if self.enable_397_sos:
                self.root.dds_397_far_detuned.sw.on()
            else:
                self.root.dds_397_far_detuned.sw.off()
        except Exception:
            pass

        delay(time * ns)
