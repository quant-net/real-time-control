"""
HDF5 experiment result export utility.

This module reads ARTIQ HDF5 result files, extracts scan values, per-point
results, raw counts, experiment metadata, and run timestamps, then writes CSV
files into a configured experiment-results directory.
"""

from configparser import ConfigParser
from datetime import datetime as dt
from pathlib import Path

import argparse
import h5py
import numpy as np
import json

__author__ = 'You-Wei Cheah, Elia Perego'


class H5FileParser:
    """
    Parser for exporting ARTIQ HDF5 experiment datasets to CSV.

    H5FileParser loads the experiment results root directory from config.txt,
    creates a dated output folder for each run, and writes separate CSV files
    for scan results and raw readouts.
    """

    def __init__(self):
        """
        Initialize parser configuration.

        Side effects:
            Reads config.txt and stores the configured experiment results root
            folder in self.exp_folder_path.
        """
        self.exp_results_section = 'EXP_RESULTS'
        self.folder_config_key = 'ROOT_FOLDER'
        self._get_config_params()

    def _get_config_params(self):
        """
        Load export directory settings from config.txt.

        The config file is expected two directories above the current working
        directory and must contain an EXP_RESULTS section with a ROOT_FOLDER
        entry.

        Raises:
            Exception: If config.txt is missing or ROOT_FOLDER cannot be read.
        """
        config_parser = ConfigParser()
        config_file_path = Path(Path.cwd().parent.parent / 'config.txt')

        if not config_file_path.exists:
            raise Exception(f'{config_file_path} does not exist')

        with open(config_file_path) as cfg:
            config_parser.read_file(cfg)

            if config_parser.has_section(self.exp_results_section):
                try:
                    self.exp_folder_path = config_parser.get(
                        self.exp_results_section, self.folder_config_key)
                    if self.exp_folder_path.startswith('~'):
                        self.exp_folder_path = Path(self.exp_folder_path).expanduser()
                except Exception as e:
                    exception_str = (f'Cannot get {self.folder_config_key} in section '
                                     f'{self.exp_results_section}. Exception: {e}')
                    raise Exception(exception_str)

    def create_exp_directory(self, *sub_directories: list):
        """
        Create an experiment output directory under the configured root.

        Args:
            *sub_directories: Directory names appended to self.exp_folder_path.

        Returns:
            Path: Full path to the created directory.

        Side effects:
            Creates the directory and any missing parents.
        """
        full_path = Path(self.exp_folder_path)
        for sub_directory in sub_directories:
            full_path = Path(full_path) / sub_directory
        full_path.mkdir(parents=True, exist_ok=True)
        return full_path

    def convert_h5datasets_to_csv(self, filename):
        """
        Export scan results and readouts from an ARTIQ HDF5 file.

        Args:
            filename (str|Path): HDF5 file to inspect.

        Expected datasets:
            *.stats.counts: Raw per-shot count data.
            *.stats.scan_values: Scan x values.
            *.stats.results: Processed scan result arrays.

        Side effects:
            Creates an output folder named by run date, experiment class, and
            start time. Writes scan_results.csv and readouts.csv into it.
        """
        with h5py.File(filename, 'r') as hf:
            # Keys are: ['archive', 'artiq_version', 'datasets', 'expid',
            #            'rid', 'run_time', 'start_time']
            datasets = hf['datasets']

            # Get counts
            counts_key = next(k for k in datasets.keys() if k.endswith('stats.counts'))
            counts = np.array(datasets.get(counts_key))

            # Get scan values
            scan_values_key = next(k for k in datasets.keys() if k.endswith('stats.scan_values'))
            scan_values = np.array(datasets.get(scan_values_key))

            # Get results
            results_key = next(k for k in datasets.keys() if k.endswith('stats.results'))
            results = np.array(datasets.get(results_key))

            # Combine scan values and results
            res = []
            for i in range(len(scan_values)):
                r = [scan_values[i]]
                for j in range(len(results[i])):
                    r.append(results[i][j])
                res.append(r)

            # Get parameters
            class_attributes_str = np.array(hf['expid']).item().decode('utf-8')
            attributes = json.loads(class_attributes_str)
            class_name = attributes.get('class_name')

            # Get time
            start_time_stamp = np.array(hf['start_time']).item()
            start_time = dt.fromtimestamp(start_time_stamp)
            date_str = str(start_time.date())

            # Create folder and save data
            self.store_dir = self.create_exp_directory(date_str, class_name, start_time.strftime("%H%M.%S"))
            np.savetxt(Path(self.store_dir / 'scan_results.csv'), res, delimiter=',')
            np.savetxt(Path(self.store_dir / 'readouts.csv'), counts, delimiter=',')


if __name__ == '__main__':
    # Run the HDF5-to-CSV exporter from the command line.
    parser = argparse.ArgumentParser(
        prog='H5 file inspector')
    parser.add_argument('filename')
    args = parser.parse_args()

    h5_file_parser = H5FileParser()
    h5_file_parser.convert_h5datasets_to_csv(args.filename)
