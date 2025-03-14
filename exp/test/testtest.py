from artiq.experiment import HasEnvironment, Experiment, NoDefault

import numpy as np
import logging

from enum import Enum, auto 
class Which(Enum): 
    Both = auto() # Main and Copy
    Main = auto()
    Copy = auto()
    Default = auto()


class Dataset(HasEnvironment): 
    scope_name = ""
    copy_scope_name = "copy"

    enable_broadcast = True
    enable_persist = True
    enable_archive = True
    enable_default = False

    def build(self, env:HasEnvironment|None = None, **kwargs):  
        self.__dict__.update(kwargs)      
        self._env = self if env is None else env 
        
        self._scope_name = self._map_scope_name(self.scope_name)
        self._copy_scope_name = self.copy_scope_name 

        if not hasattr(self, '_logger'):
            self._logger = logging.getLogger(f'{self._scope_name}')

    def _map_scope_name(self, scope_name:str): 
        _scope_name = []
        for token in scope_name.split('.'): 
            if '%' in token: 
                token = token.replace('%', '')
                value = getattr(self._env, token, None)
                if value is not None: 
                    _scope_name.append(str(value))
            else: 
                _scope_name.append(token)
        return '.'.join(_scope_name)

    def set(self, key:str, value=None, which:Which = Which.Main, broadcast:bool=None, persist:bool=None, archive:bool=None): 
        if broadcast is None: 
            broadcast = self.enable_broadcast
        if persist is None: 
            persist = self.enable_persist
        if archive is None: 
            archive = self.enable_archive

        if isinstance(key, list): 
            value = np.array(value)

        if which == (Which.Main or Which.Both):     
            self.set_dataset(self._key(key), value, broadcast=broadcast, persist=persist, archive=archive)
        if which == (Which.Copy or Which.Both):     
            self.set_dataset(self._key(key, True), value, broadcast=broadcast, persist=persist, archive=archive)
        if which == Which.Default:
            default_key = self._key(self._default_key(key))
            self.set_dataset(default_key, value, broadcast=broadcast, persist=persist, archive=archive)

    def _key(self, key:str, copy:bool=False) -> str: 
        scp_name = self._copy_scope_name if copy else self._scope_name 
        return '.'.join([scp_name.strip(), key]) 

    def _default_key(self, key:str):
        ''' if key = doppler_cooling.freq397 returns doppler_cooling.defaults.freq397
        '''
        key = key.split('.')
        key.append(key[-1])
        key[-2] = 'defaults'
        return '.'.join(key)

    def get_default(self, key:str, archive=False): 
        return self.get_dataset(self._key(self._default_key(key)), archive=archive)

    def get(self, key:str, use_default:bool=True, copy:bool=False, archive:bool=False, warn:bool=True): 
        if isinstance(key, list): 
            vals = {} 
            for k in key: 
                vals[k] = self.get(k, use_default, copy, archive, warn)
            return vals 

        default = NoDefault
        if self.enable_default and use_default: 
            try:
                default = self.get_default(key, archive)
            except(KeyError): 
                default = NoDefault 
        
        val = None 
        try: 
            val = self.get_dataset(self._key(key, copy), default=default, archive=archive)
        except KeyError as err: 
            val = None
            if warn: 
                self._logger.warning(f'Dataset {err} does not exist. Returning None.')
            raise
        return val 

    def initialize(self, key:str, which:Which=Which.Main, shape=0, value=np.nan, dtype:type=np.float64, init_local_copy:bool=True, broadcast:bool=None, persist:bool=None, archive:bool=None):
        if shape != 0: 
            val = np.full(shape, value, dtype)
        else: 
            val = value
        
        if init_local_copy and which is not Which.Default: 
            setattr(self._env, key, value)

        self.set(key, val, which, broadcast, persist, archive)

    def mutate(self, key, index, value, which:Which=Which.Both, mutate_local_copy:bool=True): 
        if mutate_local_copy: 
            if hasattr(self._env, key): 
                attr = getattr(self._env, key)
                attr[index] = value
        
        if which == (Which.Main or Which.Both):     
            self.mutate_dataset(self._key(key), index, value)
        if which == (Which.Copy or Which.Both):     
            self.mutate_dataset(self._key(key, True), index, value)

    # def exist(self, key:str) -> bool: 
    #     try:
    #         self.get(key, use_default=False, warn=False)
    #     except(KeyError):
    #         return False
    #     return True
    
    # def create(self, key:str): 
    #     if not self.exist(key): 
    #         self.set(key)
    
    def read(self, key:str, copy:bool=False, archive:bool=False):
        setattr(self._env, key, self.get(self._key(key), copy, archive))

    def write(self, key:str, which:Which=Which.Main, broadcast:bool=None, persist:bool=None, archive:bool=None):
        value = getattr(self._env, key)
        self.set(key, value, broadcast=broadcast, persist=persist, archive=archive)



from artiq.experiment import * 
class ParameterManager(Dataset): 
    scope_name = 'ParameterDatabase.%name'
    
    enable_archive = True
    enable_broadcast = True
    enable_persist = True
    enable_default = True

    def build(self, env:HasEnvironment=None, **kwargs):
        super().build(env, **kwargs)
        self._exp = env 

    def prepare(self):
        print('prepare')
        key = 'name'
        processor = NumberValue(10, 'units', scale = 10)

        try: 
            value = self.get('name', warn=False)
            value = processor.process(value)
        except KeyError:
            value = processor.default_value
            self.set(key, value, Which.Main)
            self.set(key, value, Which.Default)

        

            

    


from experiment_interface import ExperimentInterface, reimplement
import inspect

def log_function_calls(): 
    stack = inspect.stack()
    for frame in stack[1:]:
        func_name = frame.function
        class_name = 'GLOBAL'
        if 'self' in frame.frame.f_locals: 
            class_name = frame.frame.f_locals["self"].__class__.__name__
        print(f'Function: {class_name}:{func_name} in {frame.filename}, line {frame.lineno}')
    

class Test(EnvExperiment):
        
    # @reimplement
    # def exp_parameters(self):
    #     self.PM = ParameterManager(self, env=self)

    def build(self):
        self.setattr_argument('pyon', 
                              PYONValue(self.get_dataset('foo', default=42)), '', 'tool')
        self.setattr_device('core')
        self.setattr_device('scheduler')

    def run(self):
        
        self.set_dataset('foo', 100, unit='lala', broadcast=True, persist=True, archive=True)

        print(self.__dict__)
        print(getattr(self, '_HasEnvironment__dataset_mgr')._broadcaster.__dict__)
        print(getattr(self, '_HasEnvironment__dataset_mgr')._broadcaster.root.__dict__)
        print(dir(getattr(self, '_HasEnvironment__dataset_mgr')._broadcaster))
        n= getattr(self, '_HasEnvironment__dataset_mgr')._broadcaster.__getitem__('foo')
        lst = list(n.raw_view)
        lst[1]=10000000
        
        getattr(self, '_HasEnvironment__dataset_mgr')._broadcaster.__setitem__('foo', lst)
        
        # getattr(self, '_HasEnvironment__dataset_mgr')._broadcaster.__setitem__('foo', n)
        print('asd', getattr(self, '_HasEnvironment__dataset_mgr')._broadcaster.__getitem__('foo').raw_view)


        expid = {
            'class_name': 'Test', 
            'file': 'testtest.py', 
            'arguments': {}, 
            'log_level': 10, 
            'repo_rev': 'N/A'
        }

        scheduler = self.get_device('scheduler')
        print(dir(scheduler))


        # getattr(self, '_HasEnvironment__dataset_mgr')._broadcaster.publish(
        #     {
        #         'action':'insert',
        #         'path': ['foo'],
        #         'i': 1,
        #         'x': 5
        #     }
        # )
        # define parameter 
        # print(self.PM)
        # self.PM.set('name', which=Which.Default, value=0.2558)
        # if self.PM.exist('name'): 
        #     self.PM.read('name')
        # else:
        #     print('here')
        #     default_value = self.PM.get_default('name')
        #     print(default_value)
        #     self.PM.initialize('name', default_value)