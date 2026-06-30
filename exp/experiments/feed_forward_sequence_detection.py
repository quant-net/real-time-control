from artiq.experiment import EnvExperiment, BooleanValue, StringValue
from artiq.experiment import at_mu, kernel, now_mu, parallel, rpc
from artiq.language.units import s, ns
import numpy as np
import time
import datetime as dt
from sequences.utils import create_parent_path, save_csv, save_dataset

__author__ = 'You-Wei Cheah, Swapnil Patel'


class FeedForwardSequenceDetection(EnvExperiment):
    """Diagnostic experiment for trigger, photon detection, and feed-forward timing."""

    def build(self):
        """Register TTL devices, datasets, and user arguments."""
        self.g_start_time = dt.datetime.now()
        self.ttl_ins = ["ttl0", "ttl1", "ttl2", "ttl3"]
        self.ttl_outs = ["ttl7", "ttl8", "ttl13"]
        devices = ["core", *self.ttl_ins, *self.ttl_outs]

        for d in devices:
            self.setattr_device(d)

        self.ttl_trigger = self.ttl0
        self.ttl_in_1 = self.ttl1
        self.ttl_in_2 = self.ttl2
        self.ttl_out = self.ttl7
        self.ttl_out_test_1 = self.ttl8
        self.ttl_out_test_2 = self.ttl13
        # self.ttl_in_2 = self.ttl3  # For testing with TTL

        self.trigger_meas_time = 300*s
        self.detect_meas_mu = 2000
        self.trigger_time = 8*ns

        # Tie bin_size and max_events together to prevent indexing errors
        self.bin_size = 50000  # 5000000
        self.max_events = self.bin_size

        self.click_dataset = 'click_idx'
        self.trigger_dataset = 'trigger_ts'
        self.detection_dataset = 'detect_ts'

        self.datasets = [
            self.trigger_dataset,
            self.detection_dataset,
            self.click_dataset,
        ]

        for dataset in self.datasets:
            self.set_dataset(
                dataset,
                np.full(self.bin_size, np.nan),
                broadcast=False,
                persist=False)

        self.setattr_argument('date_time', StringValue(default=False))
        self.setattr_argument('off_mode', BooleanValue(default=False))

    def prepare(self):
        """Optionally wait until a scheduled date_time before running."""
        if self.date_time is False:
            pass
        else:
            run_at = dt.datetime.strptime(f'{self.date_time}.000000',
                                          '%Y-%m-%d_%H:%M:%S.%f')
            now = dt.datetime.now()
            delta = run_at - now
            print(f'Run at: {run_at}')
            print(f'Now: {now}')
            print(delta.total_seconds())
            if delta.total_seconds() > 0:
                time.sleep(delta.total_seconds())

    def analyze(self):
        """Collect saved timestamps, write CSV/HDF5-style outputs, and print counts."""
        print('Analyzing...')
        trigger_count = 0
        count = 0
        data_cols = []

        for t, d, c in zip(*(self.get_dataset(d) for d in self.datasets)):
            if np.isnan(t):
                pass
            else:
                if not np.isnan(d):
                    data_cols.append([t, d, c])
                    count += 1
                if not np.isnan(t):
                    trigger_count += 1

        a_start_time = dt.datetime.now()
        print(dt.datetime.now() - self.g_start_time)

        save_path = create_parent_path()
        measurements = []
        for d_name in self.datasets:
            measurements.append(self.get_dataset(d_name).copy())

        save_csv(save_path, data_cols,
                 ['trigger_ts', 'detect_ts', 'click_ch'],
                 'ff_timestamps')

        save_dataset(save_path,
                     self.datasets,
                     measurements,
                     'ff_timestamps')

        print(f'File saved to: {save_path} ')
        print('Analyze time:', (dt.datetime.now() - a_start_time))
        print('Overall time:', (dt.datetime.now() - self.g_start_time))
        print(f'Photons: {count}, Triggers: {trigger_count}')

    @kernel
    def run(self):
        """Listen for triggers, detect photons, emit feed-forward pulses, and log events."""

        with parallel:
            while self.ttl_trigger.timestamp_mu(now_mu()) >= 0:
                pass
            while self.ttl_in_1.timestamp_mu(now_mu()) >= 0:
                pass
            while self.ttl_in_2.timestamp_mu(now_mu()) >= 0:
                pass

        for d in self.ttl_ins:
            print(d, 'Cleared')

        print('Clearing...')
        self.core.reset()
        self.ttl_out.off()
        self.ttl_out_test_1.off()
        self.ttl_out_test_2.off()
        print('Turn off TTL outs')

        # Pre-calculate machine units
        photon_delay = 8000
        window = 2000  # 2000
        margin = 5000  # 4000
        half_us = 100  # 100

        ch_idx_events = [0] * self.max_events
        click_ts_events = [0.0] * self.max_events
        trigger_ts_events = [0.0] * self.max_events
        print('Waiting...')
        self.core.break_realtime()

        triggers_received = 0
        photons_detected = 0

        # t_0 = now_mu()

        # Open a XX-second continuous listening window
        # YWC: Note that max events should probably be tied to gate_rising time here
        # SP: yes noted and agree. also to the number of events downhill.
        gate_end_mu = self.ttl_trigger.gate_rising(self.trigger_meas_time)
        # timeout_ticks = self.core.seconds_to_mu(10 * s)

        for i in range(self.max_events):

            # Test only
            # with parallel:
            #    self.ttl_out_test_1.on()
            #    self.ttl_out_test_2.on()

            # 1. Wait for trigger
            t_edge = self.ttl_trigger.timestamp_mu(gate_end_mu)

            # t_edge = 1  # Test only
            # t_edge = self.ttl_trigger.timestamp_mu(now_mu() + timeout_ticks)

            if t_edge >= 0:
                triggers_received += 1

                # 2. Snap timeline exactly to the incoming TTL timestamp
                window_start = t_edge + photon_delay - half_us
                at_mu(window_start)

                # at_mu(now_mu()) # Test only

                # cedges_2 = self.ttl_in_2.gate_rising_mu(window)

                # at_mu(window_start)
                # cedges_1 = self.ttl_in_1.gate_rising_mu(window)

                # 3. Open detection window for the 393 photon
                # iedges = self.ttl_in.gate_rising_mu(window)
                # i_edge = self.ttl_in.timestamp_mu(iedges)

                # self.core.break_realtime() # Test only
                with parallel:
                    cedges_1 = self.ttl_in_1.gate_rising_mu(window)
                    cedges_2 = self.ttl_in_2.gate_rising_mu(window)

                # with parallel:
                # t_edge_2 = self.ttl_in_2.timestamp_mu(cedges_2)
                t_edge_1 = self.ttl_in_1.timestamp_mu(cedges_1)
                t_edge_2 = self.ttl_in_2.timestamp_mu(cedges_2)
                # t_edge_1 = self.ttl_in_1.timestamp_mu(cedges_1)

                # t_edge_1 = -1
                # t_edge_2 = -1
                if t_edge_1 >= 0 or t_edge_2 >= 0:
                    photons_detected += 1
                    t_photon_mu = -1
                    t_ref = t_photon_mu
                    ch_idx = -1

                    if t_edge_1 >= 0 and t_edge_2 >= 0:
                        if t_edge_2 < t_edge_1:
                            t_photon_mu = t_edge_2
                            t_ref = t_edge_1
                            ch_idx = 2
                        else:
                            t_photon_mu = t_edge_1
                            t_ref = t_edge_2
                            ch_idx = 1

                    elif t_edge_2 >= 0:
                        t_photon_mu = t_edge_2
                        t_ref = t_photon_mu
                        ch_idx = 2
                    elif t_edge_1 >= 0:
                        t_photon_mu = t_edge_1
                        t_ref = t_photon_mu
                        ch_idx = 1

                # if t_edge_1 >= 0:
                #    photons_detected += 1
                #    t_photon_mu = -1
                #    t_ref = t_photon_mu
                #    ch_idx = -1

                #    if t_edge_1 > 0:
                #        t_photon_mu = t_edge_1
                #        t_ref = t_photon_mu
                #        ch_idx = 1

                    # 4. Fire FF pulse back (CRITICAL: Do this BEFORE saving datasets)
                    at_mu(t_ref + margin)
                    #     #at_mu(i_edge + margin)
                    self.ttl_out.pulse(self.trigger_time)

                    # 5. Log photon detection
                    click_ts_events[i] = self.core.mu_to_seconds(t_photon_mu)
                    ch_idx_events[i] = ch_idx

                    # self.mutate_dataset(self.detection_dataset, i,
                    #                     self.core.mu_to_seconds(i_edge))

                # 6. Log the trigger and a dummy start time to satisfy your zip loop in analyze()
                # with parallel:
                # YWC: Overflow when calling these
                trigger_ts_events[i] = self.core.mu_to_seconds(t_edge)

                # 7. Advance timeline to absorb RPC latency and prevent underflows on the next loop
                self.core.break_realtime()
                # delay(2*ms) # Can find out the exact time later. it be this order.
                # Test only
                # with parallel:
                #    self.ttl_out_test_1.off()
                #    self.ttl_out_test_2.off()

            else:
                # The XX-second hardware timeout expired with no events
                break

        ch1_cnt, ch2_cnt = 0, 0
        for i in range(self.max_events):
            trigger_ts = trigger_ts_events[i]
            click_ts = click_ts_events[i]
            ch_idx = ch_idx_events[i]

            if trigger_ts != 0.0:
                self.mutate_dataset(self.trigger_dataset, i, trigger_ts)
            if click_ts != 0.0:
                self.mutate_dataset(self.detection_dataset, i, click_ts)
            if ch_idx >= 0:
                if ch_idx == 1:
                    ch1_cnt += 1
                elif ch_idx == 2:
                    ch2_cnt += 1
                self.mutate_dataset(self.click_dataset, i, ch_idx)
        print("Ch1 Counts: ", ch1_cnt, " | Ch2 counts: ", ch2_cnt)
        self.report_results(triggers_received, photons_detected)

    @rpc(flags={"async"})
    def report_results(self, trig_count, phot_count):
        """Print trigger and photon totals from the kernel run."""
        print("--- Diagnostic Complete ---")
        print(f"Triggers Received:  {trig_count}")
        print(f"Photons Detected:   {phot_count}")
