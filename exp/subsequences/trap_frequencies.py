from core.experiment_interface import ExperimentInterface, override
from core.sideband_config import Sideband
from artiq.experiment import NumberValue, EnumerationValue

__author__ = 'Elia Perego, You-Wei Cheah'


class TrapFrequencies(ExperimentInterface):
    """Register trap RF and motional mode frequencies."""

    @override
    def exp_parameters(self):
        """Register RF, axial, and radial trap frequency parameters."""
        self.pm.register_parameter('RF_frequency',
                                   NumberValue(43e6, 'MHz'))
        self.pm.register_parameter('axial_frequency',
                                   NumberValue(1e6, 'MHz'))
        self.pm.register_parameter('radial_1_frequency',
                                   NumberValue(1e6, 'MHz'))
        self.pm.register_parameter('radial_2_frequency',
                                   NumberValue(1e6, 'MHz'))

    @staticmethod
    def register_trap_sideband(pm):
        """
        Register a trap sideband selection parameter.

        Args:
            pm: ParameterManager used for registration.
        """
        pm.register_parameter('sideband',
                              EnumerationValue(
                                  list(Sideband.fullname_map.keys()),
                                  default=Sideband.default_type))
