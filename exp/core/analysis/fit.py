from scipy.optimize import curve_fit
import numpy as np
import warnings


class FitHandler:
    def __init__(self, function, parameters):
        self.function = function
        self.parameters = parameters
        self.fitted_parameters_lookup = {}
        self.parameters_to_fit = {}

    def guess_params_to_args(self):
        ...

    def get_reduced_function(self):
        def reduced_function(x, *reduced_args):
            reduced_args = list(reduced_args)
            full_args = [None] * len(self.parameters)
            for (idx, param) in enumerate(self.parameters):
                if param in self.parameters_to_fit:
                    full_args[idx] = reduced_args.pop(0)
                else:
                    full_args[idx] = self.params_fixed[param]
            return self.function(x, *full_args)
        return reduced_function

    def fit(self, x, y,
            n_measurements=100,
            is_print_results=False):
        self.fit_completed = False
        # print(x, y, self.function)

        (fitted_values, covar) = curve_fit(self.function, x, y)

        for e in enumerate(self.parameters):
            i, param = e
            self.fitted_parameters_lookup[param] = (
                fitted_values[i], np.sqrt(covar[i, i]))

        self.residuals = (
            np.array(y)
            - self.function(np.array(x), *fitted_values))
        print(self.residuals)
        ss_r = np.sum(self.residuals**2)
        ss_total = np.sum((np.array(y) - np.mean(y))**2)
        self.r_square = 1 - (ss_r / ss_total)

        self.fit_completed = True
        if is_print_results:
            self.print_fits()

    def print_fits(self):
        if self.fit_completed is False:
            raise Exception('Fit has not been completed. Call fit()')
        print('print_fits')
        for params, v in self.fitted_parameters_lookup.items():
            fitted_values, uncertainties = v
            print(f'{params}: {fitted_values} +- {uncertainties}')


class Linear(FitHandler):
    def __init__(self):
        self.parameters = ('m', 'b')
        super().__init__(self.function, self.parameters)

    def function(self, x, m, b):
        return m*x + b


class ExponentialDecay(FitHandler):
    def __init__(self):
        self.parameters = ['tau', 'startfrom', 'decayto']
        super().__init__(self.function, self.parameters)

    def function(self, times, tau, startfrom, decayto):
        return startfrom + (
            (decayto - startfrom) *
            (1 - np.exp(-times/tau)))


class GaussianDecay(FitHandler):
    def __init__(self):
        self.parameters = ['tau', 'startfrom', 'decayto']
        super().__init__(self.function, self.parameters)

    def function(self, times, tau, startfrom, decayto):
        return startfrom + (
            (decayto - startfrom) *
            (1 - np.exp(-times**2/(2*tau**2))))


class Diffusion(FitHandler):
    def __init__(self):
        self.parameters = ('D', 'y0')
        super().__init__(self.function, self.parameters)

    def function(self, t, D, y0):
        return np.sqrt(2 * D * (((t + y0)**2) /
                                (2*D)))


class DriftTrackerPolyFit(FitHandler):
    # Migrated from fitter in SD_transitions
    def __init__(self):
        self.parameters = ('x', 'y')
        self.order = 1
        super().__init__(self.function, self.parameters)

    def function(self, x, y):
        '''given two inputs x and y returns a polynomial fit'''
        # If the length of inputs is not sufficient, will avoid
        # errors by decreasing the order of fitting
        # returns highest order as first element
        fit_order = min(self.order, x.size - 1)
        fit = np.polyfit(x, y, deg=fit_order)
        ans = np.zeros(self.order + 1)
        ans[(self.order - fit_order):] = fit
        return ans

    def evaluate(self, fit, x):
        # x: time
        # fit: tuple
        return np.polyval(fit, x)


class SinusoidFit(FitHandler):
    # YWC: Ported from ramsey_scan_wait_time
    def __init__(self):
        self.parameters = ('x', 'y')
        super().__init__(self.function, self.parameters)

    def function(self, x, A, f, phi, C):
        return 0.5 * A * np.sin(2 * np.pi * f * x + phi) + C

    def fit(self, x, y, is_print_results=False):
        self.fit_completed = False
        guess_freq = 2. #1./0.5
        guess_amp = (np.max(y) - np.min(y)) / 2
        guess_phase = 0.
        guess_offset = np.mean(y)
        p0 = [guess_amp, guess_freq, guess_phase, guess_offset]

        fitted_values, _ = curve_fit(self.function, x, y, p0=p0)
        A, f, phi, C = fitted_values

        self.fit_completed = True
        if is_print_results:
            self.print_fits()

        return {
             'amplitude': np.abs(A),
             'frequency': f,
             'phase': phi,
             'offset': C
        }


class LorentzianFit(FitHandler):
    # YWC: Ported from cal_axial_frequency
    def __init__(self):
        self.parameters = ('x', 'y')
        super().__init__(self.function, self.parameters)

    def function(self, x, A, x0, gamma, offset):
        return A * gamma**2 / ((x - x0)**2 + gamma**2) + offset

    def fit(self, x, y,
            expected_height=0.2,
            background_tolerance=0.05,
            r2_threshold=0.95,
            residual_threshold=0.02,
            is_print_results=False):

        x = np.array(x)
        y = np.array(y)

        # Initial parameter guesses
        A_guess = max(y) - min(y)
        x0_guess = x[np.argmax(y)]
        gamma_guess = (x[-1] - x[0]) / 10
        offset_guess = min(y)
        p0 = [A_guess, x0_guess, gamma_guess, offset_guess]

        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            popt, _ = curve_fit(self.function, x, y, p0=p0)

        A, x0, gamma, offset = popt

        # Evaluate fit
        y_fit = self.function(x, *popt)
        residuals = y - y_fit
        ss_res = np.sum(residuals**2)
        ss_tot = np.sum((y - np.mean(y))**2)
        r_squared = 1 - (ss_res / ss_tot)
        fwhm = 2 * gamma

        # Checks:
        if not np.all(np.isfinite(popt)):
            raise ValueError('Non-finite fit parameters.')

        if np.all(y < 0.1):
            raise ValueError('All y-values are below 0.1 — signal likely too weak or absent.')

        return {
            'center': x0,
            'amplitude': A,
            'gamma': gamma,
            'fwhm': fwhm,
            'offset': offset,
            'r_squared': r_squared,
            'residuals': residuals,
        }
