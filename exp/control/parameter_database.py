from dataclasses import dataclass, asdict, is_dataclass
from json import dump, load, JSONEncoder, JSONDecoder
from artiq.language.environment import _SimpleArgProcessor, HasEnvironment
from typing import Optional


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
        self.deserialize()
        
    def get_param(self, name: str) -> Parameter | None:
        for p in self._database: 
            if p.name == name: 
                return  p
        return None
    
    def get_param_reference(self, name):
        return eval(f'self._sequencer.{name}')

    def register_param(self, name: str, processor: _SimpleArgProcessor) -> None:
        self._sequencer.setattr_argument(name, processor)
        param = self.get_param(name)
        if param == None:
            p = Parameter(name, processor.default_value)  
            self._database.append(p)
        else: 
            ref = self.get_param_reference(name)
            ref = param.value       

    # def update_param(self, name: str, value: int|float|str) -> None:
    #     p = self.get_param(name)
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
        