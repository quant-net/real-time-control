from datasets.scan_framework.model import Model
from math import ceil, floor

import core.analysis.fit as fit_module
import inspect
import numpy as np
import sys

__author__ = 'Elia Perego, You-Wei Cheah'


class BadFit(Exception):
    """
    Raised when a fit was successfully performed but the results failed
    post-fit validation (e.g. a fitted parameter is outside acceptable bounds).
    """
    pass


class CantFit(Exception):
    """
    Raised when the input data fails pre-fit validation and the fit cannot
    be attempted (e.g. insufficient data points, all-zero array).
    """
    pass


class FitModel(Model):
    """
    Dataset model extension providing curve fitting, validation, and simulation
    capabilities for scan result data.

    FitModel wraps a collection of fit classes discovered dynamically from the
    core.analysis.fit module and exposes a unified interface for fitting scan
    data, validating inputs and outputs, mapping parameter names, and simulating
    noisy data from a fit function.

    Supported fit types are determined at runtime by inspecting the fit module.
    Each fit type has its own argument signature handled explicitly in fit_data().

    Class attributes:
        mirror (bool):              If True, datasets are mirrored to the mirror namespace.
        validation_errors (dict):   Populated with field-level error messages when
                                    pre_validate() or validate() fails.
        valid (bool):               Set to False if any validation check fails.
        validators (dict):          Default validator rules mapping field names to
                                    validation method/argument pairs.
        fit_map (dict):             Mapping from fit parameter names to more descriptive
                                    dataset names. Applied by map() after a successful fit.

    Inherits:
        Model: Base dataset model providing namespace binding, dataset initialisation,
               mutation, and retrieval primitives.
    """

    mirror = True
    validation_errors = {}
    valid = True
    validators = {}
    fit_map = {}

    def _get_fit_classes(self):
        """
        Discover and return all fit classes defined in the core.analysis.fit module.

        Inspects the fit module for all classes, excluding 'FitHandler', and returns
        them as a dictionary keyed by class name. This allows fit_data() to resolve
        a fit function name to its implementation at runtime without hardcoding imports.

        Returns:
            dict[str, type]: Mapping of class name to class object for all fit
                             classes found in core.analysis.fit.
        """
        fit_classes = {}
        fit_module_attr = inspect.getmembers(
            sys.modules[fit_module.__name__], inspect.isclass)
        for fit_module_class_name, attr in fit_module_attr:
            if fit_module_class_name != 'FitHandler':
                fit_classes[fit_module_class_name] = attr
        return fit_classes

    def fit_data(self, logger, fit_function, args={}, hold=None,
                 guess={}, yerr=None, man_bounds={}, man_scale={}):
        """
        Fit scan data using the specified fit function.

        Resolves the fit function name to a class in core.analysis.fit, extracts
        the relevant arguments from args, and delegates to the fit class's fit()
        method. The fit function name is case-insensitive (capitalised internally).

        If the fit function name is not found in the available fit classes,
        the method returns silently without raising an error.

        Supported fit functions and their expected args keys:

            Linear:
                x (array-like): x-axis data.
                y (array-like): y-axis data.

            ExponentialDecay, GaussianDecay:
                times     (array-like): Time values.
                tau       (float):      Decay time constant.
                startfrom (float):      Initial value of the decay.
                decayto   (float):      Asymptotic value of the decay.

            Diffusion:
                t  (array-like): Time values.
                D  (float):      Diffusion coefficient.
                y0 (float):      Initial value.

        Args:
            logger:                 Logger instance (currently unused internally,
                                    reserved for future error reporting).
            fit_function (str):     Name of the fit function to use (case-insensitive).
            args (dict):            Keyword arguments passed to the fit class,
                                    filtered to only those relevant to the fit type.
            hold (any):             Reserved for future use (held parameters).
            guess (dict):           Initial parameter guesses (reserved for future use).
            yerr (array-like|None): y-axis error values (reserved for future use).
            man_bounds (dict):      Manual parameter bounds (reserved for future use).
            man_scale (dict):       Manual parameter scales (reserved for future use).

        Raises:
            Exception: Re-raises any exception thrown by the underlying fit class.
        """
        fit_classes = self._get_fit_classes()
        capitalized_fit_function = fit_function.capitalize()
        if capitalized_fit_function not in fit_classes.keys():
            return

        try:
            if capitalized_fit_function == 'Linear':
                for k, v in args.items():
                    if k in ('x', 'y'):
                        setattr(self, k, v)
                fit_classes.get(capitalized_fit_function)().fit(
                    self.x, self.y, is_print_results=True)

            elif capitalized_fit_function in ('ExponentialDecay', 'GaussianDecay'):
                for k, v in args.items():
                    if k in ('times', 'tau', 'startfrom', 'decayto'):
                        setattr(self, k, v)
                fit_classes.get(capitalized_fit_function)().fit(
                    self.times, self.tau, self.startfrom,
                    self.decayto, is_print_results=True)

            elif capitalized_fit_function in ('Diffusion'):
                for k, v in args.items():
                    if k in ('t', 'D', 'y0'):
                        setattr(self, k, v)
                fit_classes.get(capitalized_fit_function)().fit(
                    self.t, self.D, self.y0, is_print_results=True)

        except Exception as e:
            print('!!!@!')
            raise e

    def map(self):
        """
        Apply fit_map to alias fit result parameter names.

        For each entry in fit_map, copies the fit result value and its associated
        error from the original parameter name to the mapped (descriptive) name
        in fit.fitresults. This allows downstream code to reference results by
        meaningful names rather than generic fit parameter labels (e.g. 'a', 'b').

        Has no effect if fit_map is empty.

        Side effects:
            Adds mapped keys and their '_err' counterparts to self.fit.fitresults.
        """
        if self.fit_map:
            for name in self.fit_map:
                mapped = self.fit_map[name]
                self.fit.fitresults[mapped] = self.fit.fitresults[name]
                self.fit.fitresults[mapped + "_err"] = self.fit.fitresults[
                    name + "_err"]

    def pre_validate(self, series, validators=None):
        """
        Validate input data before attempting a fit.

        Iterates over the provided validator rules and applies each validation
        method to the corresponding field in series. If any check fails,
        validation_errors is populated and CantFit is raised immediately,
        preventing the fit from being attempted on bad input data.

        Args:
            series (dict):          Data series to validate, keyed by field name.
            validators (dict|None): Validation rules of the form:
                                        {field: {method_name: args}}.
                                    If None, validation is skipped and True is returned.

        Returns:
            bool: True if all validation checks pass.

        Raises:
            CantFit: If any validation check fails, with the error message for
                     the failing field.

        Side effects:
            Resets validation_errors and valid before each call.
            Populates validation_errors[field] on failure.
            Sets self.valid to False on failure.
        """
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
        """
        Validate fit results after a fit has been performed.

        Iterates over the provided validator rules and applies each validation
        method to the corresponding field in self.fit.fitresults. Nested fields
        are accessed using dot notation (e.g. 'analysis.r2'). If a field is not
        found in fitresults, validation for that field is skipped with a warning.
        If any check fails, validation_errors is populated and BadFit is raised.

        Args:
            validators (dict|None): Validation rules of the form:
                                        {field: {method_name: args}}.
                                    Field names support dot notation for nested
                                    fitresults keys. If None, validation is skipped
                                    and True is returned.

        Returns:
            bool: True if all validation checks pass.

        Raises:
            BadFit: If any validation check fails, with the error message for
                    the failing field.

        Side effects:
            Resets validation_errors and valid before each call.
            Populates validation_errors[field] on failure.
            Sets self.valid to False on failure.
            Logs a warning if a validated field is absent from fitresults.
        """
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

    def simulate(self, x, noise_level=0, simulation_args=None):
        """
        Simulate a noisy measurement from the fit function at a given x value.

        Evaluates the fit function at x using simulation_args, quantises the
        result to the nearest integer by probabilistic rounding (preserving the
        expectation value), and adds uniform random noise scaled by noise_level.

        Probabilistic quantisation:
            Given a real-valued expectation v, the result is rounded down to
            floor(v) with probability (1 - (v - floor(v))) and up to ceil(v)
            with probability (v - floor(v)), ensuring E[result] = v.

        Args:
            x (float|array-like):           x value(s) at which to evaluate the fit function.
            noise_level (float):            Half-width of the uniform noise added to the
                                            quantised result. Default 0 (no noise).
            simulation_args (dict|None):    Keyword arguments passed to fit_function.value().
                                            If None, attempts to use self.simulation_args,
                                            falling back to fit_function.simulation_args().

        Returns:
            int: Simulated quantised measurement value, always non-negative.
        """
        if simulation_args is None:
            try:
                simulation_args = self.simulation_args
            except NotImplementedError:
                simulation_args = self.fit_function.simulation_args()
        value = self.fit_function.value(x, **simulation_args)

        # Probabilistically round to the nearest integer to preserve expectation value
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
        """
        Calculate the standard error of the regression.

        NaN values are excluded from the calculation before computing the error.

        Args:
            y (array-like):       Observed data values.
            fitline (array-like): Fitted values at the same x positions as y.

        Returns:
            None: Implementation is incomplete; no value is currently returned.

        Note:
            This method is a stub. The computation is not yet implemented.
        """
        y = y[~np.isnan(y)]

    @staticmethod
    def r2(y, fitline):
        """
        Calculate the coefficient of determination (R²) for a fit.

        Measures the proportion of variance in y explained by the fit. A value
        of 1.0 indicates a perfect fit; values closer to 0 indicate the fit
        explains little of the variance. NaN values are excluded before
        computing the statistic.

        R² is computed as:
            R² = 1 - SS_res / SS_tot

        where:
            SS_res = Σ(y - fitline)²   (residual sum of squares)
            SS_tot = Σ(y - mean(y))²   (total sum of squares)

        Args:
            y (array-like):       Observed data values.
            fitline (array-like): Fitted values at the same x positions as y.

        Returns:
            float: R² value, typically in the range [0, 1]. Can be negative
                   if the fit is worse than a horizontal mean line.
        """
        y = y[~np.isnan(y)]
        ss_res = np.sum((y - fitline)**2)
        ss_tot = np.sum((y - np.mean(y))**2)
        r2 = 1 - ss_res / ss_tot
        return r2
