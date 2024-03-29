from experiment_interface import ExperimentInterface
from artiq.language.scan import Scannable, NoScan
from artiq.experiment import portable, kernel, rpc
from time import time
import numpy as np


class Paused(Exception): 
    pass 


class Scan(ExperimentInterface):
    enable_mutating = True
    enable_count_monitor = True
    enable_timing = True

    def initialize_experiment(self, *args, **kwargs): 
        self._ready_to_run = False
        self._idx_scan = np.int32(0)
        self._scan_key = None
        self._n_scan_values = np.int32(0)
        self._n_shots = np.int32(0)

    def exp_prepare(self): 
        self.logger.info('preparing scan')

        self._load_scan_values()
        self.logger.info('loaded scan values')

        if getattr(self.root, '_n_scan_values', 0) <= 0: 
            self.logger.info("no values to scan over")
            self._ready_to_run = False
            return

        if getattr(self.root, '_n_shots', 0) <= 0: 
            self.logger.info("set n_shots (n experiments per scan value) to scan")
            self._ready_to_run = False
            return 

        self._initialize_internal_dataset()
        self.logger.info('created local data storage')

        # Callback
        self.exp_datasets()

        self._ready_to_run = True

    def run(self): 
        if not self._ready_to_run:
            self.logger.warning('experiment not ready to run')
            return 
        
        self.logger.info(f'starting experiment')

        if self.enable_timing:
            self._profile_times = {'before_compile': time()}

        # Callback
        self.logger.info('running run_before_scan()')
        self.run_before_scan()

        # Run the scan
        self.logger.info('running scan...')
        self._run_scan_values()   
        self.logger.info('scan completed')
        
        # Callback
        self.logger.info('running run_after_scan()')
        self.run_after_scan()

    @kernel
    def _run_scan_values(self):
        n_scan_values = self._n_scan_values 
        scan_values = self._scan_values
        n_shots = self._n_shots

        # Break realtime before running the sequence 
        self.core.break_realtime()

        # Callbacks    
        self.initialize_devices()
        self.logger.info('devices initialized')

        if self.enable_timing:
            self._timeit('compile')

        while self._idx_scan < n_scan_values:                 
            current_scan_value = scan_values[self._idx_scan]                
            self._run_single_scan_value(current_scan_value, n_shots)
            self._idx_scan += 1
        self._idx_scan = 0

        # Callback
        self.logger.info('calling cleanup()')
        self.cleanup()

    @kernel
    def _run_single_scan_value(self, scan_value, n_shots): 
        # Callbacks 
        self.set_devices_before_scan_value(self._idx_scan, scan_value)
        self.run_before_scan_value(self._idx_scan, scan_value)

        # Break realtime before running the sequence 
        self.core.break_realtime()

        # n_shots loop of sequence()
        counts = np.int32(0)
        for n in range(n_shots): 
            # Callback
            self.run_before_shot(self._idx_scan, scan_value, n)

            # Run the experiment described by sequence()
            count = self.sequence(self._idx_scan, scan_value, n)
            counts += count
            self._data[self._idx_scan][n] = count    

            # Callback
            self.run_after_shot(self._idx_scan, scan_value, n)

        # rpc to host to mutate dataset. Callback function 
        if self.enable_mutating: 
            data = self._data[self._idx_scan]
            self.mutate_dataset(self._idx_scan, scan_value, data)
        
        # Callback 
        self.run_after_scan_value(self._idx_scan, scan_value)
        
        # rpc to host
        if self.enable_count_monitor:
            # costs time... 
            self._set_counts(counts/n_shots)
            
    def _load_scan_values(self): 
        scan_param_key = getattr(self.root, "_scan_param_key", None)
        print("asd")
        
        if scan_param_key is None: 
            print("asd")
            self.pdb.register_parameter('Index', 
                                    Scannable(default = NoScan(value = 0,repetitions = 1)))
            
            self.root._n_shots = 1
            self.root.no_scan = True


        else: 
            scan_param = getattr(self.root, scan_param_key)
            scan_values = list(scan_param)
            
            # Turns ARTIQ scan arguments into lists
            scan_values = [v for v in scan_values]
            
            self._n_scan_values = np.int32(len(scan_values))
            self._scan_values = np.array(scan_values, dtype=np.float64) 

    def _initialize_internal_dataset(self): 
        self._data = np.zeros((self._n_scan_values, self._n_shots), 
                              dtype=np.int32)

    def _timeit(self, event):
        if event == 'compile':
            elapsed = time() - self._profile_times['before_compile']
            self.logger.info('scan compiled in {0} sec'.format(elapsed))
    
    @rpc(flags={"async"})
    def _set_counts(self, counts):
        self.set_dataset('counts', counts, broadcast=True, persist=True)

    # Callback Methods ***********************************  
    @portable
    def initialize_devices(self): 
        """ Callback function
        Runs during initialization, after scan values have been loaded. 
        Used to initialize the devices.
        It has a default behaviour. 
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

    @portable 
    def cleanup(self):
        ''' Callback Function 
        Meant to perform cleanup on the core device after a scan completes.  
        For example, resetting DDS frequencies or DAC values that have changed during the scan back to
        their appropriate default values.
        Called after the scan has completed.
        ''' 
        pass

    @rpc(flags={'async'})
    def mutate_dataset(self, idx_scan_value, scan_value, result):
        ''' Callback function
        '''
        pass

    def exp_datasets(self):
        '''
        Register here any new dataset
        ex. self.register_dataset(dataset)
        '''
        pass

















# class StepScan(ScanObject): 
#     def __init__(self, start, stop, step, randomize=False, seed=None):
#         self.start = start
#         self.stop = stop
#         self.step = step
#         self.randomize = randomize
#         self.seed = seed

#         if step == 0: 
#             self.sequence = []
#         else: 
#             n = int(ceil((stop-start)/step)) # Can be negative
#             self.sequence = list([start + i*step for i in range(abs(n))])

#         if randomize: 
#             Random(seed).shuffle(self.sequence)

#     def __iter__(self):
#         return iter(self.sequence)
    
#     def __len__(self):
#         return len(self.sequence)

#     def describe(self):
#         return {'ty': 'StepScan',
#                 'start': self.start, 
#                 'stop': self.stop, 
#                 'step': self.step, 
#                 'randomize': self.randomize, 
#                 'seed': self.seed}
