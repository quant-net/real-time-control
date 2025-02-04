from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import parallel, kernel
from subsequences.repump_D import RepumpD


class SPExcitation(ExperimentInterface):

    @reimplement
    def exp_devices(self):
        self.dm.register_device('dds_397')

    @reimplement
    def exp_sequences(self):
        self.register_sequence(RepumpD(self))

    @reimplement
    def exp_parameters(self):
        self.pm.register_dds_defaults('dds_866', on_gui=False)
        self.pm.register_dds_defaults('dds_854', on_gui=False)
        self.pm.register_dds_defaults('dds_397', on_gui=False)
        self.pm.register_parameter('duration', 0)
        self.pm.register_parameter('repumper_extra_duration', 0)

    @reimplement
    def exp_prepare(self):
        self.RepumpD.duration = self.duration + self.repumper_extra_duration

    @kernel
    def sequence(self):
        # TODO
        # without this delay it RTIO error
        # time = 9
        # delay(time * us)

        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        # delay(time * us)

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        # delay(time * us)

        self.root.dds_854.set_att(self.att_854)
        self.root.dds_854.set(self.freq_854)
        # delay(time * us)

        with parallel:
            self.root.dds_397.sw.pulse(self.duration)
            self.RepumpD.sequence()
