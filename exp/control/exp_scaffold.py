from scan import Scan
from device_controller import DeviceController
from parameter_database import ParameterDatabase
from artiq.language.scan import Scannable, NoScan
from artiq.experiment import kernel
import numpy as np


class ExpScaffold(Scan):
    def init_experiment(self):
        if self.is_subsequence: 
            parent = self.dev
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

    def scan_values(self):
        if self._scan_param_key is None: 
            raise NameError('Scan_param_key is not defined. '  
                            'Call pdb.select_scan_param(key) in exp_scan_parameters() '
                            'if this this instance is meant to be an experiment.')
        return self.pdb.get_param_reference(self._scan_param_key)

    def register_sequence(self, sequence): 
        name = sequence.__class__.__name__
        print(name)
        if not hasattr(self, name): 
            setattr(self, name, sequence)

    def build(self, **kwargs): 
        self._build()
        self.dc.setup_devices()
        super().build(**kwargs)
        
    def prepare(self):
        self._prepare()
        # don't call super.prepare.
        # super().prepare()

    def _build(self):
        # callbacks
        self.call_child_method('_build')
        self.exp_devices()
        self.exp_scan_parameters()
        self.exp_parameters() 
        self.exp_sequences()
        
    def _prepare(self): 
        # callback
        self.call_child_method('_prepare')
        self.exp_datasets()

    @kernel
    def initialize_devices(self):
        # TODO 
        # if ad9910 list is empty,  gives error. 
        self.dc.init_DDS()

    # Child Methods ******************************************
    def exp_enables(self):
        # TODO Implement this function to enable/disable the class global options  
        pass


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
        Register here any scan parameter. Has default parameters. 
        '''
        self.dev.no_scan = True
        
        self.pdb.register_param('Index',
                                Scannable(
                                    default = NoScan(value = 0, 
                                                     repetitions = 1)),
                                group=self._name)
          
        self.pdb.select_scan_param('Index')

        # TODO 
        # Add check here... this doesn't work 
        #if getattr(self.dev, 'n_shots', 0) <= 0: 
        self.dev.n_shots = 1









    # def sequence(self, sequence:str): 
    #     name = camel_to_snake(sequence)
    #     for seq in self.childen: 
    #         if name == seq._name: 
    #             return seq 
    #     raise AttributeError(f'Sequence {sequence} not registered')