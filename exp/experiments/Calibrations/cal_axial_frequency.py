from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue
from artiq.language.units import * 
from subsequences.rabi_excitation import RabiExcitation
from experiments.spectrum import Spectrum

from experiments.drift_tracker_handler import DriftTrackerHandler

import logging
import time
import re 

# YWC: This is used for sideband cooling, calibrating axial frequency
# works, need refactoring
# *****************************************************************
import numpy as np
from scipy.optimize import curve_fit
import warnings

# Lorentzian function
def lorentzian(x, A, x0, gamma, offset):
    return A * gamma**2 / ((x - x0)**2 + gamma**2) + offset

def fit_lorentzian(
    x, y, 
    expected_height=0.2, 
    background_tolerance=0.05, 
    r2_threshold=0.95, 
    residual_threshold=0.02
):
    x = np.array(x)
    y = np.array(y)

    # Initial parameter guesses
    A_guess = max(y) - min(y)
    x0_guess = x[np.argmax(y)]
    gamma_guess = (x[-1] - x[0]) / 10
    offset_guess = min(y)
    p0 = [A_guess, x0_guess, gamma_guess, offset_guess]

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        popt, _ = curve_fit(lorentzian, x, y, p0=p0)

    A, x0, gamma, offset = popt

    # Evaluate fit
    y_fit = lorentzian(x, *popt)
    residuals = y - y_fit
    ss_res = np.sum(residuals**2)
    ss_tot = np.sum((y - np.mean(y))**2)
    r_squared = 1 - (ss_res / ss_tot)
    fwhm = 2 * gamma

    # Checks:
    if not np.all(np.isfinite(popt)):
        raise ValueError("Non-finite fit parameters.")
    
    if np.all(y < 0.1):
        raise ValueError("All y-values are below 0.1 — signal likely too weak or absent.")
    
    return {
        "center": x0,
        "amplitude": A,
        "gamma": gamma,
        "fwhm": fwhm,
        "offset": offset,
        "r_squared": r_squared,
        "residuals": residuals,
    }


class CalAxialFrequency(Spectrum): 

    @override
    def exp_parameters(self):
        self.order = -1
        self.sideband = 'axial'
        self.carrier = 'S-1/2D-1/2'     

    def run_after_scan(self):
        x = self.get_dataset('CalAxialFrequency.plots.x', archive=False)
        y = self.get_dataset('CalAxialFrequency.plots.y', archive=False).ravel()
        
        center = fit_lorentzian(x, y)["center"]
        baseline = self.RabiExcitation.TrapFrequencies.axial_frequency
        
        new_center = baseline + center
        print(center, baseline, new_center)
        self.pm.db.update_single_parameter('axial_frequency', new_center, "TrapFrequencies")  
