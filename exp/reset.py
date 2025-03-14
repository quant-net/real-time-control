from artiq.experiment import *
from artiq.coredevice import urukul


class TTLDDSTest(EnvExperiment):
    def build(self):
        self.setattr_device("core")
        # self.ttl_inout_channels = [self.get_device(f"ttl{i}") for i in range(0, 3)]
        # self.ttl_channels = [self.get_device(f"ttl{i}") for i in range(4, 16)]
        self.urukul_names = [f'urukul{n}_ch{i}' for n in range(2) for i in range(4)]
        self.urukul_channels = [self.get_device(n) for n in self.urukul_names]
        for n in self.urukul_names:
            print(n)
        self.urukul_cplds = [self.get_device(f"urukul{n}_cpld") for n in range(2)]

    @kernel
    def reset_ttl_outs(self):
        for i in range(len(self.ttl_channels)):
            self.ttl_channels[i].off()
            delay(1*ms)

    @kernel
    def reset_dds(self):
        # Assert MASTER_RESET signal
        delay(1 * ms)
        for cpld in self.urukul_cplds:
            cpld.cfg_write(cpld.cfg_reg | (1 << urukul.CFG_RST))
            delay(100 * us)
            cpld.cfg_write(cpld.cfg_reg & ~(1 << urukul.CFG_RST))
        # Initialize
        delay(5 * ms)
        for cpld in self.urukul_cplds:
            cpld.init()
        for i in range(len(self.urukul_channels)):
            self.urukul_channels[i].init()
            self.urukul_channels[i].sw.off()
            self.urukul_channels[i].cfg_sw(False)


    @kernel
    def run(self):
        self.core.reset()
        self.reset_dds()
        # self.reset_ttl_outs()
