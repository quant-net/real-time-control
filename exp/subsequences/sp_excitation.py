from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import parallel, kernel
from artiq.language.units import *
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
        self.pm.register_parameter('duration', 0.0)
        self.pm.register_parameter('repumper_extra_duration', 0.0)

    @reimplement
    def exp_prepare(self):
        self.RepumpD.att_866 = self.att_866
        self.RepumpD.freq_866 = self.freq_866
        self.RepumpD.att_854 = self.att_854
        self.RepumpD.freq_854 = self.freq_854
        self.RepumpD.duration = self.duration + self.repumper_extra_duration

    @kernel
    def sequence(self):
        self.root.dds_397.set(self.freq_397)
        delay(50 * ns)
        self.root.dds_397.set_att(self.att_397)

        with parallel:
            self.root.dds_397.sw.pulse(self.duration)
            self.RepumpD.sequence()
