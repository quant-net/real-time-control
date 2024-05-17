import argparse
import h5py
import csv


def dump(filename, output_filename):
    with h5py.File(filename, 'r') as hf:
        with open(output_filename, 'w') as csv_f:
            writer = csv.writer(csv_f)
            new_keys = [k for k in hf.keys()]
            # print(new_keys)
            writer.writerow(new_keys)
            columns = []
            for k in new_keys:
                #lookup_k = f'n_photons_{k}'
                #d = hf[lookup_k]
                d = hf[k]
                columns.append(d[:])


            rows = []
            for idx, c in enumerate(columns):
                if idx == 0:
                    for c_e in c:
                        rows.append([c_e])
                else:
                    for r, c_e in zip(rows, c):
                        r.append(c_e)
            for r in rows:
                writer.writerow(r)



if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        prog='H5toCSV converter',
        description='Converts HDF5 to CSV')
    parser.add_argument('filename')
    parser.add_argument('output_filename')
    args = parser.parse_args()
    dump(args.filename, args.output_filename)
