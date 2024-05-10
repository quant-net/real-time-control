import argparse
import csv
import matplotlib.pyplot as plt
import seaborn as sns


class CoincidenceCountsAnalyzer:
    def parse_data(self, filename):
        cache = {}
        measurement_attrs = {}
        with open(filename, 'r') as csv_f:
            reader = csv.DictReader(csv_f) # read rows into a dictionary format
            for idx, r in enumerate(reader):
                if idx == 0:
                    st = float(r.get('ttl7_diff'))
                    et = float(r.get('ttl3_marker_diff'))
                    total_window_size = et - st
                    measurement_attrs.update(
                        total_window_size=total_window_size,
                        start_time=st,
                        end_time=et)


                for k, v in r.items():
                    idx_cache = cache.setdefault(idx, {})
                    if k == 'ttl_3':
                        idx_cache['t3'] = float(v)
                    elif k == 'ttl_1':
                        idx_cache['t1'] = float(v)
        return cache, measurement_attrs

    def main(self, filename):
        data, measurement_attrs = self.parse_data(filename)
        n_bins = 10
        total_window_size = measurement_attrs.get('total_window_size')
        #print(total_window_size)
        bin_size = total_window_size / n_bins
        bins = []
        st = measurement_attrs.get('start_time')
        for idx, t in enumerate(range(n_bins)):
            et = st+bin_size
            bins.append([st, et])
            #if idx == 0:
            #    print('bin_size', et-st)
            st = et
        #print(bins)
        coincidence_count = 0
        data1, data3 = [], []
        coincidence_hist = {}
        detector_offset = 30e-9 # ns
        for idx, store in data.items():
            t1 = store.get('t1') + detector_offset
            t3 = store.get('t3')

            if not any(-1 == v for v in (t1, t3)):
                if abs(t1-t3) <= 80e-9:
                    coincidence_count += 1

                for b in bins:
                    b1, bn = b
                    k = f'{b1},{bn}'
                    if all(b1 <= t <= bn for t in (t1, t3)):
                        count = coincidence_hist.setdefault(k, 0) + 1
                        coincidence_hist[k] = count
                    else:
                        coincidence_hist.setdefault(k, 0)
        #print(coincidence_hist)
        print(coincidence_count)



if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        prog='Coincidence Counts Calculator',
        description='Calculates coincidence counts for the BSM setup')
    parser.add_argument('filename')
    args = parser.parse_args()

    analyzer = CoincidenceCountsAnalyzer()
    analyzer.main(args.filename)
