from artiq.experiment import (
    BooleanValue,
    EnumerationValue,
    NoDefault,
    NumberValue,
    PYONValue,
    Scannable,
    StringValue
)
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from sipyco import pyon

import h5py
import json
import logging
import os
import re

__author__ = 'Elia Perego, You-Wei Cheah'


class ParameterManager:
    """
    Register parameters for an experiment or subsequence.

    ParameterManager prefixes GUI arguments with the owning sequence name,
    mirrors argument values back onto the sequence using the unprefixed key, and
    records non-scan parameters in ParameterDatabase for later reuse.
    """

    def __init__(self, sequencer):
        """
        Initialize parameter management for a sequencer.

        Args:
            sequencer: ExperimentInterface instance that owns the parameters,
                logger, root experiment, and ARTIQ argument registration hooks.

        Side effects:
            Creates a ParameterDatabase bound to the same sequencer and loads
            any previously registered parameter values.
        """
        self._sequencer = sequencer
        self._root = sequencer.root
        self.logger = sequencer.logger

        self.db = ParameterDatabase(sequencer)

    @property
    def name(self):
        """
        Return the uppercase-letter prefix for the owning sequence name.

        Returns:
            str: Sequence prefix generated from self._sequencer.name.
        """
        return re.sub('[^A-Z]', '', self._sequencer.name)

    def set_full_name(self, key):
        """
        Prefix a parameter key with the sequence prefix.

        Args:
            key (str): Unprefixed parameter name.

        Returns:
            str: Parameter key in the form '<sequence_prefix>_<key>'.
        """
        return '_'.join((self.name, key))

    def register_parameter(self, key, value_or_processor, tooltip=None):
        """
        Register an experiment parameter or fixed value.

        ARTIQ argument processors are registered on the sequencer using the
        sequence-prefixed key. The resolved current value is also exposed on the
        sequencer under the unprefixed key. Non-scannable argument values and
        fixed Python values are cached in ParameterDatabase.

        Args:
            key (str): Unprefixed parameter name.
            value_or_processor: ARTIQ argument processor or fixed parameter
                value.
            tooltip (str|None): Optional GUI tooltip passed to setattr_argument.

        Side effects:
            Adds attributes to the sequencer, registers ARTIQ GUI arguments for
            processor values, and updates the local parameter database cache.
        """
        if isinstance(value_or_processor,
                      (NoDefault, PYONValue, BooleanValue, EnumerationValue,
                       NumberValue, StringValue, Scannable)):
            debug_msg = f'{self._sequencer.name} registers parameter {key}'
            self.logger.debug(debug_msg)

            key_name_in_sequence = self.set_full_name(key)
            v = self.db._registered_params.get(key_name_in_sequence, None)
            self._sequencer.setattr_argument(key_name_in_sequence,
                                             value_or_processor,
                                             self._sequencer.name, tooltip)
            setattr(self._sequencer, key,
                    getattr(self._sequencer, key_name_in_sequence))
            current_value = getattr(self._sequencer, key_name_in_sequence)

            if not isinstance(value_or_processor, Scannable):
                if v is None:
                    v = self.db._registered_params.get(key, None)

                if current_value:
                    value_or_processor.default_value = current_value
                elif not current_value and v:
                    current_value = v
                    value_or_processor.default_value = current_value

                self.db.register_param(key_name_in_sequence, current_value)
                self.logger.info(f'Registering param: {key}, {current_value}')
        else:
            setattr(self._sequencer, key, value_or_processor)
            self.db.register_param(key, value_or_processor)

    def register_dds_defaults(self, dds_name, on_gui=True):
        """
        Register default frequency and attenuation parameters for a DDS channel.

        Args:
            dds_name (str): DDS name such as 'dds_729'.
            on_gui (bool): If True, register ARTIQ NumberValue processors for
                GUI editing. If False, register fixed Python defaults.

        Side effects:
            Registers 'freq_<laser>' and 'att_<laser>' parameters.
        """
        laser_name = '_'.join(dds_name.split('_')[1:])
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
    """Exception raised when a requested parameter is not defined."""

    def __init__(self, key):
        """
        Initialize the missing-parameter exception.

        Args:
            key (str): Missing parameter key.
        """
        super().__init__(f'Parameter {key} does not exist.')


@dataclass
class Parameter:
    """
    Serializable parameter database entry.

    Attributes:
        device_name (str): Fully qualified parameter key.
        value (int|float|str): Stored parameter value.
    """

    device_name: str
    value: int | float | str


class ParameterJSONEncoder(json.JSONEncoder):
    """JSON encoder for Parameter dataclass entries."""

    def default(self, param):
        """
        Convert Parameter dataclasses into dictionaries.

        Args:
            param: Object being encoded by json.dump().

        Returns:
            dict|Any: Dictionary representation for Parameter instances, or
            the parent encoder result for other objects.
        """
        if is_dataclass(param) and isinstance(param, Parameter):
            return asdict(param)

        return super().default(param)


class ParameterJSONDecoder(json.JSONDecoder):
    """JSON decoder that restores Parameter database entries."""

    def __init__(self):
        """Initialize the decoder with object_hook()."""
        super().__init__(object_hook=self.object_hook)

    def object_hook(self, json_data):
        """
        Decode serialized parameter dictionaries.

        Args:
            json_data (dict): JSON object decoded by json.load().

        Returns:
            Parameter|dict: Parameter when the object contains a device_name
            field, otherwise the original dictionary.
        """
        db = None
        if isinstance(json_data, dict) and 'device_name' in json_data.keys():
            db = Parameter(json_data.get('device_name'),
                           json_data.get('value'))
            return db

        return json_data


class ParameterDatabase:
    """
    Persistent parameter database for registered experiment arguments.

    ParameterDatabase stores registered parameters in
    control/parameter_database.json, keeps an in-memory cache for the current
    sequencer, and provides helpers for updating single sequence parameters and
    saving argument snapshots to HDF5 files.
    """

    def __init__(self, sequencer):
        """
        Initialize the parameter database for a sequencer.

        Args:
            sequencer: ExperimentInterface instance whose registered parameters
                are managed by this database.

        Side effects:
            Loads control/parameter_database.json and seeds
            self._registered_params with stored values.
        """
        self._sequencer = sequencer
        self._registered_params = {}

        self.db_file_path = Path(Path(__file__).parent.parent,
                                 'control', 'parameter_database.json')
        self.deserialize()
        self.load_registered_parameters(self._sequencer)

    def get_param(self, name: str) -> Parameter | None:
        """
        Return a stored parameter entry by name.

        Args:
            name (str): Parameter name to look up.

        Returns:
            Parameter|None: Matching parameter entry if found.
        """
        for p in self._database:
            if p.name == name:
                return p
        return None

    def get_param_reference(self, name):
        """
        Resolve a parameter attribute from the sequencer.

        Args:
            name (str): Attribute name on the sequencer.

        Returns:
            Any: Referenced sequencer attribute value.
        """
        return eval(f'self._sequencer.{name}')

    def get_sequence_prefix(self, sequence_name):
        """
        Build the uppercase-letter prefix for a sequence name or object.

        Args:
            sequence_name (str|object): Sequence name string or object exposing
                a name attribute.

        Returns:
            str: Uppercase-letter prefix, or an empty string if it cannot be
            derived.
        """
        prefix = ''

        if isinstance(sequence_name, str):
            _name = sequence_name
        else:
            _name = sequence_name.name

        try:
            prefix = re.sub('[^A-Z]', '', _name)
        except Exception:
            pass

        return prefix

    def update_single_parameter(self, device_name, value, sequence=None):
        """
        Update one parameter value in the JSON database.

        Args:
            device_name (str): Unprefixed parameter name to update.
            value: New parameter value.
            sequence (str|object|None): Sequence name or object used to build
                the parameter prefix.

        Side effects:
            Refreshes the database from disk, updates the matching parameter in
            self._registered_params, and serializes the database back to JSON.
        """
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

    def save_registered_parameters(self, sequence):
        """
        Persist currently registered parameters for a sequence.

        Args:
            sequence: Sequence object whose prefix should be refreshed in the
                database.

        Side effects:
            Keeps the latest stored values for other sequence prefixes, writes
            registered values for the current sequence, serializes the database,
            and prints a completion message.
        """
        self.deserialize()
        sequence_prefix = re.sub('[^A-Z]', '', sequence.name)

        for d in self._database.get('device_params'):
            k = d.device_name
            v = d.value
            if k.startswith(sequence_prefix):
                continue
            # Use latest DB value
            self._registered_params[k] = v

        self._database['device_params'] = [
            Parameter(k, v) for k, v in self._registered_params.items()]
        self.serialize()
        print('Parameter DB Updated!')

    def serialize(self):
        """
        Write the parameter database to JSON.

        Side effects:
            Writes self._database to control/parameter_database.json using
            ParameterJSONEncoder.
        """
        with open(self.db_file_path, 'w+') as f:
            json.dump(self._database, f, cls=ParameterJSONEncoder,
                      indent=4, sort_keys=True)

    def deserialize(self):
        """
        Load the parameter database from JSON.

        Side effects:
            Sets self._database from control/parameter_database.json. If the
            file does not exist, initializes self._database to an empty list.
        """
        try:
            with open(self.db_file_path, 'r') as f:
                self._database = json.load(f, cls=ParameterJSONDecoder)

        except FileNotFoundError:
            self._database = []

    def register_param(self, key, processor=None, group=None, show='auto'):
        """
        Add a parameter to the in-memory registration cache.

        Args:
            key (str): Fully qualified parameter key.
            processor: Parameter value or ARTIQ argument processor.
            group: Unused compatibility argument.
            show: Unused compatibility argument.
        """
        self._registered_params[key] = processor

    def get_root_sequence_name(self, sequence):
        """
        Return the top-level root sequence name for a sequence object.

        Args:
            sequence: Sequence or experiment object with name, root, and
                is_subsequence attributes.

        Returns:
            str: Name of the root experiment for subsequences, otherwise the
            sequence's own name.
        """
        sequence_name = sequence.name
        if sequence.is_subsequence:
            sequence_trace = sequence
            while (sequence_trace.root != sequence_trace):
                sequence_name = sequence_trace.root.name
                sequence_trace = sequence_trace.root
        return sequence_name

    def get_arguments_from_h5(self, filename):
        """
        Load stored experiment arguments from an HDF5 file.

        Args:
            filename (str): HDF5 file containing an encoded expid dataset.

        Returns:
            dict: Stored arguments, or an empty dict when the file does not
            exist.
        """
        arguments = {}
        if os.path.exists(filename):
            with h5py.File(filename, 'r') as hf:
                expid = hf['expid'][()]
                expid = pyon.decode(expid)
                arguments = expid.get('arguments')
        return arguments

    def save_file(self, filename, data):
        """
        Save an expid payload to an HDF5 file.

        Args:
            filename (str): Output HDF5 filename.
            data (dict): Data encoded with sipyco.pyon and written to expid.

        Side effects:
            Creates or overwrites the target HDF5 file.
        """
        with h5py.File(filename, 'w') as hf:
            expid = pyon.encode(data)
            hf['expid'] = expid

    def save_registered_parameters_to_h5(self, sequence):
        """
        Save registered parameters to per-sequence and global HDF5 snapshots.

        Args:
            sequence: Sequence object used to derive the per-sequence filename.

        Side effects:
            Updates '<root_sequence>_params.h5' and '_params.h5' with the
            current registered parameter cache. Existing arguments are preserved
            and updated with current values.
        """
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
        """
        Populate the in-memory cache from the JSON database.

        Args:
            sequence: Sequence object associated with this database. Currently
                unused, kept for interface compatibility.

        Side effects:
            Copies stored device_params entries into self._registered_params.
        """
        try:
            arguments = {p.device_name: p.value
                         for p in self._database.get('device_params')}
            for k, v in arguments.items():
                self._registered_params[k] = v
        except Exception:
            pass
