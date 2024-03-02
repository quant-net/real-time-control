from artiq.language.core import kernel
from artiq.language.environment import HasEnvironment
from artiq.language.environment import NumberValue
from artiq.language.environment import StringValue
from artiq.language.units import *


class Reset(HasEnvironment):
    @kernel
    def reset_bidir_ttl(self):
        with parallel:
            for d in self.dc.ttl_bidir_devices:
                try:
                    d.on()
                    delay(1*us)
                    d.off()
                except:
                    pass

    @kernel
    def reset_ttl(self):
        with parallel:
            for d in self.dc.ttl_output_only_devices:
                try:
                    d.on()
                    delay(1*us)
                    d.off()
                except:
                    pass

            for d in self.dc.ttl_input_only_devices:
                try:
                    d.on()
                    delay(1*us)
                    d.off()
                except:
                    pass

    @kernel
    def reset_zotino(self):
        number_of_zotino_channels = 32
        for d in self.dc.zotino_devices:
            for c in range(number_of_zotino_channels):
                d.write_dac(c, 0*V)

    @kernel
    def reset_dds(self):
        for d in self.dc.ad9910_sw_devices:
            d.init()
            d.sw.off()

    @kernel
    def reset_all(self):
        Reset.reset_dds(self)
        delay(1*us)
        Reset.reset_ttl(self)
        delay(1*us)
        Reset.reset_bidir_ttl(self)
        delay(1*us)
        Reset.reset_zotino(self)
