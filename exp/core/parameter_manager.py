from artiq.experiment import *
from dataclasses import dataclass, asdict, is_dataclass
from pathlib import Path
from sipyco import pyon

import h5py
import json
import logging
import os
import re


class ParameterManager:
    def __init__(self, sequencer):
        self._sequencer = sequencer
        self._root = sequencer.root
        self.logger = sequencer.logger

        self.db = ParameterDatabase(sequencer)

    @property
    def name(self):
        return re.sub('[^A-Z]', '', self._sequencer.name)

    def set_full_name(self, key):
        return '_'.join((self.name, key))

    # def register_parameter(self, key, value_or_processor, tooltip=None):
    #     if isinstance(value_or_processor,
    #                   (NoDefault, PYONValue, BooleanValue, EnumerationValue,
    #                    NumberValue, StringValue, Scannable)):
    #         debug_msg = f'{self._sequencer.name} registers parameter {key}'
    #         self.logger.debug(debug_msg)

    #         key_name_in_sequence = self.set_full_name(key)
    #         v = self.db._registered_params.get(key_name_in_sequence, None)
    #         self._sequencer.setattr_argument(key_name_in_sequence,
    #                                          value_or_processor,
    #                                          self._sequencer.name, tooltip)
    #         setattr(self._sequencer, key,
    #                 getattr(self._sequencer, key_name_in_sequence))
    #         current_value = getattr(self._sequencer, key_name_in_sequence)

    #         if not isinstance(value_or_processor, Scannable):
    #             if v is None:
    #                 v = self.db._registered_params.get(key, None)

    #             if current_value:
    #                 value_or_processor.default_value = current_value
    #             elif not current_value and v:
    #                 current_value = v
    #                 value_or_processor.default_value = current_value

    #             self.db.register_param(key_name_in_sequence, current_value)
    #             self.logger.info(f"Registering param: {key}, {current_value}")
    #     else:
    #         setattr(self._sequencer, key, value_or_processor)
    #         self.db.register_param(key, value_or_processor)

    def register_parameter(self, key, value_or_processor, tooltip=None):
        
        if isinstance(value_or_processor, 
                      (NoDefault, PYONValue, BooleanValue, EnumerationValue, 
                       NumberValue, StringValue, Scannable)):
            self.logger.debug(f'{self._sequencer.name} registers parameter {key}')
            
            # Key name + prefix
            key_name_in_sequence = self.set_full_name(key)

            # Set attribute in the sequencer with prefix+key (for the gui)
            self._sequencer.setattr_argument(key_name_in_sequence, value_or_processor, self._sequencer.name, tooltip) 

            # Check if the parameter is already in the database, 
            # if so, load the value from the database, otherwise use NONE 
            db_value = self.db._registered_params.get(key_name_in_sequence, None)
            if db_value is None: # v can still be None if the parameter is not in the database
                db_value = self.db._registered_params.get(key, None)
        
            # Get current value from the gui, 
            # or get the hard-coded default one, if not present.  
            current_value = getattr(self._sequencer, key_name_in_sequence)
            
            # Set attribute of sequencer with key and value = current value 
            setattr(self._sequencer, key, current_value)       
            
            if not isinstance(value_or_processor, Scannable): 
                # If the value I retrieved from the sequencer is the default one, 
                # (this happens when run remotely w/o gui)
                # ther change it with the default from the database.
                if current_value == value_or_processor.default_value and db_value: 
                    current_value = db_value

                # Set attribute of sequencer with key and value = current value 
                setattr(self._sequencer, key, current_value)   

                # if current_value:
                #     value_or_processor.default_value = current_value
                #     print('Loaded:', key_name_in_sequence, db_value, current_value, self.db._registered_params)
                
                # elif not current_value and db_value:
                #     print('33333 No current value', db_value)
                #     current_value = db_value
                
                value_or_processor.default_value = current_value # ???

                # Update value in the database                                                    
                self.db.register_param(key_name_in_sequence, current_value)          
                self.logger.info(f"Registering param: {key}, {current_value}")
        
                # setattr(self._sequencer, key, current_value) 
                # current_value = getattr(self._sequencer, key_name_in_sequence)
                # print(f"Registering param: {key}, {key_name_in_sequence} {current_value}")   
                # setattr(self._sequencer, key, current_value)
      
        else: 
            setattr(self._sequencer, key, value_or_processor)
            self.db.register_param(key, value_or_processor)
        
        #self.logger.info(f"Registering param: {key}, {self._sequencer.{key}}")
        
        # print("Registering param", key, value_or_processor, current_value, v)

    def register_dds_defaults(self, dds_name, on_gui=True):
        laser_name = dds_name.split('_')[1]
        freq_name = f'freq_{laser_name}'
        att_name = f'att_{laser_name}'
        if on_gui:
            self.register_parameter(freq_name,
                                    NumberValue(default=0.e6, unit='MHz'))
            self.register_parameter(att_name,
                                    NumberValue(default=30., unit='dB'))
        else:
            self.register_parameter(freq_name, 0.)
            self.register_parameter(att_name, 30.)


class ParamNotDefined(Exception):
    def __init__(self, key):
        super().__init__(f'Parameter {key} does not exist.')


@dataclass
class Parameter:
    device_name: str
    value: int | float | str


class ParameterJSONEncoder(json.JSONEncoder):
    def default(self, param):
        if is_dataclass(param) and isinstance(param, Parameter):
            return asdict(param)

        return super().default(param)


class ParameterJSONDecoder(json.JSONDecoder):
    def __init__(self):
        super().__init__(object_hook=self.object_hook)

    def object_hook(self, json_data):
        db = None
        if isinstance(json_data, dict) and 'device_name' in json_data.keys():
            db = Parameter(json_data.get('device_name'),
                           json_data.get('value'))
            return db
        return json_data


class ParameterDatabase:
    def __init__(self, sequencer):
        self._sequencer = sequencer
        self._registered_params = {}

        self.db_file_path = Path(Path(__file__).parent.parent,
                                 'control', 'parameter_database.json')
        self.deserialize()
        self.load_registered_parameters(self._sequencer)

    def get_param(self, name: str) -> Parameter | None:
        for p in self._database:
            if p.name == name:
                return p
        return None

    def get_param_reference(self, name):
        return eval(f'self._sequencer.{name}')

    def update_single_parameter(self, device_name, value, sequence=None):
        self.deserialize()
        sequence_prefix = self.get_sequence_prefix(sequence)

        for d in self._database.get('device_params'):
            k = d.device_name
            v = d.value
            if k == f'{sequence_prefix}_{device_name}':
                v = value
            self._registered_params[k] = v

        self._database['device_params'] = [
            Parameter(k, v) for k, v in self._registered_params.items()]
        self.serialize()
        print('Direct update')
        
    def save_registered_parameters(self, sequence):
        self.deserialize()
        sequence_prefix = re.sub('[^A-Z]', '', sequence.name)
        print(sequence_prefix)
        # print(sequence_prefix, [d for d in self._database.get('device_params') if d.device_name.startswith('SPG')])
        if sequence_prefix.startswith('IS'):
            print(self._database)
        
        for d in self._database.get('device_params'):
            k = d.device_name
            v = d.value
            if k.startswith(f'{sequence_prefix}_'):
                continue
            # Use latest DB value
            self._registered_params[k] = v

        self._database['device_params'] = [
            Parameter(k, v) for k, v in self._registered_params.items()]

        self.serialize()
        print('Parameter DB Updated!')

    def serialize(self):
        with open(self.db_file_path, 'w+') as f:
            json.dump(self._database, f, cls=ParameterJSONEncoder,
                      indent=4, sort_keys=True)

    def deserialize(self):
        try:
            with open(self.db_file_path, 'r') as f:
                self._database = json.load(f, cls=ParameterJSONDecoder)

        except FileNotFoundError:
            self._database = []

    def register_param(self, key, processor=None, group=None, show='auto'):
        # Check if the parameter already exist

        # (if show == 'auto' and
        #  getattr(self._sequencer, key, None) is not None):
        #     return
        # if show is False:
        #     self._sequencer._hidden_arguments[key] = True
        #     return

        # if hasattr(self._sequencer, key) or\
        #     (hasattr(self._sequencer, key) and\
        #     getattr(self._sequencer, key) is not None):
        #     return
        # pass
        # print(key, processor.value)
        self._registered_params[key] = processor

    #     # Assign the value stored in the database
    #     param = self.get_param(key)
    #     if param is None:
    #         pass
    #         # TODO
    #         # Non funziona per liste di parametri come nel caso
    #         # di uno scannable parameter
    #         # p = Parameter(key, processor.default_value)
    #         # self._database.append(p)
    #     else:
    #         setattr(self._sequencer, key, param.value())

    def get_root_sequence_name(self, sequence):
        sequence_name = sequence.name
        if sequence.is_subsequence:
            sequence_trace = sequence
            while (sequence_trace.root != sequence_trace):
                sequence_name = sequence_trace.root.name
                sequence_trace = sequence_trace.root
        return sequence_name

    def get_arguments_from_h5(self, filename):
        arguments = {}
        if os.path.exists(filename):
            with h5py.File(filename, 'r') as hf:
                expid = hf['expid'][()]
                expid = pyon.decode(expid)
                arguments = expid.get('arguments')
        return arguments

    def save_file(self, filename, data):
        with h5py.File(filename, 'w') as hf:
            expid = pyon.encode(data)
            hf['expid'] = expid

    def save_registered_parameters_to_h5(self, sequence):
        root_sequence_name = self.get_root_sequence_name(sequence)

        global_filename = '_params.h5'
        filename = f'{root_sequence_name}{global_filename}'

        _cache = {}
        _cache.update(log_level=self._sequencer.logger.level)
        arguments = _cache.setdefault('arguments', {})

        global_cache = {}
        if not global_cache.get('log_level'):
            global_cache.update(log_level=logging.INFO)
        global_args = global_cache.setdefault('arguments', {})

        try:
            existing_arguments = self.get_arguments_from_h5(filename)
            for k, v in existing_arguments.items():
                arguments[k] = v

            existing_global_args = self.get_arguments_from_h5(global_filename)
            for k, v in existing_global_args.items():
                global_args[k] = v

            for key, value_or_processor in self._registered_params.items():
                arguments[key] = value_or_processor
                global_args[key] = value_or_processor

            self.save_file(filename, _cache)
            self.save_file(global_filename, global_cache)

        except Exception:
            pass

    def load_registered_parameters(self, sequence):
        try:
            arguments = {p.device_name: p.value
                         for p in self._database.get('device_params')}
            for k, v in arguments.items():
                self._registered_params[k] = v
        except Exception:
            pass

    # def register_scan_param(self, key, start, stop, npoints, *, show='auto',
    #                         randomize=False, seed=None, min=None, max=None,
    #                         interface_step=None, unit="",
    #                         scale=None, precision=2):
    #         self.register_param(
    #             key,
    #             Scannable(
    #                 default=RangeScan(
    #                     start=start,
    #                     stop=stop,
    #                     npoints=npoints,
    #                     randomize=randomize,
    #                     seed=seed),
    #                 global_min=min,
    #                 global_max=max,
    #                 global_step=interface_step,
    #                 unit=unit,
    #                 scale=scale,
    #                 precision=precision),
    #             show=show)

    # def select_scan_param(self, key):
    #     # TODO
    #     # Fixa questa functione. Non va se non ho salvato il
    #     # parametro nel database...
    #     # param = self.get_param(key)
    #     # if param is None:
    #     #     raise ParamNotDefined(key)
    #     # else:
    #     self._sequencer._scan_param_key = key

    # def update_param(self, key: str, value: int|float|str) -> None:
    #     p = self.get_param(key)
    #     if p is not None:
    #         p.previous_value = p.value
    #         p.value = value

# def main():
#     pass
#     # a = Parameter('a', 8.0)
#     # b = Parameter('b', 3)
#     # db = ParameterDatabase()
#     # db._database.append(a)
#     # db._database.append(b)
#     # db.serialize()
#     # db._database.clear()
#     # print('database', db._database)
#     # db.deserialize()
#     # print('database', db._database)

# if __name__ == "__main__":
#     main()

# from pathlib import Path
# import time

# DATASET_FOLDER = f'/home/quant-net/Experiments'

# class DataPrinter:
#     _experiment_path = ''

#     def createExpDirectory(self):
#         localtime = time.localtime()
#         time_tag = time.strftime('%H%M_%S', localtime)
#         day_tag = time.strftime('%Y%m%D', localtime)
#         experiment_tag = self.__class__.__name__
#         self._experiment_path = f'{DATASET_FOLDER}/
#                                 {day_tag}/{experiment_tag}/{time_tag}'
#         Path(self._experiment_path).mkdir(parents=True, exist_ok=True)
