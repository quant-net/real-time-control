from core.experiment_interface import ExperimentInterface
from artiq.coredevice.exceptions import RTIOOverflow
from artiq.language.scan import Scannable, RangeScan, NoScan
from artiq.language.units import ms, ns
from artiq.experiment import delay, kernel, now_mu, portable, rpc
from subsequences.ion_storage import IonStorage
from subsequences.turn_off_all import TurnOffAll
from time import time
import numpy as np

__author__ = 'Elia Perego, You-Wei Cheah'


class Scan(ExperimentInterface):
    """
    Base class for scan-style experiments.

    Scan loads one scannable parameter, iterates over scan values and shots on
    the core device, runs callback hooks around each stage, and optionally
    mutates datasets after each scan point.
    """

    enable_mutating = True
    enable_timing = True
    enable_turn_off_all = True
    enable_ion_storage = True
    enable_line_triggering = False

    def initialize_experiment(self, *args, **kwargs):
        """Initialize scan bookkeeping before build()."""
        self._ready_to_run = False
        self._idx_scan = np.int32(0)
        self._scan_key = None
        self._n_scan_values = np.int32(0)
        self.n_shots = np.int32(0)
        self._scannable = []

    def exp_devices(self):
        """Register devices used by the base scan implementation."""
        self.dm.register_device('line_trigger')

    def exp_sequences(self):
        """Register always-available scan support subsequences."""
        # Register sequences always available in an experiment
        self.register_sequence(IonStorage(self))
        self.register_sequence(TurnOffAll(self))

    def exp_prepare(self):
        """
        Prepare scan values, shot storage, and dataset dimensions.

        Side effects:
            Saves registered parameters, loads scan values for top-level scans,
            sets n_x_values, validates n_shots, and creates per-point local
            result storage.
        """
        # Not working with reimplement, doing this for now
        super().exp_prepare()
        self.logger.info('Preparing scan')

        # Load scannables only if it's the top most experiment
        if not self.is_subsequence:
            if not self._load_scan_values():
                self._is_prepared = False
                return
            self.logger.info('loaded scan values')

        if getattr(self.root, '_n_scan_values', 0) <= 0:
            self.logger.warning('No values to scan over')
            self._is_prepared = False
            return
        else:
            # Associate the number of scan values to the number of x values
            # for all the datasets defined
            self.n_x_values = self._n_scan_values

        if getattr(self.root, 'n_shots', 0) <= 0:
            self.logger.warning(
                'Set n_shots (n experiments per scan value) to scan')
            self._is_prepared = False
            return

        # Create a local 1d array where to save counts for a single scan value.
        self._single_scan_value_data = np.zeros(self.n_shots, dtype=np.int32)
        self.logger.info('created local data storage for single scan value')

    def run(self):
        """
        Execute the scan lifecycle.

        Side effects:
            Calls run_before_scan(), iterates all scan values, then calls
            run_after_scan().
        """
        self.logger.info('Scan here')
        if not self._is_prepared:
            self.logger.warning('Experiment not ready to run')
            return

        self.logger.info('Starting experiment')

        if self.enable_timing:
            self._profile_times = {'before_compile': time()}

        # Callback
        self.logger.info('Running run_before_scan()')
        self.run_before_scan()

        # Run the scan
        self.logger.info('Running scan...')
        self._run_scan_values()
        self.logger.info('Scan completed')

        # Callback
        self.logger.info('Running run_after_scan()')
        self.run_after_scan()
        self.logger.error('Completed')

    @kernel
    def _run_scan_values(self):
        """
        Run all loaded scan values on the core device.

        Side effects:
            Resets the core, initializes devices, runs each scan point, resets
            the scan index, and optionally returns the system to ion storage.
        """
        n_scan_values = self._n_scan_values
        scan_values = self.scan_values
        n_shots = self.n_shots

        self.core.reset()

        # Callbacks
        self.logger.info('calling initialize_devices()')
        self.initialize_devices()

        if self.enable_timing:
            self._timeit('compile')

        while self._idx_scan < n_scan_values:
            current_scan_value = scan_values[self._idx_scan]
            self._run_single_scan_value(current_scan_value, n_shots)
            self._idx_scan += 1
        self._idx_scan = 0

        # Return to ion storage situation
        if self.root.enable_ion_storage:
            self.core.break_realtime()
            self.TurnOffAll.sequence()
            self.IonStorage.sequence()

    @kernel
    def _run_single_scan_value(self, scan_value, n_shots):
        """
        Run all shots for one scan value.

        Args:
            scan_value (float): Current scan parameter value.
            n_shots (int): Number of shots to run at this scan value.

        Side effects:
            Runs per-scan and per-shot callbacks, stores shot results, mutates
            datasets on the host when enabled, and handles line-trigger aborts.
        """
        # Callbacks
        self.set_devices_before_scan_value(self._idx_scan, scan_value)
        self.run_before_scan_value(self._idx_scan, scan_value)

        # n_shots loop of sequence()
        for n in range(n_shots):
            if self.root.enable_line_triggering:
                status = self._check_line_trigger_status()
                if status is False:
                    self._idx_scan = self._n_scan_values
                    return

            # Break realtime before running the sequence
            self.core.break_realtime()

            # Turn everything off
            if self.root.enable_turn_off_all:
                self.TurnOffAll.sequence()

            # Callback
            self.run_before_shot(self._idx_scan, scan_value, n)

            # Run the experiment described by sequence()
            count = self.sequence(self._idx_scan, scan_value, n)
            self._single_scan_value_data[n] = count

            # Callback
            self.run_after_shot(self._idx_scan, scan_value, n)

        # rpc to host to mutate dataset. Callback function
        if self.enable_mutating:
            self._call_exp_datasets_rpc(self._idx_scan, scan_value,
                                        self._single_scan_value_data)

        # Callback
        self.run_after_scan_value(self._idx_scan, scan_value)

    def _load_scan_values(self):
        """
        Resolve the selected ARTIQ scan argument into a numpy array.

        Returns:
            bool: True when exactly one scan source was loaded, otherwise False.

        Side effects:
            Sets self._n_scan_values and self.scan_values.
        """
        if len(self._scannable) == 0:
            self.logger.warning('no scannable parameter defined')
            return False

        scan_name = ''
        if len(self._scannable) == 1:
            scan_name = self._scannable[0]

        n_scan = 0
        for scan_param_name in self._scannable:
            scannable = getattr(self, scan_param_name)
            if not scannable.describe()['ty'] == 'NoScan':
                n_scan += 1
                scan_name = scan_param_name

        if n_scan > 1:
            self.logger.warning('More than a scan has been selected but '
                                'only one is permitted')
            return False

        scan_param = getattr(self, scan_name)
        scan_values = list(scan_param)

        # Turns ARTIQ scan arguments into lists
        scan_values = [v for v in scan_values]
        self._n_scan_values = np.int32(len(scan_values))
        self.scan_values = np.array(scan_values, dtype=np.float64)

        return True

    def _timeit(self, event):
        """
        Log timing information for scan profiling events.

        Args:
            event (str): Event name. Currently only 'compile' is handled.
        """
        if event == 'compile':
            elapsed = time() - self._profile_times['before_compile']
            self.logger.info('scan compiled in {0} sec'.format(elapsed))

    # Callback Methods ***********************************
    @portable
    def initialize_devices(self):
        """ Callback function
        Runs during initialization, after scan values have been loaded.
        Used to initialize the devices.
        """

    @portable
    def run_before_scan(self):
        ''' Callback Function
        Runs before the measurements start, after scan values have been loaded.
        '''
        pass

    @portable
    def run_before_scan_value(self, idx_scan_value, scan_value):
        ''' Callback Function
        Runs during the scan loop at the start of each scan value.
        '''
        pass

    @portable
    def set_devices_before_scan_value(self, idx_scan_value, scan_value):
        ''' Callback Function
        Set device values (e.g. DDS frequencies) at the start of a scan value
        before the measure() method is repeated in loop.
        Runs during the scan loop at the start of each scan value.
        '''
        pass

    @portable
    def run_before_shot(self, idx_scan_value, scan_value, idx_shot):
        ''' Callback Function
        Runs during the shot loop at the start of each shot.
        '''
        pass

    @portable
    def sequence(sef, idx_scan_value, scan_value, idx_shot):
        """
        Default per-shot scan sequence.

        Returns:
            int: Default count value of zero.
        """
        return 0

    @portable
    def run_after_shot(self, idx_scan_value, scan_value, idx_shot):
        ''' Callback Function
        Runs during the shot loop at the end of each shot.
        '''
        pass

    @portable
    def run_after_scan_value(self, idx_scan_value, scan_value):
        ''' Callback Function
        Runs in loop, after a scan value has completed.
        '''
        pass

    @portable
    def run_after_scan(self):
        ''' Callback Function
        Runs in run, after scan completed.
        '''
        pass

    def register_scan_parameter(self, name, default, unit, start, stop,
                                npoints, tooltip=None):
        """
        Register a single scan parameter with RangeScan and NoScan options.

        Args:
            name (str): Parameter name.
            default (float): NoScan default value.
            unit (str): Display unit.
            start (float): RangeScan start value.
            stop (float): RangeScan stop value.
            npoints (int): Number of RangeScan points.
            tooltip (str|None): Optional GUI tooltip.
        """
        self._scannable.append(name)
        scan = Scannable([RangeScan(start, stop, npoints),
                          NoScan(default, 1)], unit)
        self.pm.register_parameter(name, scan, tooltip=tooltip)

    @rpc(flags={'async'})
    def _call_exp_datasets_rpc(self, idx_scan_value, scan_value, result):
        """Dispatch dataset mutation callbacks from kernel code to the host."""
        self.call_recursively('exp_datasets', idx_scan_value, scan_value,
                              result)

    @portable
    def exp_datasets(self, idx_scan_value, scan_value, result):
        ''' Callback function
        '''
        pass

    @kernel
    def _check_line_trigger_status(self):
        """
        Wait for a line-trigger edge and report whether one was received.

        Returns:
            bool: False after three missed trigger windows, otherwise True.
        """
        threshold = 0
        rise_duration = 18. * ms  # 1/60Hz = 16.6ms
        self.core.break_realtime()
        while threshold < 3:
            edge_detect = self.line_trigger.gate_rising(rise_duration)
            delay(100 * ns)
            t_edge = self.line_trigger.timestamp_mu(edge_detect)
            self.core.wait_until_mu(now_mu())

            if t_edge < 0:
                self.logger.warning("Line Trigger is on, but not received!")
                threshold += 1
                self.logger.warning(threshold)
                self.logger.warning(self._n_scan_values)
                self.logger.warning(self._idx_scan)
                continue
            try:
                while self.line_trigger.timestamp_mu(now_mu()) >= 0:
                    pass
            except RTIOOverflow:
                self.logger.warning('Overflow, disregarding')
                pass

            self.core.wait_until_mu(now_mu())
            break

        if threshold >= 3:
            return False
        else:
            return True
