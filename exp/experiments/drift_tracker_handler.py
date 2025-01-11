from core.experiment_interface import ExperimentInterface, reimplement
from experiments.carrier_config import Carrier
from artiq.experiment import (
    BooleanValue, Experiment, NumberValue, EnumerationValue,
    kernel, delay)
from artiq.language.units import ms
from artiq.language.core import now_mu

from core.analysis.fit import DriftTrackerPolyFit
from core.analysis.SD_transitions import fitter
from datasets.new_sd_tracker_model import SDTrackerModel

import numpy as np
import time


class DriftTrackerHandler(ExperimentInterface, Experiment):

    model = None

    def set_lines(self, lines):
        '''takes the names and frequencies of two lines and performs tracking'''
        if not len(lines) == 2:
            raise Exception("Please provide measurement for two lines")

        name1, freq1 = lines[0]
        name2, freq2 = lines[1]
        print('transitions', self.model.sd_transitions.transitions())
        print(name1, name2)
        if all(n is None for n in (name1, name2)):
            print('Lines not initialized')
            return
        if any(n not in self.model.sd_transitions.transitions() for n in (name1, name2)):
            raise Exception("Lines do not match known transitions")
        if name1 == name2:
            raise Exception("Provided mealines = sdTracker.get_current_lines(extrapolated_center_frequency)surements must be of different lines")
        B, freq = self.model.sd_transitions.energies_to_magnetic_field( ( (name1,freq1),(name2,freq2) ))
        return self.set_measurements_with_bfield_and_line_center(B, freq)

    def set_measurements_with_bfield_and_line_center(self, B, freq):
        '''takes the Bfield and the line center and sets up tracking'''

        t_measure = time.mktime(time.gmtime())

        # arrays which contain the time when the measurement was taken
        self.t_measure_B = np.append(self.model.t_measure_B , t_measure)
        self.t_measure_line_center = np.append(self.model.t_measure_line_center, t_measure)
        return t_measure, B, freq

    @reimplement
    def exp_parameters(self):
        # Model initialization
        self.model = SDTrackerModel(self)
        if not self.is_subsequence:
            self.model.init_datasets(np.int32(1e2))

        self.lines = Carrier.carrier_cache
        self.initial_frequencies = [-30.8372e6, -34.55e6]
        # self.model.get_dataset('initial_frequencies')

        self.pm.register_parameter('line_1', EnumerationValue(self.lines,
                                                             default=self.lines[0]))

        self.pm.register_parameter('frequency_1', NumberValue(default=self.initial_frequencies[0],
                                                            unit='kHz',
                                                                step=1e2,
                                                                type='float', precision=7))

        self.pm.register_parameter('line_2', EnumerationValue(self.lines,
                                                             default=self.lines[-1]))

        self.pm.register_parameter('frequency_2', NumberValue(default=self.initial_frequencies[-1],
                                                                precision=7,
                                                                step=1e2,
                                                                unit='kHz'))

        self.pm.register_parameter('magnetic_field', NumberValue(4253.775e-7, 'mGauss', scale=1.e-7,
                                                                 type='float', precision=7))

        self.pm.register_parameter('line_center', NumberValue(-29.4315885e6, 'kHz',
                                                                   type='float', precision=7))

        self.pm.register_parameter('is_use_magnetic_field_with_line_center', BooleanValue(True))



        self.pm.register_parameter('remove_index', NumberValue(default=0, step=1))
        self.pm.register_parameter('use_remove_index', BooleanValue(False))


        self.pm.register_parameter('moving_window_size', NumberValue(default=30,
                                                                step=1))

        self.pm.register_parameter('last_number_of_points_for_fit', NumberValue(default=0, step=1))

        # moving_window_size = int(self.moving_window_size)


        # B_field = self.model.get_dataset(f'{self.model.namespace}.B_field')
        # print('test', B_field)
        # self.model.set('B_field', self.model.t_measure_B)

    @reimplement
    def analyze(self):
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
        except:
            pass

        if self.use_remove_index:
            try:
                last_index = last_indexes[-1]
            except:
                last_index = None
                print('Empty, Unable to remove')
                return
            if self.remove_index > last_index:
                print('Storage has less elements')
                return

            self.remove_index = int(self.remove_index)

            new_T_measure = np.delete(T_measure, [self.remove_index])
            new_B_field = np.delete(B_field, [self.remove_index])
            new_center_frequencies = np.delete(center_frequencies, [self.remove_index])

            # B_field = np.concatenate(B_field[
            #     0:self.remove_index], B_field[self.remove_index+1:])
            # T_measure = np.concatenate(T_measure[
            #     0:self.remove_index], T_measure[self.remove_index+1:])
            # center_frequencies = np.concatenate(center_frequencies[
            #     0:self.remove_index], center_frequencies[self.remove_index+1:])


            self.model.set('center_frequencies', new_center_frequencies)
            self.model.set('B_field', new_B_field)
            self.model.set('T_measure', new_T_measure)

            # Need add update plot option
            print('Remove index option used. No-op on plotting or storing')
            self.model.mutate_plot(self.remove_index, new_T_measure, new_center_frequencies,
                                   is_remove=True)
            return

        if self.is_use_magnetic_field_with_line_center:
            arg = (self.magnetic_field, self.line_center)
            results = self.set_measurements_with_bfield_and_line_center(*arg)
        else:
            arg = (
                (self.line_1, self.frequency_1),
                (self.line_2, self.frequency_2),
            )
            results = self.set_lines(arg)

        t_measure, B, freq = results

        try:
            last_index = last_indexes[-1]
        except:
            last_index = None

        index = np.where(center_frequencies == 0)[0]
        insert_index = index[0]
        center_frequencies[insert_index] = freq
        B_field[insert_index] = B
        T_measure[insert_index] = t_measure

        # Set datasets and plot
        self.model.set('center_frequencies', center_frequencies)
        self.model.set('B_field', B_field)
        self.model.set('T_measure', T_measure)

        last_index = insert_index+1
        print(insert_index, last_index)

        t_measure_values = T_measure[:last_index]
        line_center_values = center_frequencies[:last_index]

        print('last', t_measure_values)

        print(len(t_measure_values), len(line_center_values))
        # Fit and store
        # Check: ignore initialization values
        print('Fitting with:', t_measure_values, line_center_values)
        fit_handler = DriftTrackerPolyFit()
        fit_values = fit_handler.function(t_measure_values, line_center_values)
        self.model.set('fit', fit_values)
        self.model.mutate_plot(insert_index, t_measure, freq)

    def evaluate_center_frequency(self):
        fit_handler = DriftTrackerPolyFit()
        current_time = time.mktime(time.gmtime())
        if self.model.exists('fit'):
            fit_values = self.model.get('fit')
            print('Fit values', fit_values)

        # print(fit_values, current_time)
        extrapolated_center_frequency = fit_handler.evaluate(fit_values, current_time)

        print('extrapolated', extrapolated_center_frequency)
        return extrapolated_center_frequency


    def get_current_carriers(self):

        B_field = self.model.get_dataset(f'{self.model.namespace}.B_field',archive=False)

        last_indexes = np.where(B_field != 0)[0]
        try:
            last_index = last_indexes[-1]
        except:
            last_index = None

        magnetic_field = B_field[last_index]
        center_frequency = self.evaluate_center_frequency()


        lines = {}

        carriers = self.model.sd_transitions.get_transition_energies(magnetic_field, center_frequency)

        for name, freq in carriers:
            lines[name] = freq
        print(lines)
        return lines



        # lines = sdTracker.get_current_lines(extrapolated_center_frequency)

        # carrier_cache = {'S+1/2D-3/2':'carrier_0',
        #     'S-1/2D-5/2':'carrier_1',
        #     'S+1/2D-1/2':'carrier_2',
        #     'S-1/2D-3/2':'carrier_3',
        #     'S+1/2D+1/2':'carrier_4',
        #     'S-1/2D-1/2':'carrier_5',
        #     'S+1/2D+3/2':'carrier_6',
        #     'S-1/2D+1/2':'carrier_7',
        #     'S+1/2D+5/2':'carrier_8',
        #     'S-1/2D+3/2':'carrier_9'}

        # for line in lines:
        #     t, l = line
        #     setattr(self,  carrier_cache[t], l)

        # # DEBUG
        # for n in range(9):
        #     print(getattr(self, f'carrier_{n}', 0))


    def plot(self, sdTracker, moving_window_size):
        #TODO: Draw extrapolate line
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






    @kernel
    def sequence(self):
        self.core.break_realtime()
