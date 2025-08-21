from core.analysis.fit import LorentzianFit
from core.carrier.config import Carrier
from core.experiment_interface import override
from experiments.spectrum import Spectrum

__author__ = 'Elia Perego, You-Wei Cheah'

# *****************************************************************
# YWC: This is used for sideband cooling, calibrating axial frequency
# works, need refactoring
# *****************************************************************


class CalAxialFrequency(Spectrum):

    @override
    def exp_parameters(self):
        self.order = -1
        self.sideband = 'axial'
        self.carrier = Carrier.default_type

    @override
    def exp_prepare(self):
        self.lorentzian_fitter = LorentzianFit()

    def run_after_scan(self):
        x = self.get_dataset('CalAxialFrequency.plots.x', archive=False)
        y = self.get_dataset('CalAxialFrequency.plots.y', archive=False).ravel()

        center = self.lorentzian_fitter(x, y)['center']
        baseline = self.RabiExcitation.TrapFrequencies.axial_frequency

        new_center = baseline + center
        self.pm.db.update_single_parameter('axial_frequency', new_center, 'TrapFrequencies')
