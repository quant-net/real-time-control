import argparse
import json
import h5py
from sipyco import pyon
from pathlib import Path


class JsonH5Handler:
    """Convert ARTIQ expid payloads between JSON files and HDF5 files."""

    def json_converter(self, path_obj):
        """
        Convert a JSON expid payload to an HDF5 file.

        Args:
            path_obj (Path): Path to the JSON input file.

        Side effects:
            Writes '<stem>.h5' next to the input file with the encoded expid.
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

    def h5_converter(self, path_obj):
        """
        Convert an HDF5 expid payload to a JSON file.

        Args:
            path_obj (Path): Path to the HDF5 input file.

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

    def file_handler(self, filename):
        """
        Convert a JSON or HDF5 file based on its extension.

        Args:
            filename (str): Input file path ending in .json or .h5.

        Raises:
            Exception: If the extension is not recognized.
        """
        path_obj = Path(filename)
        file_ext = path_obj.suffix

        if file_ext.endswith('h5'):
            self.h5_converter(path_obj)
        elif file_ext.endswith('json'):
            self.json_converter(path_obj)
        else:
            raise Exception(f'Unrecognized file extension: {file_ext}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('filename')
    args = parser.parse_args()

    JsonH5Handler().file_handler(args.filename)
