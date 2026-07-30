from core.carrier_config import Carrier
from core.sideband_config import Sideband
from core.experiment_interface import ExperimentInterface, override
from artiq.coredevice.ad9910 import PHASE_MODE_ABSOLUTE
from artiq.experiment import EnumerationValue, kernel, delay
from artiq.language.units import ns
from experiments.drift_tracker_handler import DriftTrackerHandler
from subsequences.trap_frequencies import TrapFrequencies

__author__ = 'Elia Perego, You-Wei Cheah'


class RabiExcitation(ExperimentInterface):
    """
    729 nm Rabi excitation subsequence.

    RabiExcitation computes the requested carrier or sideband frequency using
    the drift tracker and trap frequencies, configures the 729 nm DDS, and
    emits a pulse with the selected duration, attenuation, and phase.
    """

    @override
    def exp_devices(self):
        """Register the 729 nm DDS channel."""
        self.dm.register_device('dds_729')

    @override
    def exp_parameters(self):
        """
        Register transition selection and 729 nm pulse parameters.

        Parameters include pulse duration, carrier, sideband, sideband order,
        frequency shift, phase, and fixed DDS defaults for the 729 nm channel.
        """
        self.pm.register_parameter('duration', 0.)
        self.pm.register_parameter('carrier', Carrier.default_type)
        self.pm.register_parameter('sideband', '')
        self.pm.register_parameter('order', 0)
        self.pm.register_parameter('freq_729_shift', 0.)
        self.pm.register_parameter('phase_729', 0.)
        self.pm.register_dds_defaults('dds_729', on_gui=False)

    @override
    def exp_sequences(self):
        """Register trap-frequency parameters used for sideband corrections."""
        self.register_sequence(TrapFrequencies(self))

    @override
    def exp_prepare(self):
        """
        Calculate and store the DDS frequency before the sequence runs.

        Side effects:
            Sets self.freq_729. If frequency calculation fails, logs the error
            and deletes the scheduled experiment RID.
        """
        try:
            self.set_729_freq()
            self.logger.warning(f'frequency correction {self.freq_729} '
                                f'for line \'{self.carrier}\'')
        except Exception as e:
            self.logger.error(f"exp_prepare failed: {e}")
            self.scheduler.delete(self.scheduler.rid)

    @kernel
    def sequence(self):
        """Pulse the 729 nm DDS with the configured frequency, phase, and power."""
        self.root.dds_729.set(self.freq_729+(.5*self.freq_729_shift),
                              phase=self.phase_729,
                              phase_mode=PHASE_MODE_ABSOLUTE)
        delay(500 * ns)
        self.root.dds_729.set_att(self.att_729)
        self.root.dds_729.sw.pulse(self.duration)

    def calc_frequency(self):
        '''
        Calculates the frequency of the 729 drive from the carriers and
        sidebands in the parameter vault
        '''

        # Calculate carrier frequencies
        self.DriftTrackerHandler = DriftTrackerHandler(self)
        carriers = self.DriftTrackerHandler.get_current_carriers()
        freq = carriers.get(self.carrier, None)

        if freq is None:
            raise ValueError(f"Carrier '{self.carrier}' not found.")

        if self.order != 0:
            sideband_freq = getattr(self.TrapFrequencies,
                                    Sideband.fullname_map.get(
                                        self.sideband), None)
            if sideband_freq is None:
                raise ValueError(f"Sideband '{self.sideband}' not found.")

            print("SIDEBAND CORRECTION ")
            print('sideband_freq', sideband_freq)
            print('freq', freq)
            print('new_freq',  freq + (1.0*sideband_freq*self.order))

            freq = freq + (1.0*sideband_freq*self.order)

        return freq

    def set_729_freq(self):
        """
        Calculate and store the DDS frequency for the 729 nm drive.

        Returns:
            float: DDS frequency assigned to self.freq_729.

        Raises:
            RuntimeError: If calc_frequency() cannot resolve the selected
            carrier or sideband.
        """
        try:
            correction_freq_729 = self.calc_frequency()
        except Exception as e:
            raise RuntimeError(f"Failed to set 729 frequency: {e}") from e

        print('correction_freq_729', correction_freq_729)
        self.freq_729 = 220.e6 - (.5 * correction_freq_729)
        return self.freq_729

    @staticmethod
    def register_729_carrier(pm, name=None, default=None):
        """
        Register a 729 nm carrier-selection parameter.

        Args:
            pm: ParameterManager used for registration.
            name (str|None): Parameter name. Defaults to 'carrier'.
            default (str|None): Default carrier label. Defaults to
                Carrier.default_type.
        """
        if not name:
            name = 'carrier'
        if not default:
            default = Carrier.default_type

        pm.register_parameter(
            name, EnumerationValue(Carrier.carrier_types, default=default))
