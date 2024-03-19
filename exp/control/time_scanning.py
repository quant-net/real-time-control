from artiq.experiment import HasEnvironment, TerminationRequested, portable, kernel
import numpy as np


class Paused(Exception): 
    pass 


class Scan(HasEnvironment):
    # Public Arguments
    enable_pausing = True
    enable_reporting = True
            
    # Private Arguments  
    _name = None
    _logger_name = None
    _hidden_arguments = {}
    
    def __init__(self, managers_or_parent, *args, **kwargs): 
        self._init_name()
        self._init_logger()    
        
        self._paused = False 
        self._terminated = False
        self._data= []
        
        self._idx_scan = np.int32(0)
        self._scan_param_key = None

        self.n_scan_values = 0
        self.n_shots = 0

        super().__init__(managers_or_parent, *args, **kwargs)

    def _init_name(self):
        if self._name is None: 
            self._name = camel_to_snake(self.__class__.__name__)
    
    def _init_logger(self): 
        if self._logger_name is None: 
            self._logger_name = self._name
        self.create_logger() 


    def _initialize_scan(self, resume):
        self._logger.debug('_inizialize_scan()')
        self._paused = False 
        
        if not resume: 
            self._load_scan_values()
            self._logger.debug('loaded scan values')
            self._init_data_storage()
            
        #if self.enable_reporting: 
        #    self.report(location='bottom')
            
        if not (hasattr(self, 'scheduler')): 
            raise NotImplementedError('The scan has no scheduler attribute. \
                Call super().build() in the build reimplementation.')
            
        self._logger.debug('calling run_before_scan()')
        self.run_before_scan()

    def _init_data_storage(self): 
        self._data = np.array([
            [np.int32(0) for j in range(self.n_shots)]
        for i in range(self.n_scan_values)], dtype=np.int32)

    @portable
    def _run_scan_values(self):
        n_scan_values = self.n_scan_values 
        scan_values = self._scan_values
        n_shots = self.n_shots
        if n_shots == 0 or n_shots == None: 
            n_shots = 1

        # Callback
        self.initialize_devices()

        try:
            while self._idx_scan < n_scan_values:                 
                current_scan_value = scan_values[self._idx_scan]
                self._run_single_scan_value(current_scan_value, n_shots)
                self._idx_scan += 1
            self._idx_scan = 0
            
        except Paused: 
            self._paused = True
        
        finally: 
            # Callback
            self.cleanup()

    @portable
    def _run_single_scan_value(self, scan_value, n_shots): 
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
            self.sequence(self._idx_scan, scan_value, n)
            
            # Callback
            self.run_before_shot(self._idx_scan, scan_value, n)
        
        # Callback 
        self.run_after_scan_value(self._idx_scan, scan_value)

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
        raise NotImplementedError(\
            '_load_scan_values() method must be implemented when deriving from Scan class.')
    
    # Public Methods ********************************************************

    def build(self, **kwargs):
        self.__dict__.update(kwargs)
        self.setattr_device('scheduler')
        self.setattr_device('core')

    def create_logger(self): 
        print('asd')
        import logging
        self._logger = logging.getLogger(self._name)

    def run(self, resume=False): 
        self._initialize_scan(resume)

        if resume: 
            self._logger.debug(f'resuming scan at idx_scan = {self._idx_scan}')
        else: 
            self._logger.debug(f'starting scan at idx_scan = {self._idx_scan}')

        self._logger.debug('running core scan...')
        self._run_scan_values()   
        self._logger.debug('scan completed')
        
        if self._paused:
            self._yield()
            return 
        
        # Callback
        self.run_after_scan()
            
    def report(self): 
        pass

    def scan_values(self): 
        raise NotImplementedError('Scan_values() method must be implemented.')
    
    # Callback Methods ***********************************
    def run_before_scan(self):
        ''' Callback Function
        Runs during initialization, after scan values have been loaded.
        ''' 
        pass
    
    @portable
    def initialize_devices(self): 
        """ Callback function
        Runs before the measurements start, after scan values have been loaded. 
        Used to initialize the core device.
        """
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
from artiq.master.worker_db import DatasetManager

class ExpScaffold(Scan):
    def __init__(self, managers_or_parent, *args, **kwargs):
        # TODO mangers_or_parent e' una tuple di roba!
        print('asd')
        print(managers_or_parent)
        print(len(managers_or_parent))
        print(managers_or_parent.__class__)
        print(managers_or_parent is None)
        print(self._name)
        print('asd')

        # # This is not a standalone sequence
        # if managers_or_parent is not None:
        #     self.pdb = managers_or_parent.pdb
        #     self.dc = managers_or_parent.dc
        #     self.sequences = managers_or_parent.sequences

        # # This is a standalone sequence        
        # else:  
        
        self._init_name()
        self._init_logger()
        self.pdb = ParameterDatabase(self)
        self.dc = DeviceController(self)
        self.sequences = {}
        super().__init__(managers_or_parent, *args, **kwargs) 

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

    def scan_values(self):
        if self._scan_param_key is None: 
            raise NameError('Scan_param_key is not defined. '  
                            'Call pdb.select_scan_param(key) in exp_scan_parameters() '
                            'if this this instance is meant to be an experiment.')
        return self.pdb.get_param_reference(self._scan_param_key)
    
    @kernel
    def initialize_devices(self):
        self.core.reset()

    def register_sequence(self, sequence): 
        if not isinstance(sequence, ExpScaffold): 
            raise TypeError(f'Sequence {sequence} must derive from ExpScaffold.') 
        if sequence._name not in self.sequences.keys(): 
            self.sequences.setdefault(sequence._name, sequence)

    def sequence(self, sequence): 
        name = camel_to_snake(sequence)
        if name in self.sequences:
            return self.sequences[name]
        else: 
            raise AttributeError(f'Sequence {sequence} not registered')

    def build(self, **kwargs): 
        self._build()
        self.dc.setup_devices()
        super().build(**kwargs)

    def _build(self):
        # callbacks
        self.exp_sequences()
        self.exp_devices()
        self.exp_parameters() 
        self.exp_scan_parameters()
        self.call_child_method('_build')

    # Child Methods ******************************************
    def exp_sequences(self):
        '''
        Register here any subsequence
        Ex. register_sequence(StateReadout())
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

    def exp_scan_parameters(self): 
        '''
        Register here any scan parameter
        '''
        pass

