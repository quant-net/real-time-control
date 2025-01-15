from datasets.model import *
from math import *

import inspect
import numpy as np
import sys


class BadFit(Exception):
    pass


class CantFit(Exception):
    pass


class FitModel(Model):
    mirror = True
    validation_errors = {}
    valid = True
    validators = {}
    fit_map = {}

    def _get_fit_classes(self):
        fit_module_import = 'core.analysis.fit'
        fit_classes = {}

        fit_module_attr = inspect.getmembers(
            sys.modules["core.analysis.fit"], inspect.isclass)
        for fit_module_class_name, attr in fit_module_attr:
            if fit_module_class_name != 'FitHandler':
                fit_classes[fit_module_class_name] = attr
        print('test', fit_classes)
        return fit_classes

    def fit_data(self, logger, fit_function, args={}, hold=None,
                 guess={}, yerr=None, man_bounds={}, man_scale={}):
        """Fit data in x and y to self.fit_function"""

        fit_classes = self._get_fit_classes()
        capitalized_fit_function = fit_function.capitalize()
        if capitalized_fit_function not in fit_classes.keys():
            return

        try:
            print('!!!#', capitalized_fit_function)

            if capitalized_fit_function == 'Linear':
                for k, v in args.items():
                    if k in ('x', 'y'):
                        setattr(self, k, v)

                results = fit_classes.get(capitalized_fit_function)().fit(
                    self.x, self.y, is_print_results=True)

            elif capitalized_fit_function in (
                    'ExponentialDecay', 'GaussianDecay'):
                for k, v in args.items():
                    if k in ('times', 'tau', 'startfrom', 'decayto'):
                        setattr(self, k, v)

                results = fit_classes.get(capitalized_fit_function)().fit(
                    self.times, self.tau, self.startfrom,
                    self.decayto, is_print_results=True)

            elif capitalized_fit_function in ('Diffusion'):
                for k, v in args.items():
                    if k in ('t', 'D', 'y0'):
                        setattr(self, k, v)

                results = fit_classes.get(capitalized_fit_function)().fit(
                    self.t, self.D, self.y0, is_print_results=True)

        except Exception as e:
            print('!!!@!')
            raise e

        # # make sure x & y are numpy arrays
        # x = np.array(x)
        # y = np.array(y)
        # # -- fit the data
        # guess = guess or {}  # if guess is None
        # self.fit = Fit(x, y, fit_function, yerr)
        # self.fit.fit_data(hold=hold, man_guess=guess,
        #                   man_bounds=man_bounds, man_scale=man_scale)

        # # fitline in original order of x
        # self.fit.fitline_orig = self.fit.func.value(x, *self.fit.popt)

        # # -- map params
        # FitModel.map(self)

        # # -- regression analysis
        # """Regression analysis"""
        # self.fit.reg_err = round(FitModel.reg_err(y, self.fit.fitline), 3)
        # self.fit.r2 = round(FitModel.r2(y, self.fit.fitline), 3)

        # self.fit.fitresults['analysis'] = {
        #     'reg_err': self.fit.reg_err,
        #     'r2': self.fit.r2
        # }

    def map(self):
        """Map fit function parameter names to more descriptive
           names (e.g. for dataset names)
        """
        if self.fit_map:
            for name in self.fit_map:
                mapped = self.fit_map[name]
                self.fit.fitresults[mapped] = self.fit.fitresults[name]
                self.fit.fitresults[mapped + "_err"] = self.fit.fitresults[
                    name + "_err"]

    def pre_validate(self, series, validators=None):
        """Validate data is acceptable to fit"""
        self.validation_errors = {}
        self.valid = True
        if validators is None:
            return True
        for field, rules in validators.items():
            for method, args in rules.items():
                value = series[field]
                self.valid = self._call_validation_method(
                    method, field, value, args)
                if not self.valid:
                    raise CantFit(self.validation_errors[field])
        return True

    def validate(self, validators=None):
        """Validate fit was successful"""

        self.validation_errors = {}
        self.valid = True

        if validators is None:
            return True

        for field, rules in validators.items():
            fields = field.split(".")
            for method, args in rules.items():
                value = self.fit.fitresults
                ok = True
                for f in fields:
                    if f in value:
                        value = value[f]
                    else:
                        warn_msg = f("Validation skipped, {field} is "
                                     "not in fitresults")
                        self.logger.warning(warn_msg)
                        ok = False
                        break
                if ok:
                    self.valid = self._call_validation_method(
                        method, field, value, args)
                    if not self.valid:
                        raise BadFit(self.validation_errors[field])
        return True

    def simulate(self, x, noise_level=0, simulation_args = None):
        if simulation_args is None:
            try:
                simulation_args = self.simulation_args
            except(NotImplementedError):
                simulation_args = self.fit_function.simulation_args()
        value = self.fit_function.value(x, **simulation_args)

        # convert expectation value to quantized value
        f = floor(value)
        c = ceil(value)
        if np.random.random() > (value - f):
            value = f
        else:
            value = c

        noise = (2.0 * np.random.random() - 1.0) * noise_level
        return int(abs(value + noise))

    @staticmethod
    def reg_err(y, fitline):
        """Calculate the standard error in the regression"""
        y = y[~np.isnan(y)]
        # N = len(y)
        # return S

    @staticmethod
    def r2(y, fitline):
        """Calculate the coefficient of determination (R^2)"""
        y = y[~np.isnan(y)]
        ss_res = np.sum((y - fitline)**2)     # residual sum of squares
        ss_tot = np.sum((y - np.mean(y))**2)  # total sum of squares
        r2 = 1 - ss_res / ss_tot
        return r2
