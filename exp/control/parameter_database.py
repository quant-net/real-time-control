from dataclasses import dataclass, asdict, is_dataclass
from json import dump, load, JSONEncoder, JSONDecoder
from artiq.experiment import ScanObject
from artiq.language.scan import RangeScan, Scannable
from typing import Optional
from random import Random
from numpy import ceil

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


class ParamNotDefined(Exception): 
    def __init__(self, key):            
        super().__init__(f'Parameter {key} does not exist.')

@dataclass
class Parameter: 
    name: str
    value: int | float | str
    previous_value: Optional[int | float | str] = None


class ParameterJSONEncoder(JSONEncoder):
    def default(self, param):
        if is_dataclass(param) and isinstance(param, Parameter): 
            return asdict(param)
        return super().default(param)
    

class ParameterJSONDecoder(JSONDecoder):
    def __init__(self):
        super().__init__(object_hook=self.object_hook)
    
    def object_hook(self, dict):
        return Parameter(dict['name'], dict['value'], dict['previous_value'])
    

class ParameterDatabase: 
    def __init__(self, sequencer):
        self._sequencer = sequencer
        self._registered_params = []
        self.deserialize()
        
    def get_param(self, name: str) -> Parameter | None:
        for p in self._database: 
            if p.name == name: 
                return  p
        return None
    
    def get_param_reference(self, name):
        return eval(f'self._sequencer.{name}')

    def register_param(self, key, processor=None, show='auto'):
        # Check if the parameter already exist
        if show == 'auto' and getattr(self._sequencer, key, None) is not None: 
            return 
        if show is False:
            self._sequencer._hidden_arguments[key] = True
            return 
        if hasattr(self._sequencer, key) or\
            (hasattr(self._sequencer, key) and\
            getattr(self._sequencer, key) is not None):
            return 
        
        self._sequencer.setattr_argument(key, processor, group=self._sequencer._name)
        self._registered_params.append(key)

        # Assign the value stored in the database 
        param = self.get_param(key)
        if param is None:
            pass 
            # TODO 
            # Non funziona per liste di parametri come nel caso di uno scannable parameter 
            # p = Parameter(key, processor.default_value)  
            # self._database.append(p)
        else: 
            setattr(self._sequencer, key, param.value())

    def register_scan_param(self, key, start, stop, npoints, *, show='auto', 
                            randomize=False, seed=None, min=None, max=None, 
                            interface_step=None, unit="", scale=None, precision=2):
            self.register_param(
                key,
                Scannable(
                    default=RangeScan(
                        start=start, 
                        stop=stop, 
                        npoints=npoints,
                        randomize=randomize,
                        seed=seed), 
                    global_min=min,
                    global_max=max,
                    global_step=interface_step,
                    unit=unit,
                    scale=scale, 
                    precision=precision),
                show=show)

    def select_scan_param(self, key): 
        # TODO 
        # Fixa questa functione. Non va se non ho salvato il parametro nel database... 
        # param = self.get_param(key)
        # if param is None:
        #     raise ParamNotDefined(key)
        # else: 
        self._sequencer._scan_param_key = key
    
    # def update_param(self, key: str, value: int|float|str) -> None:
    #     p = self.get_param(key)
    #     if p is not None: 
    #         p.previous_value = p.value
    #         p.value = value 

    def serialize(self):     
        with open('control/parameter_database.json', 'w+') as f: 
            dump(self._database, f, cls=ParameterJSONEncoder, 
                      indent=4, sort_keys=True)

    def deserialize(self): 
        try: 
            with open('control/parameter_database.json', 'r') as f:
                db = load(f, cls=ParameterJSONDecoder)
                self._database = db
        except FileNotFoundError: 
            self._database = []




def main():
    pass
    # a = Parameter('a', 8.0)
    # b = Parameter('b', 3)
    # db = ParameterDatabase()
    # db._database.append(a)
    # db._database.append(b)
    # db.serialize()
    # db._database.clear()
    # print('database', db._database)
    # db.deserialize()
    # print('database', db._database)

if __name__ == "__main__": 
    main()



from pathlib import Path
import time 

DATASET_FOLDER = f'/home/quant-net/Experiments'

class DataPrinter:
    _experiment_path = ''

    def createExpDirectory(self):
        localtime = time.localtime()
        time_tag = time.strftime('%H%M_%S', localtime) 
        day_tag = time.strftime('%Y%m%D', localtime)
        experiment_tag = self.__class__.__name__
        self._experiment_path = f'{DATASET_FOLDER}/{day_tag}/{experiment_tag}/{time_tag}'
        Path(self._experiment_path).mkdir(parents=True, exist_ok=True)
        