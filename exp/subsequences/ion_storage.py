from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import BooleanValue, kernel, delay, us


class IonStorage(ExperimentInterface):
    @reimplement
    def exp_devices(self):
        self.dm.register_device('dds_866')
        self.dm.register_device('dds_397')
        self.dm.register_device('dds_397_far_detuned')

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_866')
        self.pm.register_dds_defaults('dds_397')
        self.pm.register_dds_defaults('dds_397_far_detuned')
        self.pm.register_parameter('enable_397_sos', BooleanValue(True))


    @kernel
    def sequence(self):
        # TODO: set_frequency does not work as intended
        # But set(...) changes a lot of things, perhaps
        # better to set each parameter separately

        time = 8
        delay(time * us)

        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        delay(time * us)

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        delay(time * us)

        if self.enable_397_sos:
            self.root.dds_397_far_detuned.set_att(self.att_397_far_detuned)
            self.root.dds_397_far_detuned.set(self.freq_397_far_detuned)
            delay(time * us)

        # with parallel:
        self.root.dds_397.sw.on()
        self.root.dds_866.sw.on()

        if self.enable_397_sos:
            self.root.dds_397_far_detuned.sw.on()
        else:
            self.root.dds_397_far_detuned.sw.off()

        # YWC: Some delay probably needed, trying with the default delay
        delay(time * us)
