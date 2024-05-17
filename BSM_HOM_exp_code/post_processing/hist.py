import seaborn as sns
import matplotlib.pyplot as plt
import numpy as np
import argparse
import csv

def plotter(filename):
    print(filename)
    with open(filename, 'r') as csv_f:
        reader = csv.DictReader(csv_f) # read rows into a dictionary format
        data1, data3 = [], []

        for r in reader:
            for k, v in r.items():
                if k == 'ttl_3' and v != "-1.0":
                    data3.append(float(v))
                if k == 'ttl_1' and v != "-1.0":
                    data1.append(float(v))

                if k == 'ttl3_marker_diff':
                    ttl3_diff_vline = float(v)
                if k == 'ttl1_marker_diff':
                    ttl1_diff_vline = float(v)
                if k == 'pre_detect_marker_diff':
                    ttl_in_start_line = float(v)
                if k == 'pre_detect_marker_diff3':
                    ttl3_in_start_line = float(v)
                if k == 'marker_diff':
                    cycle_vline = float(v)
                if k == 'ttl7_diff':
                    ttl7_vline = float(v)
                if k == 'ttl5_diff':
                    ttl5_vline = float(v)

    print(len(data3), len(data1))
    data1 = np.array(data1)
    data3 = np.array(data3)
    # Sample data
    # data = np.random.randn(1000)

    # Compute the histogram
    #hist, bin_edges = np.histogram(data, bins='auto')

    # Plot the histogram
    #plt.bar(bin_edges[:-1], hist, width=np.diff(bin_edges), edgecolor='black')
    #plt.show()

    # Set the aesthetic style of the plots
    sns.set(style="darkgrid")

    # Create histogram
    data1_n_points = len(data1)
    data3_n_points = len(data3)
    ax = sns.histplot(data1, bins=10000, color='blue', kde=False,
                      label=f'TTL1 SNSPD (Ch2) detection (Data points: {data1_n_points})')
    ax2 = sns.histplot(data3, bins=10000, color='pink', kde=False,
                      label=f'TTL3 SNSPD (Ch4) detection (Data points: {data3_n_points})')

    plt.axvline(x=ttl5_vline, color='green', linestyle='solid', label='TTL5 start time')
    plt.axvline(x=ttl7_vline, color='black', linestyle='dashdot', label='TTL7 start time')
    plt.axvline(x=ttl1_diff_vline, color='magenta', linestyle='solid', label='TTL1 measurement end time')
    plt.axvline(x=ttl3_diff_vline, color='orange', linestyle='dashdot', label='TTL3 measurement end time')
    plt.axvline(x=ttl_in_start_line, color='yellow', linestyle='dotted', label='TTL measurement start time')
    plt.axvline(x=ttl3_in_start_line, color='cyan', linestyle='dotted', label='TTL3 measurement start time')
    plt.axvline(x=cycle_vline, color='red', linestyle='dashed', label='Cycle end time')

    # Add title and labels
    plt.legend(title='Legend')
    plt.title('Histogram')
    plt.xlabel('Time from marker start (s)')
    plt.ylabel('Photon counts')
    ax.set_xlim(0, 15e-5)
    ax.set_ylim(0, 200000)

    # Show plot
    plt.show()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        prog='HistogramPlotter from CSV',
        description='Plots Histogram from CSV format experiment file')

    parser.add_argument('filename')
    args = parser.parse_args()
    plotter(args.filename)
