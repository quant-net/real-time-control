from artiq.experiment import * 
from pathlib import Path

from dataclasses import dataclass, asdict, is_dataclass

import json

# import h5py
# import os
# from sipyco import pyon 

class ParameterManager:
    ''' There's a ParameterManager for each exp or subsequence.
        Local_db and db (json) are defined by the root experiment and shared among all dependending children.
    '''

    def __init__(self, sequencer):
        self.logger = sequencer.logger
        self._sequencer = sequencer

        if self._sequencer.is_subsequence:
            self.db = self._sequencer.root.pm.db 
        else: 
            self.db = ParameterDatabase(self)
        
    def _get_param_full_name(self, key):
        return ".".join([self._sequencer.name, key])

    def register_parameter(self, key, value_or_processor, tooltip=None):
        ''' :param key: Name of the parameter, e.g. 'freq_397'
            :param value_or_processor: It can either be a value (float, int...) or a processor (BooleanValue, NumberValue, ...). A value won't appear on gui, whereas a processor will appear. 
        '''

        self.logger.error('asd')
        self.logger.debug(f'{self._sequencer.name} registers parameter {key}')

        # Trying to register a parameter visible on the gui (Processor)
        if isinstance(value_or_processor, 
                      (NoDefault, PYONValue, BooleanValue, EnumerationValue, 
                       NumberValue, StringValue, Scannable)):
    
            self._sequencer.setattr_argument(key, value_or_processor, self._sequencer.name, tooltip)

        else: # Value 
            setattr(self._sequencer, key, value_or_processor)

        #     # Creating param with key: key
        #     gui_value = getattr(self._sequencer, param_full_name)
        #     setattr(self._sequencer, key, gui_value)        
        #     db_value = self.db.get_value(param_full_name)

        #     if not isinstance(value_or_processor, Scannable):
        #         if not gui_value and db_value:
        #             gui_value = db_value
                    
        #         value_or_processor.default_value = gui_value
        #         self.db.set_value(param_full_name, gui_value)      

        #     self.logger.info(f"Parameter {key} registered with value {gui_value}")    

        # # else: 
        # #     setattr(self._sequencer, key, value_or_processor)
        # #     self.db.set_value(key, value_or_processor)
        
        # else: # Value
        #     db_value = self.db.get_value(param_full_name)
        #     if not db_value: 
        #         db_value = value_or_processor
        #         self.db.set_value(param_full_name, db_value) 
        #     setattr(self._sequencer, key, db_value)
            
        # self.logger.info(f"Parameter {key} registered with value {db_value}")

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

    def serialize_local_database(self): 
        self._db.save_registered_parameters()

# class ParamNotDefined(Exception): 
#     def __init__(self, key):            
#         super().__init__(f'Parameter {key} does not exist.')

# @dataclass
# class Parameter: 
#     value: int | float | str | bool 
#     # previous_value: Optional[int | float | str] = None


# class ParameterJSONEncoder(json.JSONEncoder):
#     def default(self, param):
#         if is_dataclass(param) and isinstance(param, Parameter):
#             return asdict(param)
  
#         return super().default(param)


# class ParameterJSONDecoder(json.JSONDecoder):
#     def __init__(self):
#         super().__init__(object_hook=self.object_hook)
    
#     def object_hook(self, json_data):
#         db = None
#         if isinstance(json_data, dict) and 'key' in json_data.keys():
#             db = Parameter(json_data.get('key'), json_data.get('value'))
#             return db
#         return json_data


class ParameterDatabase:
    ''' Database example: 
    self._database = {'exp.param': Parameter}
    '''
    db_name = 'parameter_database_copy'

    def __init__(self, parameter_manager):
        self._pm = parameter_manager
        self.logger = parameter_manager.logger
        self._db_file_path = Path(Path(__file__).parent.parent, 'control', f'{self.db_name}.json')
        self._deserialize()

        # self._registered_params = {} # Local copy of params subset database
        # self._subset_key = self._pm._sequencer.name_prefix

    def _serialize(self):                
        with open(self._db_file_path, 'w+') as f:
            json.dump(self._database, f, #cls=ParameterJSONEncoder,
                      indent=4, sort_keys=True)

    def _deserialize(self):
        try:
            with open(self._db_file_path, 'r') as f:         
                self._database = json.load(f) #, cls=ParameterJSONDecoder)
                
        except FileNotFoundError as e:
            self.logger.warning(f'Parameter database not found. {e}\nFrom: {__file__}')
            self._database = {}
            self.logger.warning(f'New database {self.db_name} created.')
            self._serialize()

    def set_value(self, key, value): 
        self._database[key] = value

    def get_value(self, key):
        ''' If key exists in self._database, its value is returned. 
            If it doesn't exist, key is created with None value.
            Returns value associated to key.
        '''
        if key in self._database: 
            return self._database[key]

        self.set_value(key, None)
        return None

    def save_registered_parameters(self, sequencer):       
        self.logger.debug(f'Save_registered_parameters {sequencer.name}')
        self.logger.debug(sequencer.__dict__)
        # for d in self._database.get('parameters'):
        #     k = d.key
        #     v = d.value
        #     if k.startswith(f'{self._pm._sequencer.name_prefix}_'):
        #         #continue
        #         # Use latest DB value
        #         print('aaaaaaaaa', k, v)
        #         self._registered_params[k] = v
        # ''' Save parameters from self._registered_params to self._database 
        #     Only the relevant subset is considered. 
        #     Then serialize to the json file. 
        # '''
        # self.logger.debug(f'Saving and serializing subset {self._subset_key}')

        # print('local database', self._registered_params)
        # self._database[self._subset_key] = [
        #     Parameter(k, v) for k, v in self._registered_params.items()]
        # print('total database', self._database)
        # self._serialize()

    def update_single_parameter(self, device_name, value, sequence=None):
        self._deserialize()
        for d in self._database.get('device_params'):
            k = d.device_name
            v = d.value
            if k == f'{self._pm._sequencer.name_prefix}_{device_name}':
                v = value
            self._registered_params[k] = v

        self._database['device_params'] = [
            Parameter(k, v) for k, v in self._registered_params.items()]
        self._serialize()
        print('Direct update')





    ####### EP H5 stuff, still have to check.
    
    # def get_arguments_from_h5(self, filename):
    #     arguments = {}
    #     if os.path.exists(filename):
    #         with h5py.File(filename, 'r') as hf:
    #             expid = hf['expid'][()]
    #             expid = pyon.decode(expid)
    #             arguments = expid.get('arguments')
    #     return arguments

    # def save_file(self, filename, data):
    #     with h5py.File(filename, 'w') as hf:            
    #         expid = pyon.encode(data)
    #         hf['expid'] = expid

    # def save_registered_parameters_to_h5(self, sequence):
    #     root_sequence_name = self.get_root_sequence_name(sequence)

    #     global_filename = '_params.h5'
    #     filename = f'{root_sequence_name}{global_filename}'
        
    #     _cache = {}
    #     _cache.update(log_level=self.pm._sequencer.logger.level)
    #     arguments = _cache.setdefault('arguments', {})

    #     global_cache = {}
    #     if not global_cache.get('log_level'):
    #         global_cache.update(log_level=logging.INFO)                
    #     global_args = global_cache.setdefault('arguments', {})
        
    #     try:                    
    #         existing_arguments = self.get_arguments_from_h5(filename)
    #         for k, v in existing_arguments.items():
    #             arguments[k] = v

    #         existing_global_args = self.get_arguments_from_h5(global_filename)
    #         for k, v in existing_global_args.items():
    #             global_args[k] = v

    #         for key, value_or_processor in self._registered_params.items():    
    #             # print('@@@', key, value_or_processor)        
    #             arguments[key] = value_or_processor
    #             global_args[key] = value_or_processor

    #         self.save_file(filename, _cache)
    #         self.save_file(global_filename, global_cache)
    #         print(_cache)
        
    #     except Exception as e:
    #         print('!!!!!!!', filename, sequence, e)





### OLD STUFF TO BE DELETED



    # def get_param(self, name: str) -> Parameter | None:
    #     for p in self._database: 
    #         if p.name == name: 
    #             return  p
    #     return None
        


    # def register_scan_param(self, key, start, stop, npoints, *, show='auto', 
    #                         randomize=False, seed=None, min=None, max=None, 
    #                         interface_step=None, unit="", scale=None, precision=2):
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
    #     # Fixa questa functione. Non va se non ho salvato il parametro nel database... 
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
#         self._experiment_path = f'{DATASET_FOLDER}/{day_tag}/{experiment_tag}/{time_tag}'
#         Path(self._experiment_path).mkdir(parents=True, exist_ok=True)
        
