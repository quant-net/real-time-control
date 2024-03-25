from artiq.experiment import HasEnvironment, TerminationRequested, portable, kernel, rpc
import numpy as np
from time import time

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
        if not isinstance(managers_or_parent, tuple): 
            # Save parent class
            self.parent = managers_or_parent

        # Callback
        self.init_experiment()

        print('*******')
        print(managers_or_parent)
        print(managers_or_parent.__class__.__name__)
        print(self._name)
        print(self._logger_name)
        print('******')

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
            
            if not self.n_scan_values: 
                self._logger.info("no values to scan over")
                return 
            
            self._init_data_storage()
            self._logger.info('created local data storage')
            if getattr(self, '_dataset', None) is not None:
                self._dataset.attach(self)
                self._dataset.init_datasets(self._shape, self._plot_shape, self._scan_values)
                self._logger.info('initialized dataset')
            
        if resume: 
            # TODO
            pass
        
        self._ncalcs = len(self._calculations)

        if not hasattr(self, 'scheduler'): 
            raise NotImplementedError('The scan has no scheduler attribute. \
                Call super().build() in the build reimplementation.')

    def _init_data_storage(self): 
        self._data = np.array([
            [np.int32(0) for _ in range(self.n_shots)]
        for _ in range(self.n_scan_values)], dtype=np.int32)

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
                
                self._logger.info('running _run_single_scan_value()')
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

        # n_shots loop of sequence()
        for n in range(n_shots): 
            # Callback
            self.run_before_shot(self._idx_scan, scan_value, n)

            # Run the experiment described by sequence()
            count = self.sequence(self._idx_scan, scan_value, n)
            self._data[self._idx_scan][n] = count    

            # Callback
            self.run_before_shot(self._idx_scan, scan_value, n)

        # rpc to host to mutate dataset
        mean = 0 
        if self.enable_mutating: 
            data = self._data[self._idx_scan]
            mean = self._mutate_dataset(self._idx_scan, scan_value, data)
            
        # perform calculations
        if n_calcs > 0:
            # rpc to host
            self._calculate_all(self._idx_scan, scan_value)

        # Callback 
        self.run_after_scan_value(self._idx_scan, scan_value)
        
        # rpc to host
        if self.enable_count_monitor:
            # cost: 2.7 ms
            self._set_counts(mean)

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
    
    @rpc(flags={"async"})                  
    def _calculate(self, idx_scan_value, scan_value):
        value = self._dataset.mutate_datasets_calc(idx_scan_value, scan_value, calculation)
        self._mutate_plot(idx_scan_value, scan_value, value)
    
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

    def build(self, **kwargs):
        self.__dict__.update(kwargs)
        self.setattr_device('scheduler')
        self.setattr_device('core')

    def create_logger(self): 
        import logging
        self._logger = logging.getLogger(self._name)

    def run(self, resume=False): 
        self._initialize_scan(resume)

        if resume: 
            self._logger.info(f'resuming scan at idx_scan = {self._idx_scan}')
        else: 
            self._logger.info(f'starting scan')

        if self.enable_timing:
            self._profile_times = {'before_compile': time()}
        self._logger.info('running core scan...')
        self._run_scan_values()   
        self._logger.info('scan completed')
        
        if self._paused:
            self._yield()
            return 
        
        # Callback
        self.run_after_scan()

    def register_dataset(self, dataset_istance, ):
        self._dataset = dataset_istance
        
    # RPC Methods 
    @rpc(flags={'async'})
    def _mutate_dataset(self, idx_scan_value, scan_value, result):
        if getattr(self, '_dataset', None) is not None:
            res = self._dataset.mutate_datasets(idx_scan_value, scan_value, result)            
            self._mutate_plot(idx_scan_value, scan_value, res)
    
    @rpc(flags={'async'})
    def _mutate_plot(self, idx_scan_value, scan_value, value):
        if getattr(self, '_dataset', None) is not None:
            self._dataset.mutate_plot(idx_scan_value=idx_scan_value, x=scan_value, y=value)
            # tell the current_scan applet to redraw itself
            self._dataset.set('plots.trigger', 1, which='mirror')
            self._dataset.set('plots.trigger', 0, which='mirror')

    @rpc(flags={"async"})
    def _set_counts(self, counts):
        # if self.counts_perc >= 0:
        #     counts = round(counts, self.counts_perc)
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
    
    



from device_controller import DeviceController
from parameter_database import ParameterDatabase
from utils import camel_to_snake

class ExpScaffold(Scan):
    def init_experiment(self):
        if hasattr(self, 'parent'): 
            parent = getattr(self, 'parent')
            self.pdb = parent.pdb
            self.pdb._sequencer = parent
            self.dc = parent.dc
            self.dc._sequencer = parent
            self._logger_name = parent._logger_name
            self._logger = parent._logger
            super().init_experiment()

        else:
            super().init_experiment()
            self.pdb = ParameterDatabase(self)
            self.dc = DeviceController(self)

    def _load_scan_values(self):
        if getattr(self, '_scan_values', None) is None:
            try: 
                scan_values = list(self.scan_values())
            except NameError: 
                self._logger.info('no scanning parameter defined')
                self._scan_values = []
                return
        else:
            scan_values = list(self._scan_values)
            
        # Turns ARTIQ scan arguments into lists
        scan_values = [v for v in scan_values]
        
        self.n_scan_values = np.int32(len(scan_values))
        self._scan_values = np.array(scan_values, dtype=np.float64) 
        self._shape = np.int32(self.n_scan_values) 
        if getattr(self, '_plot_shape', None) is None:  
            self._plot_shape = np.int32(self.n_scan_values) 

    def scan_values(self):
        if self._scan_param_key is None: 
            raise NameError('Scan_param_key is not defined. '  
                            'Call pdb.select_scan_param(key) in exp_scan_parameters() '
                            'if this this instance is meant to be an experiment.')
        return self.pdb.get_param_reference(self._scan_param_key)

    def register_sequence(self, sequence): 
        name = sequence.__class__.__name__
        eval(f'self.{name}={sequence}')

    # def sequence(self, sequence:str): 
    #     name = camel_to_snake(sequence)
    #     for seq in self.childen: 
    #         if name == seq._name: 
    #             return seq 
    #     raise AttributeError(f'Sequence {sequence} not registered')

    def build(self, **kwargs): 
        self._build()
        self.dc.setup_devices()
        super().build(**kwargs)
        
    def prepare(self):
        self._prepare()
        # don't call it super prepare.
        # super().prepare()

    def _build(self):
        # callbacks
        self.call_child_method('_build')
        self.exp_devices()
        self.exp_parameters() 
        self.exp_sequences()
        self.exp_scan_parameters()
        
    def _prepare(self): 
        # callback
        self.call_child_method('_prepare')
        self.exp_datasets()

    @kernel
    def initialize_devices(self):
        self.dc.init_DDS()

    # Child Methods ******************************************
    def exp_sequences(self):
        '''
        Register here any subsequence
        Ex. register_sequence(StateReadout(self))
        '''
        pass

    def exp_devices(self): 
        '''
        Register here any device
        ex. self.dc.register_device(dev_name)
        '''
        pass 

    def exp_parameters(self):
        '''
        Register here any new parameter
        ex. self.pdb.register_param(param_name, 
            NumberValue(...), 'group', show=False)
        '''
        pass

    def exp_datasets(self):
        '''
        Register here any new dataset
        ex. self.register_dataset(dataset)
        '''
        pass

    def exp_scan_parameters(self): 
        '''
        Register here any scan parameter
        '''
        self._logger.info('must implement exp_scan_parameters for running sequence()')
        pass

