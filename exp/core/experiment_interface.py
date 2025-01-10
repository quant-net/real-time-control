from artiq.experiment import HasEnvironment, portable
from core.device_manager import DeviceManager
from core.parameter_manager import ParameterManager
from core.time_manager import TimeManager
import logging


def reimplement(method):
    def call_super_method_first(*args, **kwargs):
        self_instance = args[0]
        super_class = self_instance.__class__.__bases__[0]
        super_method = getattr(super_class, method.__name__, None)
        if super_method:
            super_method(self_instance, *args[1:], **kwargs)
        return method(*args, **kwargs)
    return call_super_method_first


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
        self._init_name()

        # Init logger with the self.name as name
        self._init_logger()

        # init managers or inject the root's ones
        self._init_managers()

        # Callback
        self.logger.info(f'initializing {self.name}, root is {self.root.name}')
        self.initialize_experiment(self, *args, **kwargs)

        # Add to parent's children and call build()
        super().__init__(managers_or_parent, *args, **kwargs)

    def _init_name(self):
        self.name = self.__class__.__name__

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
            self.tm = self.root.tm
        else:
            self.dm = DeviceManager(self)
            self.tm = TimeManager(self)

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
        self.logger.info('preparing experiment...')
        self.call_recursively('exp_prepare')
        self.logger.info('experiment prepared')

    def analyze(self):
        # Post processing
        self.logger.info('preparing analyze...')
        self.call_recursively('exp_analyze')

    # def _prepare_recursive(self):
    #     self.exp_prepare()
    #     # Recursively call children's build
    #     self.call_child_method('_prepare_recursive')

    def run(self):

        if not self._is_prepared:
            self.logger.warning('experiment not ready to run')
            return

        self.logger.info('running sequence...')
        self.sequence()
        self.logger.info('sequence terminated')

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
    # @kernel
    def register_event(self, device, method, arg):
        # timestamp = now_mu()
        timestamp = 0
        self.tm.event(timestamp, device, method, arg)

    def register_sequence(self, sequence):
        setattr(self, sequence.name, sequence)

    def register_dataset(self, dataset):
        self._dataset = dataset
        self._dataset.attach(self.root)
        self.logger.info(f'initialized {self.name}\'s dataset')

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
