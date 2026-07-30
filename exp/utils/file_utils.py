import argparse
import csv
import json
import h5py
import os

from datetime import datetime as dt
from sipyco import pyon
from pathlib import Path

__author__ = 'You-Wei Cheah'


class ExpDataCollectionHandler:
    """
    Organize experiment results and write them to CSV or HDF5 files.

    Results are grouped beneath the current working directory by date and run
    number, using the layout ``YYYY/MM/DD/NNN``. The methods are stateless and
    are intended to be called on the class rather than on an instance.
    """

    def create_parent_path():
        """
        Create and return the next run directory for the current date.

        Existing numeric directory names beneath ``YYYY/MM/DD`` are treated as
        run numbers. The new directory uses the next number after the largest
        existing run, padded to three digits. Non-numeric entries are ignored.
        If the date has no existing runs, numbering starts at ``000``.

        Returns:
            str: Relative path to the run directory in ``YYYY/MM/DD/NNN``
            format.

        Side effects:
            Creates the date and run directories beneath the current working
            directory when they do not already exist.
        """
        ts = dt.now()
        date_zpadding = 2
        runs_zpadding = 3

        year = ts.year
        zmonth = str(ts.month).zfill(date_zpadding)
        zday = str(ts.day).zfill(date_zpadding)
        time = ts.strftime('%H%M%S')


        date_path = f'{year}/{zmonth}/{zday}'
        max_run = None

        if os.path.exists(date_path):
            folders = os.listdir(date_path)
            for f in folders:
                try:
                    int_f = int(f)
                    if max_run is None:
                        max_run = int_f
                    elif int_f > max_run:
                        max_run = int_f

                except Exception:
                    continue

        if max_run is None:
            max_run = '0'.zfill(runs_zpadding)
        else:
            max_run = f'{max_run+1}'.zfill(runs_zpadding)

        parent_path = f'{date_path}/{max_run}'
        os.makedirs(parent_path, exist_ok=True)
        return parent_path

    def save_csv(parent_path, data: list, header: list, filename: str = None):
        """
        Write tabular experiment data to a CSV file.

        Args:
            parent_path (str): Directory in which to create the output file.
            data (list): Iterable of rows to write after the header.
            header (list): Column names for the first row.
            filename (str, optional): Output filename. A ``.csv`` suffix is
                appended when it is not already present.

        Side effects:
            Creates or replaces the output CSV file.
        """
        ts = dt.now()
        time = ts.strftime('%H%M%S')
        if filename is None:
            fname = f'results_{time}_{modifier}.csv'
        else:
            fname = filename
        if not fname.endswith('csv'):
            fname = f'{fname}.csv'
        full_path = f'{parent_path}/{fname}'

        with open(full_path, "w") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            for row in data:
                writer.writerow(row)



    def save_dataset(parent_path,
                     dataset_names: list, dataset_arrays: list,
                     filename: str = None):
        """
        Store named experiment datasets in an HDF5 file.

        Each item in ``dataset_arrays`` is written under the corresponding name
        in ``dataset_names``.

        Args:
            parent_path (str): Directory in which to create the output file.
            dataset_names (list): Names to assign to the HDF5 datasets.
            dataset_arrays (list): Array-like values to store.
            filename (str, optional): Base output filename. The method appends
                ``.hdf5`` to this value.

        Raises:
            Exception: If the numbers of dataset names and arrays differ.

        Side effects:
            Creates or replaces the output HDF5 file.
        """
        ts = dt.now()
        time = ts.strftime('%H%M%S')

        if filename is None:
            dataset_fname = f'results_{time}_{modifier}.txt'
        else:
            dataset_fname = filename

        full_path = f'{parent_path}/{dataset_fname}'
        if len(dataset_names) != len(dataset_arrays):
            print(len(dataset_names), len(dataset_arrays))
            raise Exception('Length of dataset names does not '
                            'match length of dataset arrays')

        with h5py.File(f'{full_path}.hdf5', 'w') as f:
            for name, array in zip(dataset_names, dataset_arrays):
                f.create_dataset(name, data=array)




class JsonH5Handler:
    """Convert ARTIQ expid payloads between JSON and HDF5 files."""

    def convert_json_to_h5(self, path_obj):
        """
        Convert a JSON file into an HDF5 file containing an encoded expid.

        Args:
            path_obj (Path): JSON input path.

        Side effects:
            Writes '<stem>.h5' next to the input file.
        """
        try:
            output_file_path = Path(path_obj.parent / f'{path_obj.stem}.h5')
            with open(path_obj, 'r') as jf:
                d = json.load(jf)

                with h5py.File(output_file_path, 'w') as output_f:
                    encoded_dict = pyon.encode(d)
                    output_f['expid'] = encoded_dict

        except Exception as e:
            raise e

    def convert_h5_to_json(self, path_obj):
        """
        Convert an HDF5 expid file into JSON.

        Args:
            path_obj (Path): HDF5 input path containing an expid dataset.

        Side effects:
            Writes '<stem>.json' next to the input file.
        """
        try:
            output_file_path = Path(path_obj.parent / f'{path_obj.stem}.json')
            with h5py.File(path_obj, 'r') as hf:
                expid = hf['expid'][()]
                decoded_dict = pyon.decode(expid)

                with open(output_file_path, 'w') as output_f:
                    json.dump(decoded_dict, output_f)

        except Exception as e:
            raise e

    def get_file_handler(self, filename):
        """
        Dispatch conversion based on file extension.

        Args:
            filename (str): Input file path ending in .json or .h5.

        Raises:
            Exception: If the file extension is not recognized.
        """
        path_obj = Path(filename)
        file_ext = path_obj.suffix

        if file_ext.endswith('h5'):
            self.convert_h5_to_json(path_obj)
        elif file_ext.endswith('json'):
            self.convert_json_to_h5(path_obj)
        else:
            raise Exception(f'Unrecognized file extension: {file_ext}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('filename')
    args = parser.parse_args()

    JsonH5Handler().get_file_handler(args.filename)
