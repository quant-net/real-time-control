from artiq.experiment import HasEnvironment, TerminationRequested, portable, kernel, rpc
from time import time
from utils import camel_to_snake
import numpy as np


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



class Paused(Exception): 
    pass 


class Scan(HasEnvironment):
    # Public Arguments
    enable_pausing = True
    enable_reporting = True
    enable_mutating = True
    enable_count_monitor = True
    enable_timing = True
            
    # Private Arguments  
    _name = None
    _logger_name = None
    _hidden_arguments = {}
    
    def __init__(self, managers_or_parent, *args, **kwargs): 
        # Check is this is a subsequence or a top level experiment
        if isinstance(managers_or_parent, tuple): 
            self.dev = self
            self.is_subsequence = False
        else: 
            self.dev = managers_or_parent
            self.is_subsequence = True

        # Callback
        self.init_experiment()

        # print('*******')
        # print(managers_or_parent)
        # print(managers_or_parent.__class__.__name__)
        # print(self._name)
        # print(self._logger_name)
        # print('******')

        # This also calls build()
        super().__init__(managers_or_parent, *args, **kwargs)

    def _init_name(self):
        if self._name is None: 
            self._name = camel_to_snake(self.__class__.__name__)
    
    def _init_logger(self): 
        if self._logger_name is None: 
            self._logger_name = self._name
        self.create_logger() 

    def _initialize_scan(self, resume):
        self._logger.info('inizializing scan')
        self._paused = False 
        
        if not resume: 
            self._load_scan_values()
            self._logger.info('loaded scan values')
            
            if getattr(self, 'n_scan_values', 0) <= 0: 
                self._logger.info("no values to scan over")
                return False

            if getattr(self, 'n_shots', 0) <= 0: 
                self._logger.info("set n_shots (n experiments per scan value) to scan")
                return False
            
            self._init_data_storage()
            self._logger.info('created local data storage')
            if getattr(self, '_dataset', None) is not None:
                self._dataset.attach(self)
                self._dataset.init_datasets(self._scan_values, self.n_results)
                self._logger.info('initialized dataset')
            
        if resume: 
            # TODO
            pass
        
        self._ncalcs = len(self._calculations)

        if not hasattr(self, 'scheduler'): 
            raise NotImplementedError('The scan has no scheduler attribute. \
                Call super().build() in the build reimplementation.')

        return True

    def _init_data_storage(self): 
        self._data = np.zeros((self.n_scan_values, self.n_shots), 
                              dtype=np.int32)

    @kernel
    def _run_scan_values(self):
        n_scan_values = self.n_scan_values 
        scan_values = self._scan_values
        n_shots = self.n_shots
        n_calcs = self._n_calculations

        self.core.break_realtime()

        # Callbacks    
        self.initialize_devices()
        self._logger.info('devices initialized')

        self._logger.info('calling run_before_scan()')
        self.run_before_scan()

        if self.enable_timing:
            self._timeit('compile')

        try:
            while self._idx_scan < n_scan_values:                 
                current_scan_value = scan_values[self._idx_scan]                
                self._run_single_scan_value(current_scan_value, n_shots, n_calcs)
                self._idx_scan += 1
            self._idx_scan = 0
            
        except Paused: 
            self._paused = True
        
        finally: 
            # Callback
            self.cleanup()

    @kernel
    def _run_single_scan_value(self, scan_value, n_shots, n_calcs): 
        if self.enable_pausing:
            if self.scheduler.check_pause(): 
                raise Paused

        # Callback 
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
            self.run_before_shot(self._idx_scan, scan_value, n)

        # rpc to host to mutate dataset. Callback function 
        if self.enable_mutating: 
            data = self._data[self._idx_scan]
            self.mutate_dataset(self._idx_scan, scan_value, data)
            
        # perform calculations
        if n_calcs > 0:
            # rpc to host
            self._calculate(self._idx_scan, scan_value)

        # Callback 
        self.run_after_scan_value(self._idx_scan, scan_value)
        
        # rpc to host
        if self.enable_count_monitor:
            # cost: 2.7 ms
            self._set_counts(counts/n_shots)

    def _yield(self): 
        try: 
            self._logger.warning('yielding to higher priority experiment')
            self.core.comm.close()
            self.scheduler.pause()
            
            # resume 
            self._logger.warning('resuming')
            self.run(resume=True)
        
        except TerminationRequested: 
            self._logger.warning('scan terminated')
            self._terminated = True
            
    def _load_scan_values(self): 
        pass
    
    def _timeit(self, event):
        if event == 'compile':
            elapsed = time() - self._profile_times['before_compile']
            self._logger.warning('scan compiled in {0} sec'.format(elapsed))
    
    # Public Methods ********************************************************
    def init_experiment(self): 
        '''
        Called during __init__(), before build()
        '''
        self._init_name()
        self._init_logger()
        self._paused = False 
        self._terminated = False
        self._idx_scan = np.int32(0)
        self._scan_param_key = None
        self._calculations = []
        self._n_calculations = 0 
        self.n_scan_values = 0
        self.n_shots = 0

        self._logger.info(f'initializing {self._name}')


    def build(self, **kwargs):
        self.__dict__.update(kwargs)
        self.setattr_device('scheduler')
        self.setattr_device('core')

    def create_logger(self): 
        import logging
        self._logger = logging.getLogger(self._name)

    def run(self, resume=False): 
        if not self._initialize_scan(resume):
            return 
        
        if resume: 
            self._logger.info(f'resuming scan at idx_scan = {self._idx_scan}')
        else: 
            self._logger.info(f'starting scan')

        if self.enable_timing:
            self._profile_times = {'before_compile': time()}
        self._logger.info('running scan...')
        self._run_scan_values()   
        self._logger.info('scan completed')
        
        if self._paused:
            self._yield()
            return 
        
        # Callback
        self.run_after_scan()

    def register_dataset(self, dataset_istance):
        self._dataset = dataset_istance

    def kernel_print(self, msg): 
        self._logger.info(msg) 
        
    # RPC Methods **********************************************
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
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        ''' Callback Function 
        Description of the experimental sequence. 
        It can return a value to store in the dataset.  
        '''
        raise NotImplementedError('Sequence() method must be implemented.')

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

    @rpc(flags={"async"})                  
    def _calculate(self, idx_scan_value, scan_value):
        pass