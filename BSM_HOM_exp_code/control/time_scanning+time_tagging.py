from artiq.experiment import *
from datetime import datetime as dt
from sequences.utils import create_parent_path, save_dataset
import numpy as np
import time


class TimeScanning(EnvExperiment):

    def build(self):
        self.g_start_time = dt.now()
        print('Start time:', self.g_start_time)
        self.setattr_device("core")
        self.setattr_device("ttl0") # Loop back from TTL8
        self.setattr_device("ttl1") # Function Generator
        self.setattr_device("ttl3") # SNSPD input

        self.setattr_device("ttl4") # Black cable
        self.setattr_device("ttl7") # Green cable
        self.setattr_device("ttl9") # Trigger for time tagger
        self.setattr_device("ttl8") # Loop back to TTL0

        self.ttl_ins = [self.ttl1, self.ttl3]

        self.setattr_argument(
            'n_runs', NumberValue(precision=0, default=10,
                                  scale=1, step=0, type='int'))
        self.setattr_argument(
            'measurement', NumberValue(precision=0, default=10,
                                       scale=1, step=0, type='int',
                                       unit=us))

        self.setattr_argument(
            'offset', NumberValue(precision=0, default=90240,
                                       scale=1, step=0, type='int',
                                       unit=us))
        self.setattr_argument(
            'scan_duration',
            Scannable(global_max=1000,
                      global_min=0,
                      default=CenterScan(0, 48, 3)))

        #self.offset = 90300 # (Values from 20240416)
        #self.offset = 90240 # (Values from 20240417)

        # 78us # 6 # 6-7 ns span (delay between 2 arms in BSM setup)
        self.setattr_argument(
            'use_time_scan', BooleanValue(default=False))        
        self.datasets = [f'ttl_{t.channel}' for t in self.ttl_ins]
        dataset_fields = ('marker', 'marker_diff',
                          'ttl9_diff', 'ttl4_diff', 'ttl7_diff',
                          'pre_detect_marker_diff', 'pre_detect_marker_diff3',
                          'ttl1_marker_diff',
                          'ttl3_marker_diff')
        for f in dataset_fields:
            self.datasets.append(f)

        self.is_store_data = False
        if self.n_runs > 0:
            self.is_store_data = True
        if self.is_store_data:
            for d_name in self.datasets:
                self.set_dataset(d_name,
                                 np.full(self.n_runs, np.nan),
                                 broadcast=False)

        self.run_idx = 0
        print('Build time:', (dt.now() - self.g_start_time))

    def prepare(self):
        p_start_time = dt.now()
        self.scan_duration = [int(n) for n in self.scan_duration]
        self.scan_duration.sort()
        self.meas_time = self.measurement * us
        print('Use time scan:', self.use_time_scan)
        print('Number of runs:', self.n_runs)
        print('Measurement window:', self.measurement, 'us')
        print('IM Trigger offset:', self.offset, 'ns')
        print('Prepare time:', (dt.now() - p_start_time))

    def analyze(self):
        print('Analyzing...')
        a_start_time = dt.now()
        print(dt.now() - self.g_start_time)
        save_path = create_parent_path()
        measurements = []
        for d_name in self.datasets:
            measurements.append(self.get_dataset(d_name).copy())

        save_dataset(save_path,
                     self.datasets,
                     measurements,
                     'snspd_timestamps')
        print(f'File saved to: {save_path} ')
        print('Analyze time:', (dt.now() - a_start_time))
        print('Overall time:', (dt.now() - self.g_start_time))

    @kernel
    def run(self):
        self.core.reset()
        self.ttl4.off()
        self.ttl7.off()
        self.ttl9.off()
        delay(1*s)

        pulse_duration = 20
        direction = 1
        scan_idx = 0
        count = 0

        if self.use_time_scan:
            print('Delay:', self.scan_duration[scan_idx], 'ns')
            
        if self.n_runs == 0:
            print('Run forever...')
            condition = True
        else:
            condition = self.run_idx < self.n_runs

        last = 0
        sum_duration = 0
        
        while condition:
            self.core.break_realtime()
            # self.core.reset()

            now = now_mu()
            with sequential:

                d_duration = 20
                # delay(10 * ns)
                # now = self.core.get_rtio_counter_mu()

                delay(1 * ns)
                self.ttl9.pulse(pulse_duration * ns)

                with parallel:
                    with sequential:
                        trigger5 = now_mu()
                        t5_marker_diff = self.core.mu_to_seconds(trigger5-now)
                        self.ttl4.pulse(pulse_duration * ns)
                    
                    with sequential:
                        d_duration = self.offset

                        if self.use_time_scan:
                            d_duration += self.scan_duration[scan_idx]
                            if count == self.n_runs:
                                if scan_idx + 1 == len(self.scan_duration):
                                    direction = -1
                                elif scan_idx == 0:
                                    direction = 1
                                scan_idx += direction
                        delay(d_duration * ns)
                        trigger7 = now_mu()
                        t7_marker_diff = self.core.mu_to_seconds(trigger7-now)
                        self.ttl7.pulse(pulse_duration * ns)

                    with sequential:
                        delay(d_duration * ns)                        
                        self.get_measurements(now)


                delay(0.01 * us) # lowest 30ns
                if self.is_store_data:
                    self.mutate_dataset(self.datasets[-9], self.run_idx,
                                        self.core.mu_to_seconds(now))
                    self.mutate_dataset(self.datasets[-6], self.run_idx, t5_marker_diff)
                    self.mutate_dataset(self.datasets[-5], self.run_idx, t7_marker_diff)
                #with parallel:
                #    self.ttl4.off()
                #    self.ttl7.off()
                #    self.ttl1.off()
                #    self.ttl3.off()
                #    self.ttl12.off()

                if self.use_time_scan:
                    count += 1

                    if count > self.n_runs:
                        count = 0
                        print('20 second sleep...zzz')
                        time.sleep(20)
                        countdown = 5
                        while countdown > 0:
                            print('Another ', countdown, 'seconds')
                            time.sleep(1)
                            countdown -= 1
                        print('Now!')
                        print('Delay:', self.scan_duration[scan_idx], 'ns')

                # marker_diff = self.core.mu_to_seconds(now-last)
                self.core.wait_until_mu(now_mu())
                last = now

                cycle_marker = now_mu()
                marker_diff = self.core.mu_to_seconds(cycle_marker-now)
                if self.is_store_data:
                    self.mutate_dataset(self.datasets[-8], self.run_idx, marker_diff)
                self.run_idx += 1
                if self.run_idx == self.n_runs and self.n_runs > 0:
                    condition = False
                self.core.wait_until_mu(now_mu())
            # delay(10*us)
            # Original setting: Every 100us, issue pulse around 7.5V for 200ns
            
    @kernel
    def get_measurements(self, marker_start_time):
        t_ptr = 0
        edgedetects = [0] * 2
        marker_rise = [0] * 2
        # self.core.wait_until_mu(now_mu())    

        at_mu(now_mu())
        pre_detect_trigger = now_mu()
        pre_detect_marker_diff = self.core.mu_to_seconds(pre_detect_trigger-marker_start_time)
        with parallel:
            with sequential:
                edgedetects[t_ptr] = self.ttl_ins[t_ptr].gate_rising(self.meas_time)
            with sequential:
                t_ptr += 1
                edgedetects[t_ptr] = self.ttl_ins[t_ptr].gate_rising(self.meas_time)


        delay(100*ns) # Needed to reestablish positive slack
        self.core.wait_until_mu(now_mu())
        t_ptr = 0
        with parallel:
            marker_rise[t_ptr] = now_mu()
            marker_rise[t_ptr+1] = now_mu()

        t_ptr = 0
        for t in self.ttl_ins:
            t_edge = t.timestamp_mu(edgedetects[t_ptr])
            if self.is_store_data:
                if t_edge == -1:
                    self.mutate_dataset(self.datasets[t_ptr], self.run_idx, t_edge)
                else:
                    diff = self.core.mu_to_seconds(t_edge-marker_start_time)
                    self.mutate_dataset(self.datasets[t_ptr], self.run_idx, diff)
            t_ptr += 1

        t_ptr = 0
        for t in self.ttl_ins:
            if t_ptr > 0:
                diff = self.core.mu_to_seconds(marker_rise[t_ptr]-marker_start_time)
            else:
                diff = self.core.mu_to_seconds(marker_rise[t_ptr]-marker_start_time+120)
            if self.is_store_data:
                self.mutate_dataset(self.datasets[-2+t_ptr], self.run_idx, diff)
            t_ptr += 1

        # Clear out TTL ins
        with parallel:
            for t in self.ttl_ins:
                while t.timestamp_mu(now_mu()) >= 0:
                    pass

        if self.is_store_data:
            self.mutate_dataset(self.datasets[-4], self.run_idx, pre_detect_marker_diff)
            # self.mutate_dataset(self.datasets[-3], self.run_idx, pre_detect_marker_diff3)
            
        self.core.wait_until_mu(now_mu())
