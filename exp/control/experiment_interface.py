from artiq.experiment import HasEnvironment, portable
from device_controller import DeviceController
from parameter_manager import ParameterManager
from utils import camel_to_snake
import logging

class ExperimentInterface(HasEnvironment):
    def __init__(self, managers_or_parent, *args, **kwargs):
        # Check is this is a subsequence or a top level experiment
        if isinstance(managers_or_parent, tuple): 
            self.is_subsequence = False
            self.root = self

        else: 
            self.is_subsequence = True
            self.root = managers_or_parent.root 

        # Initialize name ex. rabi_flopping from RabiFlopping class
        self._init_name()
        
        # Init logger with the self.name as name   
        self._init_logger()
        
        # init managers or inject the root's ones 
        self._init_managers()

        # Callback 
        self.logger.info(f'initializing {self.name}, root is {self.root.name}')
        self.initialize_experiment(self, *args, **kwargs)

        # This also calls build()
        super().__init__(managers_or_parent, *args, **kwargs)

    def _init_name(self):
        self.name = camel_to_snake(self.__class__.__name__) 

    def _init_logger(self): 
        if self.is_subsequence:
            logger_name = ".".join([self.root.name, self.name])
        else: 
            logger_name = self.name
        self.logger = logging.getLogger(logger_name)

    def _init_managers(self): 
        if self.is_subsequence:
            self.pdb = self.root.pdb
            self.dc = self.root.dc 
        else: 
            self.pdb = ParameterManager(self)
            self.dc = DeviceController(self)

    def initialize_experiment(self, *args, **kwargs): 
        '''
        Called during __init__(), before build()
        '''
        pass 

    def build(self, *args, **kwargs):
        '''
        Called just if this is the top-most experiment (self.root == root)
        '''
        self.__dict__.update(kwargs)

        # Register 'core' and 'scheduler' 
        self.setattr_device('scheduler')
        self.setattr_device('core')

        # Callback functions for self and all its subsequences
        self._build(self, *args, **kwargs)

        # DC internal initilization
        self.dc.setup_devices()

    def _build(self, *args, **kwargs):
        self.exp_sequences()
        self.exp_devices()
        self.exp_parameters()        
        # Recursively call children's build 
        self.call_child_method('_build')

    def prepare(self):
        self._prepare()

    def _prepare(self): 
        self.exp_prepare()
        # Recursively call children's build 
        self.call_child_method('_prepare')

    def run(self): 
        self.sequence()

    # Callback methods *****************************************************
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

    def exp_prepare(self): 
        pass 

    @portable
    def sequence(self):
        pass 

    # Register methods ******************************************************
    def register_sequence(self, sequence): 
        name = sequence.name
        if not hasattr(self, name): 
            setattr(self, name, sequence)
            self.logger.info(f'{self.name} has registered {name}')

