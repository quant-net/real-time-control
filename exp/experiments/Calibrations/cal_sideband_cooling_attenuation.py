from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, kernel
from subsequences.rabi_excitation import RabiExcitation
from subsequences.state_preparation import StatePreparation
from subsequences.state_readout import StateReadout

__author__ = 'Elia Perego, You-Wei Cheah'


class CalSidebandCoolingAttenuation(Scan, Experiment):
    """
    Calibrates the 854 nm beam attenuation used during axial sideband cooling.

    Sideband cooling requires the 854 nm beam to repump population out of the
    D-5/2 manifold during each cooling cycle. The attenuation must be carefully
    chosen: too little power leaves population stranded in the D state, slowing
    cooling; too much power can cause off-resonant excitation or excess heating.

    For each attenuation step the experiment runs a fixed sequence:
        1. StatePreparation — prepares the ion with optical pumping and axial
           sideband cooling, using the 854 nm beam at the current scan attenuation.
        2. RabiExcitation   — drives a fixed-duration pulse on the first red
           axial sideband of the S-1/2 → D-1/2 transition to probe the motional
           ground-state population.
        3. StateReadout     — measures D-state population via fluorescence.

    Efficient sideband cooling produces a low residual phonon number, which
    manifests as high D-state transfer on the red sideband probe. The optimal
    854 nm attenuation is the value that maximises this transfer.

    Class attributes:
        enable_line_triggering (bool): Enables mains line triggering to suppress
                                       50/60 Hz magnetic field noise during the
                                       experiment, which is critical for resolving
                                       narrow sideband features.

    Inherits:
        Scan:       Custom scan infrastructure for parameter iteration,
                    data collection, and result storage.
        Experiment: ARTIQ base experiment class.
    """

    enable_line_triggering = True

    @override
    def exp_sequences(self):
        """
        Register the three subsequences used in the calibration.

        RabiExcitation:   Drives a coherent pulse on the first red axial sideband
                          of the S-1/2 → D-1/2 transition to probe the motional
                          ground-state population after sideband cooling.
        StatePreparation: Prepares the ion via optical pumping and axial sideband
                          cooling using the 854 nm beam at the current scan attenuation.
        StateReadout:     Measures the resulting D-state population via
                          PMT fluorescence detection.
        """
        self.register_sequence(RabiExcitation(self))
        self.register_sequence(StatePreparation(self))
        self.register_sequence(StateReadout(self))

    @override
    def exp_parameters(self):
        """
        Register scan and fixed parameters for the experiment.

        Scan parameter:
            att_854: 854 nm beam attenuation scanned from 10 dB to 0 dB
                     across 15 evenly spaced points (decreasing attenuation
                     corresponds to increasing optical power).

        Fixed parameters:
            att_729:  729 nm beam attenuation for the Rabi probe pulse, default 4 dB.
            duration: Duration of the Rabi probe pulse, default 20 µs.
        """
        self.register_scan_parameter('att_854', 0, 'dB', 10., 0, 15)
        self.pm.register_parameter('att_729', NumberValue(4., 'dB'))
        self.pm.register_parameter('duration', NumberValue(20.e-6, 'us'))

    @override
    def exp_prepare(self):
        """
        Configure plot metadata and assign fixed parameter values before the scan.

        Plot settings:
            x_label: 'Power'
            x_units: 'dB'
            x_scale: 1 (no unit conversion; attenuation values plotted directly in dB)

        StatePreparation overrides:
            optical_pumping_enabled: True  — enables 854 nm optical pumping to
                                             initialise the ion in the ground state
                                             before each sideband cooling cycle.
            axial_cooling_enabled:   True  — enables axial sideband cooling to
                                             reduce the axial motional quantum number.

        RabiExcitation overrides:
            carrier:  'S-1/2D-1/2' — selects the S-1/2 → D-1/2 carrier transition.
            sideband: 'axial'       — probes the axial motional mode.
            order:    -1            — selects the first red sideband (motional
                                      quantum number n → n-1), whose excitation
                                      probability is proportional to the residual
                                      phonon population.
            att_729:  729 nm beam attenuation from the parameter database.
            duration: Probe pulse duration from the parameter database.

        Note:
            att_854 is set per shot in sequence() via the SidebandCoolingAxial
            subsequence and is not assigned here.
        """
        self.x_label = 'Power'
        self.x_units = 'dB'
        self.x_scale = 1.

        self.StatePreparation.optical_pumping_enabled = True
        self.StatePreparation.axial_cooling_enabled = True

        self.RabiExcitation.carrier = 'S-1/2D-1/2'
        self.RabiExcitation.sideband = 'axial'
        self.RabiExcitation.order = -1
        self.RabiExcitation.att_729 = self.att_729
        self.RabiExcitation.duration = self.duration

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Scan sequence executed on the ARTIQ kernel for each scan point.

        Sets the 854 nm sideband cooling attenuation to the current scan value,
        then runs the full prepare → excite → readout sequence:

            1. StatePreparation: Optically pumps the ion into the ground state
               and performs axial sideband cooling using the 854 nm beam at the
               current attenuation. More 854 nm power accelerates repumping during
               each cooling cycle, reducing the residual phonon number.
            2. RabiExcitation:  Drives a fixed probe pulse on the first red axial
               sideband of the S-1/2 → D-1/2 transition. Higher D-state transfer
               indicates a lower residual phonon number and therefore more
               efficient sideband cooling.
            3. StateReadout:    Measures D-state population. Higher counts indicate
               better sideband cooling at the current 854 nm attenuation.

        Args:
            idx_scan_value (int):   Index of the current attenuation step.
            scan_value (float):     Current 854 nm attenuation in dB.
            idx_shot (int):         Index of the current shot within the scan point.

        Returns:
            int: PMT counts as returned by StateReadout.
        """
        self.StatePreparation.SidebandCoolingAxial.att_854 = scan_value
        self.StatePreparation.sequence()
        self.RabiExcitation.sequence()
        return self.StateReadout.sequence(idx_scan_value, scan_value, idx_shot)
