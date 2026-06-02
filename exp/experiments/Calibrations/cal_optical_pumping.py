from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, kernel
from subsequences.rabi_excitation import RabiExcitation
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout

__author__ = 'Elia Perego, You-Wei Cheah'


class CalOpticalPumping(Scan, Experiment):
    """
    Calibrates the 854 nm optical pumping beam attenuation.

    Optical pumping via the 854 nm beam clears population from the metastable
    D-5/2 manifold back to the ground state, enabling reliable state preparation.
    Too little 854 nm power leaves residual D-state population; too much can
    perturb the ion during subsequent operations.

    For each attenuation step the experiment runs a fixed sequence:
        1. StatePreparation — optically pumps the ion using the 854 nm beam
           at the current scan attenuation, preparing the ion in the ground state.
        2. RabiExcitation   — drives a fixed-duration π-pulse on the
           S+1/2 → D+1/2 carrier transition to probe the prepared state.
        3. StateReadout     — measures the D-state population via fluorescence.

    A well-prepared ion produces maximum D-state transfer after the π-pulse.
    The optimal 854 nm attenuation is therefore the value that maximises the
    measured D-state population.

    Inherits:
        Scan:       Custom scan infrastructure for parameter iteration,
                    data collection, and result storage.
        Experiment: ARTIQ base experiment class.
    """

    @override
    def exp_sequences(self):
        """
        Register the three subsequences used in the calibration.
        """
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(StateReadout(self))

    @override
    def exp_parameters(self):
        """
        Register scan and fixed parameters for the experiment.

        Scan parameter:
            att_854: 854 nm beam attenuation scanned from 30 dB to 0 dB
                     across 50 evenly spaced points (decreasing attenuation
                     corresponds to increasing optical power).

        Fixed parameters:
            att_729:  729 nm beam attenuation for the Rabi π-pulse, default 0 dB.
            duration: Duration of the Rabi π-pulse, default 4 µs.
        """
        self.register_scan_parameter('att_854', 0, 'dB', 30, 0, 50)
        self.pm.register_parameter('att_729', NumberValue(0, 'dB'))
        self.pm.register_parameter('duration', NumberValue(4e-6, 'us'))

    @override
    def exp_prepare(self):
        """
        Configure plot metadata and assign fixed parameter values before the scan.

        Plot settings:
            x_label: 'Power'
            x_units: 'dB'
            x_scale: 1 (no unit conversion; attenuation values plotted directly in dB)

        RabiExcitation overrides:
            carrier:  'S+1/2D+1/2' — selects the S+1/2 → D+1/2 carrier transition.
            att_729:  729 nm beam attenuation from the parameter database.
            duration: π-pulse duration from the parameter database.

        Note:
            att_854 is set per shot in sequence() via the StatePreparation
            subsequence and is not assigned here.
        """
        self.x_label = 'Power'
        self.x_units = 'dB'
        self.x_scale = 1.

        self.RabiExcitation.carrier = 'S+1/2D+1/2'
        self.RabiExcitation.att_729 = self.att_729
        self.RabiExcitation.duration = self.duration

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Scan sequence executed on the ARTIQ kernel for each scan point.

        Sets the 854 nm optical pumping attenuation to the current scan value,
        then runs the full prepare → excite → readout sequence:

            1. StatePreparation: Pumps the ion into the ground state using the
               854 nm beam at the current attenuation. Stronger pumping
               (lower attenuation) should yield higher ground-state population.
            2. RabiExcitation:  Drives a fixed π-pulse on the S+1/2 → D+1/2
               transition. Efficient state preparation maximises D-state transfer.
            3. StateReadout:    Measures D-state population. Higher counts indicate
               better ground-state preparation prior to the π-pulse.

        Args:
            idx_scan_value (int):   Index of the current attenuation step.
            scan_value (float):     Current 854 nm attenuation in dB.
            idx_shot (int):         Index of the current shot within the scan point.

        Returns:
            int | float: D-state population or PMT counts as returned by StateReadout.
        """
        self.StatePreparation.OpticalPumping.att_854 = scan_value
        self.StatePreparation.sequence()
        self.RabiExcitation.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)
