from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, kernel, NumberValue, delay, parallel
from subsequences.doppler_cooling import DopplerCooling
from artiq.language.units import ns, us


class SinglePhotonGeneration(Scan, Experiment):
    """Generate repeated single-photon attempts after Doppler cooling."""

    @override
    def exp_devices(self):
        """Register optional TDC devices when available."""
        try:
            self.dm.register_device('TDC')
            self.dm.register_device('PMT_TDC')
            self.has_tdc = True
        except Exception:
            self.has_tdc = False

    @override
    def exp_sequences(self):
        """Register Doppler cooling before photon generation attempts."""
        self.register_sequence(DopplerCooling(self))

    @override
    def exp_parameters(self):
        """Register attempt/block counts, pulse durations, and DDS defaults."""
        self.register_scan_parameter('dummy_scan_param', 1, '', 1, 1, 1)

        self.pm.register_dds_defaults('dds_866', on_gui=True)
        self.pm.register_dds_defaults('dds_397', on_gui=True)

        # This is the number of attemps to generate single photons per block
        self.pm.register_parameter('n_attempts',
                                   NumberValue(default=1000, type='int',
                                               precision=0, scale=1,
                                               step=1, min=1))

        # This is the number of times the entire sequence (from state prep)
        # is run
        self.pm.register_parameter('n_blocks',
                                   NumberValue(default=1000, type='int',
                                               precision=0, scale=1,
                                               step=1, min=1))
        self.pm.register_parameter('pumping_duration',
                                   NumberValue(default=2e-6, unit='us'))
        self.pm.register_parameter('acquisition_duration',
                                   NumberValue(default=2e-6, unit='us'))

        # The number of shots must be set here.
        self.root.n_shots = self.n_blocks

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Run one photon-generation block.

        Returns:
            int: Placeholder result value of zero.
        """
        self.core.reset()
        self.core.break_realtime()

        self.DopplerCooling.sequence()

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        delay(5 * ns)

        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        delay(5 * ns)

        if self.has_tdc:
            self.root.PMT_TDC.on()

        delay(5 * ns)

        for _ in range(self.n_attempts):
            self.core.break_realtime()
            self.root.dds_397.sw.pulse(self.pumping_duration)
            delay(1 * us)

            with parallel:
                self.root.dds_866.sw.pulse(self.acquisition_duration)
                if self.has_tdc:
                    self.root.TDC.pulse(self.acquisition_duration)

        if self.has_tdc:
            self.root.PMT_TDC.off()
        delay(5 * ns)

        return 0
