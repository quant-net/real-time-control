from artiq.experiment import *
from pathlib import Path
from sipyco import pyon

from dataclasses import dataclass, asdict, is_dataclass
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
        return "_".join([self.name, key])

    def register_parameter(self, key, value_or_processor, tooltip=None):
        if isinstance(value_or_processor,
                      (NoDefault, PYONValue, BooleanValue, EnumerationValue,
                       NumberValue, StringValue, Scannable)):
            debug_msg = f'{self._sequencer.name} registers parameter {key}'
            self.logger.debug(debug_msg)

            key_name_in_sequence = self.set_full_name(key)

            v = self.db._registered_params.get(key_name_in_sequence, None)
            # print(v, key_name_in_sequence)
            self._sequencer.setattr_argument(
                key_name_in_sequence, value_or_processor,
                self._sequencer.name, tooltip)
            setattr(self._sequencer, key,
                    getattr(self._sequencer, key_name_in_sequence))
            current_value = getattr(self._sequencer, key_name_in_sequence)

            if not isinstance(value_or_processor, Scannable):
                if v is None:
                    v = self.db._registered_params.get(key, None)
                if v:
                    value_or_processor.default_value = current_value

                self.db.register_param(key_name_in_sequence, current_value)
                self.logger.info(f"Registering param: {key}, {current_value}")

        else:
            setattr(self._sequencer, key, value_or_processor)
            self.db.register_param(key, value_or_processor)
        # self.logger.info(f"Registering param:
        #                  {key}, {self._sequencer.{key}}")

        # print("Registering param", key, value_or_processor)

    def register_dds_defaults(self, dds_name, on_gui=True):
        laser_name = dds_name.split('_')[1]
        freq_name = f'freq_{laser_name}'
        att_name = f'att_{laser_name}'
        if on_gui:
            self.register_parameter(freq_name,
                                    NumberValue(default=0.e6, unit='MHz'))
            self.register_parameter(att_name,
                                    NumberValue(default=30, unit='dB'))
        else:
            self.register_parameter(freq_name, 0.)
            self.register_parameter(att_name, 30)


class ParamNotDefined(Exception):
    def __init__(self, key):
        super().__init__(f'Parameter {key} does not exist.')


@dataclass
class Parameter:
    device_name: str
    value: int | float | str
    # previous_value: Optional[int | float | str] = None


class ParameterJSONEncoder(json.JSONEncoder):
    def default(self, param):

        print('!!!', param)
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
        # print('test!!', db, json_data)
        return json_data


class ParameterDatabase:
    def __init__(self, sequencer):
        self._sequencer = sequencer
        self._registered_params = {}

        self.db_file_path = Path(Path(__file__).parent.parent,
                                 'control', 'parameter_database.json')
        # print(sequencer, self.db_file_path)
        self.deserialize()
        self.load_registered_parameters(self._sequencer)

    def get_param(self, name: str) -> Parameter | None:
        for p in self._database:
            if p.name == name:
                return p
        return None

    def get_param_reference(self, name):
        return eval(f'self._sequencer.{name}')

    def save_registered_parameters(self, sequence):
        self._database['device_params'] = [
            Parameter(k, v) for k, v in self._registered_params.items()]
        self.serialize()

    def serialize(self):
        with open(self.db_file_path, 'w+') as f:
            json.dump(self._database, f, cls=ParameterJSONEncoder,
                      indent=4, sort_keys=True)

    def deserialize(self):
        try:
            with open(self.db_file_path, 'r') as f:
                self._database = json.load(f, cls=ParameterJSONDecoder)

        except FileNotFoundError as e:
            print('File not found', e)
            print(__file__)
            self._database = []

    def register_param(self, key, processor=None, group=None, show='auto'):
        self._registered_params[key] = processor

    def get_root_sequence_name(self, sequence):
        sequence_name = sequence.name
        if sequence.is_subsequence:
            sequence_trace = sequence
            while(sequence_trace.root != sequence_trace):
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
                # print('@@@', key, value_or_processor)
                arguments[key] = value_or_processor
                global_args[key] = value_or_processor

            self.save_file(filename, _cache)
            self.save_file(global_filename, global_cache)
            print(_cache)

        except Exception as e:
            print('!!!!!!!', filename, sequence, e)

    def load_registered_parameters(self, sequence):
        try:
            arguments = {p.device_name: p.value
                         for p in self._database.get('device_params')}

            for k, v in arguments.items():
                self._registered_params[k] = v
            # print(self._registered_params)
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
    #     # Fixa questa functione. Non va se non ho salvato il parametro nel
    #     # database...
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
