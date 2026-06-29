from core.analysis.fit import DriftTrackerPolyFit
from core.experiment_interface import ExperimentInterface, override
from core.carrier_config import Carrier
from artiq.experiment import (
    BooleanValue, Experiment, EnumerationValue, NumberValue
)
from datasets.sd_tracker_model import SDTrackerModel

import numpy as np
import time


class DriftTrackerHandler(ExperimentInterface, Experiment):
    """
    Experiment interface for the SD drift tracker.

    DriftTrackerHandler registers tracker parameters, stores timestamped line
    center and B-field measurements in SDTrackerModel, updates the live plot
    datasets, and keeps a polynomial fit for evaluating the current carrier
    frequencies.
    """

    model = None

    def set_lines(self, lines):
        """
        Track drift from two measured transition lines.

        Args:
            lines (sequence): Two ``(line_name, frequency)`` pairs.

        Returns:
            tuple|None: ``(t_measure, B, freq)`` when lines are valid, otherwise
            None if the line names are not initialized.

        Raises:
            Exception: If the input does not contain two distinct known
                       transition lines.
        """
        if not len(lines) == 2:
            raise Exception("Please provide measurement for two lines")

        name1, freq1 = lines[0]
        name2, freq2 = lines[1]

        if all(n is None for n in (name1, name2)):
            print('Lines not initialized')
            return
        if any(n not in self.model.sd_transitions.transitions()
               for n in (name1, name2)):
            raise Exception("Lines do not match known transitions")
        if name1 == name2:
            raise Exception(
                "Provided mealines = "
                "sdTracker.get_current_lines(extrapolated_center_frequency) "
                "must be of different lines")
        B, freq = self.model.sd_transitions.energies_to_magnetic_field(
            ((name1, freq1), (name2, freq2)))
        return self.set_measurements_with_bfield_and_line_center(B, freq)

    def set_measurements_with_bfield_and_line_center(self, B, freq):
        """
        Store a B-field and line center measurement for tracking.

        Args:
            B (float): Magnetic field value derived from the measurement.
            freq (float): Line center frequency.

        Returns:
            tuple: ``(t_measure, B, freq)`` written to the tracker model.

        Side effects:
            Appends the current timestamp to the in-memory tracker arrays and
            calls update_model() to mutate datasets, plots, and fit values.
        """

        print('set_measurements_with_bfield_and_line_center', B, freq)

        t_measure = time.mktime(time.gmtime())

        # arrays which contain the time when the measurement was taken
        self.t_measure_B = np.append(self.model.t_measure_B, t_measure)
        self.t_measure_line_center = np.append(
            self.model.t_measure_line_center, t_measure)

        results = t_measure, B, freq
        self.update_model(results)
        return results

    @override
    def exp_parameters(self):
        """
        Register drift tracker datasets and GUI parameters.

        Creates the SDTrackerModel, initializes persistent datasets for
        top-level experiments, and registers the line, frequency, B-field,
        line center, removal, and fitting controls used by analyze().
        """
        # Model initialization
        self.model = SDTrackerModel(self)
        if not self.is_subsequence:
            print('init dataset drift tracker')
            self.model.init_datasets(np.int32(1e2))

        self.lines = Carrier.carrier_types
        self.initial_frequencies = [-30.8372e6, -34.55e6]

        self.pm.register_parameter('line_1',
                                   EnumerationValue(self.lines,
                                                    default=self.lines[0]))
        self.pm.register_parameter('frequency_1',
                                   NumberValue(
                                       default=self.initial_frequencies[0],
                                       precision=7,
                                       step=1e2,
                                       unit='kHz',
                                       type='float'))

        self.pm.register_parameter('line_2',
                                   EnumerationValue(self.lines,
                                                    default=self.lines[-1]))
        self.pm.register_parameter('frequency_2',
                                   NumberValue(
                                       default=self.initial_frequencies[-1],
                                       precision=7,
                                       step=1e2,
                                       unit='kHz'))

        self.pm.register_parameter('magnetic_field',
                                   NumberValue(4253.775e-7, 'mGauss',
                                               precision=7,
                                               scale=1.e-7,
                                               type='float'))

        self.pm.register_parameter('line_center',
                                   NumberValue(-29.4315885e6, 'kHz',
                                               precision=7,
                                               type='float'))

        self.pm.register_parameter('is_use_magnetic_field_with_line_center',
                                   BooleanValue(True))
        self.pm.register_parameter('remove_index',
                                   NumberValue(default=0, step=1))
        self.pm.register_parameter('use_remove_index', BooleanValue(False))
        self.pm.register_parameter('moving_window_size',
                                   NumberValue(default=30, step=1))
        self.pm.register_parameter('last_number_of_points_for_fit',
                                   NumberValue(default=0, step=1))

    @override
    def analyze(self):
        """
        Apply the selected drift tracker update after an experiment.

        If use_remove_index is enabled, removes the selected point and refreshes
        the fit and plot datasets. Otherwise, records either the explicit
        B-field/line-center values or the pair of measured transition lines.
        """
        if self.is_subsequence:
            return

        if not self.model.exists('center_frequencies'):
            if not self.is_subsequence:
                self.model.init_datasets(np.int32(1e6))
        try:
            center_frequencies = self.model.get_dataset(
                f'{self.model.namespace}.center_frequencies', archive=False)
            B_field = self.model.get_dataset(
                f'{self.model.namespace}.B_field', archive=False)
            T_measure = self.model.get_dataset(
                f'{self.model.namespace}.T_measure', archive=False)
            last_indexes = np.where(center_frequencies != 0)[0]
        except Exception:
            pass

        if self.use_remove_index:
            try:
                last_index = last_indexes[-1]
            except Exception:
                last_index = None
                print('Empty, Unable to remove')
                return
            if self.remove_index > last_index:
                print('Storage has less elements')
                return

            self.remove_index = int(self.remove_index)

            new_T_measure = np.delete(T_measure, [self.remove_index])
            new_B_field = np.delete(B_field, [self.remove_index])
            new_center_frequencies = np.delete(
                center_frequencies, [self.remove_index])

            self.model.set('center_frequencies', new_center_frequencies)
            self.model.set('B_field', new_B_field)
            self.model.set('T_measure', new_T_measure)

            # Update Fit
            self.fit()

            # Need add update plot option
            print('Remove index option used. No-op on plotting or storing')
            self.model.mutate_plot(self.remove_index,
                                   new_T_measure,
                                   new_center_frequencies,
                                   is_remove=True)
            return

        if self.is_use_magnetic_field_with_line_center:
            arg = (self.magnetic_field, self.line_center)
            self.set_measurements_with_bfield_and_line_center(*arg)
        else:
            arg = (
                (self.line_1, self.frequency_1),
                (self.line_2, self.frequency_2),
            )
            self.set_lines(arg)

    def update_model(self, results):
        """
        Write a tracker measurement into datasets and refresh derived data.

        Args:
            results (tuple): ``(t_measure, B, freq)`` measurement values.

        Side effects:
            Mutates center_frequencies, B_field, T_measure, plot datasets, and
            the saved fit parameters.
        """
        # EP JUST COPYING OLD ANALYZE FUNC. Not sure about code

        # Get the datasets
        if not self.model.exists('center_frequencies'):
            if not self.is_subsequence:
                self.model.init_datasets(np.int32(1e6))
        try:
            center_frequencies = self.model.get_dataset(
                f'{self.model.namespace}.center_frequencies', archive=False)
            B_field = self.model.get_dataset(
                f'{self.model.namespace}.B_field', archive=False)
            T_measure = self.model.get_dataset(
                f'{self.model.namespace}.T_measure', archive=False)
        except Exception:
            pass

        print('UPDATING MODEL DRIFT TRACKER', results)

        t_measure, B, freq = results

        index = np.where(center_frequencies == 0)[0]
        insert_index = index[0]
        center_frequencies[insert_index] = freq
        B_field[insert_index] = B
        T_measure[insert_index] = t_measure

        print('setting datasets')
        # Set datasets and plot
        self.model.set('center_frequencies', center_frequencies)
        self.model.set('B_field', B_field)
        self.model.set('T_measure', T_measure)
        self.model.mutate_plot(insert_index, t_measure, freq)

        # Update Fit
        print('doing fit')
        self.fit()

    def fit(self):
        """
        Fit stored line center measurements.

        Uses the populated entries in center_frequencies and T_measure to
        compute the current DriftTrackerPolyFit coefficients. If there are no
        measurements, stores a zero fit.

        Side effects:
            Sets the model's fit dataset and refreshes current carrier values.
        """
        try:
            center_frequencies = self.model.get_dataset(
                f'{self.model.namespace}.center_frequencies', archive=False)
            T_measure = self.model.get_dataset(
                f'{self.model.namespace}.T_measure', archive=False)
            last_index = np.where(center_frequencies != 0)[0]
            print('Last index', last_index)
            if len(last_index):
                last_index = last_index[-1]
            else:
                self.model.set('fit', (0.0, 0.0))

                # TEST
                print('center frequency test: ',
                      self.evaluate_center_frequency())
                self.get_current_carriers()

                return
        except Exception:
            raise

        last_index = last_index+1
        print('last_index', last_index)
        print(T_measure, center_frequencies)
        t_measure_values = T_measure[:last_index]
        line_center_values = center_frequencies[:last_index]

        # Fit and store
        # Check: ignore initialization values
        print('Fitting with:', t_measure_values, line_center_values)
        fit_handler = DriftTrackerPolyFit()
        fit_values = fit_handler.function(t_measure_values, line_center_values)
        self.model.set('fit', fit_values)

        # TEST:
        print('center frequency test: ', self.evaluate_center_frequency())
        self.get_current_carriers()

    def evaluate_center_frequency(self):
        """
        Evaluate the current line center from the stored fit.

        Returns:
            float: Extrapolated line center frequency at the current UTC time.
        """
        fit_handler = DriftTrackerPolyFit()
        current_time = time.mktime(time.gmtime())
        if self.model.exists('fit'):
            fit_values = self.model.get('fit')
            print('Fit values', fit_values)

        extrapolated_center_frequency = fit_handler.evaluate(
            fit_values, current_time)

        print('extrapolated', extrapolated_center_frequency, current_time)
        return extrapolated_center_frequency

    def get_current_carriers(self):
        """
        Calculate current carrier frequencies from the latest tracker state.

        Returns:
            dict: Mapping of carrier transition names to frequencies. Returns
            an empty dict when the tracker has no stored B-field measurement.
        """
        B_field = self.model.get_dataset(f'{self.model.namespace}.B_field',
                                         archive=False)

        last_indexes = np.where(B_field != 0)[0]
        try:
            last_index = last_indexes[-1]
        except Exception:
            self.logger.error('Drift tracker empty!')
            return dict()

        magnetic_field = B_field[last_index]
        center_frequency = self.evaluate_center_frequency()

        lines = {}
        carriers = self.model.sd_transitions.get_transition_energies(
            magnetic_field, center_frequency)

        for name, freq in carriers:
            lines[name] = freq
        print('get_current_carriers.lines', lines)

        return lines

    def plot(self, sdTracker, moving_window_size):
        """
        Populate live plot datasets from cached drift tracker data.

        Args:
            sdTracker: Tracker object containing cached time and line center
                       arrays.
            moving_window_size (int): Number of recent points to display.

        Side effects:
            Mutates the plot datasets through SDTrackerModel.mutate_plot().
        """
        # TODO: Draw extrapolate line
        start_i = 0
        n_points = len(sdTracker.t_measure_line_center)

        if n_points >= moving_window_size:
            start_i = n_points - moving_window_size

        # Make plots start at 0 and base it on first value in the cached file
        plot_scale_offset = sdTracker.t_measure_line_center[0]
        for i in range(moving_window_size):
            self.model.mutate_plot(
                i,
                sdTracker.t_measure_line_center[start_i]-plot_scale_offset,
                sdTracker.line_center[start_i])
            start_i += 1

            if start_i in (len(sdTracker.t_measure_line_center),
                           len(sdTracker.line_center)):
                break

    def remove_point(self, index):
        """
        Remove a stored drift tracker point by index.

        Args:
            index (int): Measurement index to delete from the stored arrays.

        Side effects:
            Sets updated center_frequencies, B_field, and T_measure datasets,
            recomputes the fit, and updates the live plot datasets.
        """
        try:
            center_frequencies = self.model.get_dataset(
                f'{self.model.namespace}.center_frequencies', archive=False)
            B_field = self.model.get_dataset(
                f'{self.model.namespace}.B_field', archive=False)
            T_measure = self.model.get_dataset(
                f'{self.model.namespace}.T_measure', archive=False)
            last_indexes = np.where(center_frequencies != 0)[0]
        except Exception:
            pass

        try:
            last_index = last_indexes[-1]
        except Exception:
            last_index = None
            print('Empty, Unable to remove')
            return

        if index > last_index:
            print('Storage has less elements')
        if last_index == 0:
            print('Storage has just one element!')
            return

        new_T_measure = np.delete(T_measure, [index])
        new_B_field = np.delete(B_field, [index])
        new_center_frequencies = np.delete(center_frequencies, [index])

        self.model.set('center_frequencies', new_center_frequencies)
        self.model.set('B_field', new_B_field)
        self.model.set('T_measure', new_T_measure)

        # Update Fit
        self.fit()

        # Need add update plot option
        print('Remove index option used. No-op on plotting or storing')
        self.model.mutate_plot(index, new_T_measure, new_center_frequencies,
                               is_remove=True)
        return
