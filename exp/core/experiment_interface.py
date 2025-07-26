from artiq.experiment import BooleanValue, HasEnvironment, portable
from core.device_manager import DeviceManager
from core.parameter_manager import ParameterManager

import logging
import numpy as np
import re


def override(method):
    def wrapper(self, *args, **kwargs):
        method_name = method.__name__
        for cls in type(self).mro()[1:]:  # skip self class
            if method_name in cls.__dict__:
                candidate = cls.__dict__[method_name]
                # If it's another wrapper, unwrap it
                real_method = getattr(candidate, '__original__', candidate)
                if real_method is method:
                    continue
                real_method(self, *args, **kwargs)
                break
        return method(self, *args, **kwargs)

    wrapper.__original__ = method  # store the unwrapped method
    return wrapper


class ExperimentInterface(HasEnvironment):
    enable_time_profiling = True

    def __init__(self, managers_or_parent, *args, **kwargs):
        # Check is this is a subsequence or a top level experiment
        if isinstance(managers_or_parent, tuple):
            self.is_subsequence = False
            self.root = self

        else:
            self.is_subsequence = True
            self.root = managers_or_parent.root

        # Initialize name ex. rabi_flopping from RabiFlopping class
        self._init_name(**kwargs)

        # Init logger with the self.name as name
        self._init_logger()

        # init managers or inject the root's ones
        self._init_managers()

        # Callback
        self.logger.info(f'Initializing {self.name}, root is {self.root.name}')
        self.initialize_experiment(self, *args, **kwargs)

        # Add to parent's children and call build()
        super().__init__(managers_or_parent, *args, **kwargs)

    def _init_name(self, **kwargs):
        # Support definition of aliases with sequence initialization
        self.name = kwargs.get('alias', self.__class__.__name__)
        self.name_prefix = re.sub('[^A-Z]', '', self.name)

    def _init_logger(self):
        if self.is_subsequence:
            logger_name = ".".join([self.root.name, self.name])
        else:
            logger_name = self.name
        self.logger = logging.getLogger(logger_name)

    def _init_managers(self):
        self.pm = ParameterManager(self)
        if self.is_subsequence:
            self.dm = self.root.dm
        else:
            self.dm = DeviceManager(self)

    def initialize_experiment(self, *args, **kwargs):
        '''
        Called during __init__(), before build()
        '''
        pass

    def build(self, *args, **kwargs):
        '''
        Called just if this is the top-most experiment
        '''

        self.logger.info('building experiment...')
        self.setattr_argument('use_db', BooleanValue(default=False))

        # Callback functions for self and all its subsequences
        self.exp_devices()
        self.exp_parameters()
        self.exp_sequences()

        # Updates arguments' values
        self.__dict__.update(**kwargs)

        # Register 'core' and 'scheduler'
        self.setattr_device('scheduler')
        self.setattr_device('core')

        # From here, just for top-level experiment
        if self.is_subsequence:
            self.logger.info('experiment built')
            return

        # Internal function of device controller
        self.dm.setup_devices()

        self.logger.info('experiment built')

    def prepare(self):
        self._is_prepared = True
        self.call_recursively('exp_prepare')
        self.logger.info('experiment prepared')

    def analyze(self):
        # Post processing
        self.logger.info('Analyze the results')
        self.call_recursively('exp_analyze')

    def run(self):
        if not self._is_prepared:
            self.logger.warning('Experiment not ready to run')
            return

        self.logger.info('Running sequence...')
        self.sequence()
        self.logger.info('Sequence terminated')

    # Methods for recursion ************************************************
    def call_recursively(self, method_name, *args, **kwargs):
        '''
        This function first calls the method "method_name" if defined,
        then calls recursively the same method for all child classes, etc.
        '''
        # self.logger.info(f'calling {method_name} for {self.name}')
        try:
            method = getattr(self, method_name)
        except AttributeError:
            pass
        else:
            method(*args, **kwargs)
        finally:
            self.call_child_method('call_recursively', method_name,
                                   *args, **kwargs)

    # Callback methods *****************************************************
    def register_sequence(self, sequence):
        setattr(self, sequence.name, sequence)

    def register_dataset(self, dataset):
        self.root.dataset = dataset
        self.root.dataset.attach(self.root)
        self.logger.info(f'Initialized {self.name}\'s dataset')

    def results(self):
        x = self.root.dataset.get('stats.scan_values')
        y = np.transpose(self.root.dataset.get('stats.results'))[0]
        return x, y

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
        '''
        - Assign here new values to parameters
        - Register here any dataset
        '''
        self.logger.info('Saving parameters')
        self.pm.db.save_registered_parameters(self)

    def exp_analyze(self):
        '''
        - Analyze post experiment
        '''
        pass

    @portable
    def sequence(self):
        pass
