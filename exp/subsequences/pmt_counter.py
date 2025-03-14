from core.experiment_interface import ExperimentInterface, reimplement
from artiq.experiment import BooleanValue, kernel, delay, us
from artiq.language.units import *


class PmtCounter(ExperimentInterface):

    @reimplement
    def exp_devices(self):
        self.dm.register_device('PMT')

    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('readout_duration', 0.0)
        # self.pm.register_parameter('enable_866_diff_mode', BooleanValue(False))
        self.enable_866_diff_mode = False
        self.disable_866 = True

    @kernel
    def _clear_pmt(self):
        while self.root.PMT.timestamp_mu(now_mu()) >= 0:
            pass

    @kernel
    def _get_photon_count(self):
        edgedetect = self.root.PMT.gate_rising(self.readout_duration)
        photon_count = self.root.PMT.count(edgedetect)
        return photon_count

    @kernel
    def sequence(self):
        if self.disable_866:
            self.root.dds_866.sw.off()

        if self.enable_866_diff_mode:
            # self.root.dds_866.sw.on()
            at_mu(now_mu())
            delay(10 * us)
            photon_count_with_866 = self._get_photon_count()
            self._clear_pmt()

            delay(5 * us)
            self.root.dds_866.sw.off()
            photon_count_without_866 = self._get_photon_count()
            self._clear_pmt()

            photon_count = photon_count_with_866 - photon_count_without_866

        else:
            photon_count = self._get_photon_count()

        return photon_count
