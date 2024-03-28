from scan import Scan
from device_controller import DeviceController
from parameter_database import ParameterDatabase
from artiq.language.scan import Scannable, NoScan
from artiq.experiment import kernel, NumberValue, parallel
import numpy as np
from artiq.language.units import * 

class _ExpScaffold(Scan):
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
        # if ad9910 list is empty, gives error. 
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
        # Add check here... this if statement doesn't work.. kernel function... 
        #if getattr(self.dev, 'n_shots', 0) <= 0: 
        self.dev.n_shots = 1


class IonStorage(_ExpScaffold):
    def exp_devices(self): 
        self.dc.register_device('dds_866')
        self.dc.register_device('dds_397')
        
    def exp_parameters(self):
        self.pdb.register_param('IonStorage_freq_866',
                              NumberValue(default=80, unit='MHz'), 
                              group=self._name)
        self.pdb.register_param('IonStorage_att_866',
                              NumberValue(default=0, unit='dB'),
                              group=self._name)
        self.pdb.register_param('IonStorage_freq_397', 
                              NumberValue(default=80, unit='MHz'),
                              group=self._name)
        self.pdb.register_param('IonStorage_att_397', 
                              NumberValue(default=0, unit='dB'),
                              group=self._name)

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):  
        self.dev.dds_866.set_att(self.dev.IonStorage_att_866)
        self.dev.dds_866.set(self.dev.IonStorage_freq_866)
        # delay(10 * ms)
        self.dev.dds_394.set_att(self.dev.IonStorage_att_394)
        self.dev.dds_394.set(self.dev.IonStorage_freq_394)
        # delay(10 * ms)

        with parallel: 
            self.dev.dds_397.sw.on() 
            self.dev.dds_866.sw.on()

class ExpScaffold(_ExpScaffold): pass 
    # def exp_sequences(self):
    #     self.register_sequence(IonStorage(self))

    # @kernel 
    # def cleanup(self):
    #     ''' Call  IonStorage sequence. 
            
    #         When reimplementing in a child class, call super().cleanup()
    #     '''
    #     self.dev.IonStorage.sequence()