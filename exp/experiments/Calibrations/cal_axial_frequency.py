from core.analysis.fit import LorentzianFit
from core.carrier_config import Carrier
from core.experiment_interface import override
from experiments.spectrum import Spectrum

__author__ = 'Elia Perego, You-Wei Cheah'

# *****************************************************************
# YWC: This is used for sideband cooling, calibrating axial frequency
# works, need refactoring
# *****************************************************************


class CalAxialFrequency(Spectrum):
    """Calibrate axial trap frequency from an axial sideband spectrum."""

    @override
    def exp_parameters(self):
        """Select the default carrier's first red axial sideband."""
        self.order = -1
        self.sideband = 'axial'
        self.carrier = Carrier.default_type

    @override
    def exp_prepare(self):
        """Initialize the Lorentzian fitter used after the scan."""
        self.lorentzian_fitter = LorentzianFit()

    def run_after_scan(self):
        """Fit the sideband center and update the axial trap frequency."""
        x = self.get_dataset('CalAxialFrequency.plots.x', archive=False)
        y = self.get_dataset('CalAxialFrequency.plots.y', archive=False).ravel()

        center = self.lorentzian_fitter(x, y)['center']
        baseline = self.RabiExcitation.TrapFrequencies.axial_frequency

        new_center = baseline + center
        self.pm.db.update_single_parameter('axial_frequency', new_center, 'TrapFrequencies')
