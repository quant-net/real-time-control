from core.experiment_interface import ExperimentInterface, reimplement
from artiq.coredevice.ad9910 import PHASE_MODE_ABSOLUTE
from artiq.experiment import EnumerationValue, kernel, delay
from artiq.language.units import ns
from experiments.drift_tracker_handler import DriftTrackerHandler
from subsequences.trap_frequencies import TrapFrequencies

__author__ = 'Elia Perego, You-Wei Cheah'


class RabiExcitation(ExperimentInterface):

    sideband_cache = {'RF_frequency': 'RF_frequency',
                      'axial': 'axial_frequency',
                      'radial_1': 'radial_1_frequency',
                      'radial_2': 'radial_2_frequency'}

    sideband_cache_list = sideband_cache.values()

    @reimplement
    def exp_devices(self):
        self.dm.register_device('dds_729')

    @reimplement
    def exp_parameters(self):
        self.pm.register_parameter('duration', 0.)
        self.pm.register_parameter('carrier', 'S-1/2D-1/2')
        self.pm.register_parameter('sideband', '')
        self.pm.register_parameter('order', 0)
        self.pm.register_parameter('freq_729_shift', 0.)
        self.pm.register_parameter('phase_729', 0.)
        self.pm.register_dds_defaults('dds_729', on_gui=False)

    @reimplement
    def exp_sequences(self):
        self.register_sequence(TrapFrequencies(self))

    @reimplement
    def exp_prepare(self):
        try:
            self.set_729_freq()
            self.logger.warning(f"frequency correction {self.freq_729} "
                                "for line '{self.carrier}'")
        except Exception as e:
            self.logger.error(f"exp_prepare failed: {e}")
            self.scheduler.delete(self.scheduler.rid)

    @kernel
    def sequence(self):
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
                                    self.sideband_cache[self.sideband], None)
            if sideband_freq is None:
                raise ValueError(f"Sideband '{self.sideband}' not found.")

            print("SIDEBAND CORRECTION ")
            print('sideband_freq', sideband_freq)
            print('freq', freq)
            print('new_freq',  freq + (1.0*sideband_freq*self.order))

            freq = freq + (1.0*sideband_freq*self.order)

        return freq

    def set_729_freq(self):
        try:
            correction_freq_729 = self.calc_frequency()
        except Exception as e:
            raise RuntimeError(f"Failed to set 729 frequency: {e}") from e

        print('correction_freq_729', correction_freq_729)
        self.freq_729 = 220.e6 - (.5 * correction_freq_729)
        return self.freq_729

    @staticmethod
    def register_729_carrier(pm, name=None, default=None):
        if not name:
            name = 'carrier'
        if not default:
            default = 'S-1/2D-1/2'
        pm.register_parameter(name,
                              EnumerationValue([
                                  'S+1/2D-3/2',
                                  'S-1/2D-5/2',
                                  'S+1/2D-1/2',
                                  'S-1/2D-3/2',
                                  'S+1/2D+1/2',
                                  'S-1/2D-1/2',
                                  'S+1/2D+3/2',
                                  'S-1/2D+1/2',
                                  'S+1/2D+5/2',
                                  'S-1/2D+3/2'], default=default))
