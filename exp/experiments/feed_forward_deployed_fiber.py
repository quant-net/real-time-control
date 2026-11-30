from artiq.experiment import BooleanValue, EnvExperiment, NumberValue
from artiq.experiment import delay_mu, delay, kernel, now_mu, parallel
from artiq.language.units import us, ns, dB, MHz
from artiq.language.types import TInt32

from core.experiment_interface import ExperimentInterface, override

import numpy as np

__author__ = 'Swapnil Patel, You-Wei Cheah'


class FeedForwardFiber(ExperimentInterface, EnvExperiment):
    laser_name = ['729', '397', '866', '854', '393', '397_sigma']

    @override
    def exp_devices(self):
        for laser in self.laser_name:
            self.dm.register_device('dds_'+laser)
        self.dm.register_device("feed_forward_trigger")
        self.dm.register_device("ttl_spcm2")
        self.dm.register_device("ttl_spcm1")
        self.dm.register_device("PMT")
        self.dm.register_device("feed_forward_simulated")

    @override
    def exp_parameters(self):
        for laser in self.laser_name:
            self.pm.register_dds_defaults(f'dds_{laser}', on_gui=True)

        # ------------------------------------------------------------------
        # 1. ARGUMENTS
        # ------------------------------------------------------------------
        # Never changing frequency and attenutations
        self.pm.register_parameter("freq_866", NumberValue(default=90.0*MHz, unit="MHz"))
        self.pm.register_parameter("att_866", NumberValue(default=18.0*dB, unit="dB"))
        self.pm.register_parameter("freq_854", NumberValue(default=90.0*MHz, unit="MHz"))
        self.pm.register_parameter("att_854", NumberValue(default=18.0*dB, unit="dB"))

        # --- Doppler Cooling --- Check if we can reuse existing one first
        self.pm.register_parameter("doppler_cooling_time", NumberValue(default=1000*us, unit="us"))
        self.pm.register_parameter("freq_397_cooling", NumberValue(default=217.0*MHz, unit="MHz"))
        self.pm.register_parameter("att_397_cooling", NumberValue(default=25.0*dB, unit="dB"))

        # --- Readout --- Check if we can reuse existing one
        self.pm.register_parameter("pmt_sample_time", NumberValue(default=1000*us, unit="us"))
        self.pm.register_parameter("threshold_pmt_count", NumberValue(
            default=10, type='int', precision=0, scale=1, step=1))
        self.pm.register_parameter("freq_397_readout", NumberValue(default=220.0*MHz, unit="MHz"))
        self.pm.register_parameter("att_397_readout", NumberValue(default=18.0*dB, unit="dB"))

        # --- Atomic Qubit Arguments ---
        self.pm.register_parameter("att_729", NumberValue(default=7.0*dB, unit="dB"))

        # 1. Main Pi Pulse
        self.pm.register_parameter("pi_pulse_freq_729",
                                   NumberValue(default=233.888*MHz, unit="MHz"))
        self.pm.register_parameter("pi_pulse_time_729",
                                   NumberValue(default=8.80*us, unit="us"))
        # 2. Pi/2 Pulse (Feed-forward)
        self.pm.register_parameter("do_pi_over_2_pulse", BooleanValue(False),
                                   )
        self.pm.register_parameter("pi_over_2_pulse_freq_729", NumberValue(default=231.699*MHz, unit="MHz"), )
        self.pm.register_parameter("pi_over_2_pulse_time_729", NumberValue(default=17.65*us, unit="us"), )
        # 3. Second Readout Pulse
        self.pm.register_parameter("do_second_readout", BooleanValue(True), )
        self.pm.register_parameter("second_readout_pi_pulse_freq_729", NumberValue(default=231.699*MHz, unit="MHz"), )
        self.pm.register_parameter("second_readout_pi_time_729", NumberValue(default=17.65*us, unit="us"), )

        # --- Feed Forward and Single Photon Generation ---
        self.pm.register_parameter("repumping_duration", NumberValue(default=3*us, unit="us"), )
        self.pm.register_parameter("state_prep_w_397", BooleanValue(True), )
        self.pm.register_parameter("time_397_sigma", NumberValue(default=3*us, unit="us"), )

        # Initialization should be handled by DDS defaults
        self.pm.register_parameter("freq_397_sigma", NumberValue(default=220*MHz, unit="MHz"), )
        self.pm.register_parameter("att_397_sigma", NumberValue(default=18*dB, unit="dB"), )

        self.pm.register_parameter("remote_trigger_time", NumberValue(8*ns, "ns"), )
        self.pm.register_parameter("ff_wait_delay", NumberValue(51*us, "us"), )  # Est. fiber transit time + 6*us delay
        self.pm.register_parameter("detection_window",
                                   NumberValue(default=2*us, min=0.1*us, unit="us", precision=8))
        self.pm.register_parameter("drive_duration_393",
                                   NumberValue(default=2*us, min=0.1*us, unit="us", precision=8))

        self.pm.register_parameter('freq_393', NumberValue(default=217*MHz, unit="MHz"))
        self.pm.register_parameter('att_393', NumberValue(default=16*dB, unit="dB"))

        self.pm.register_parameter('n_blocks',
                                   NumberValue(default=100, type='int', precision=0, min=1, scale=1, step=1))
        self.pm.register_parameter('n_attempts',
                                   NumberValue(default=100, type='int', precision=0, min=1, scale=1, step=1))
        # The number of shots must be set here.
        self.root.n_shots = self.n_blocks

        # --- Waveplates ---
        # self.rot = self.get_device("thorlabs_rot")
        # self.pm.register_parameter("enable_waveplate_move", BooleanValue(False))
        # self.pm.register_parameter("home_waveplates", BooleanValue(False))
        # self.pm.register_parameter("angle_alpha", NumberValue(default=0, unit="deg", scale=1))
        # self.pm.register_parameter("angle_beta", NumberValue(default=0, unit="deg", scale=1))

        # --- KERNEL INVARIANTS (Performance Optimization) ---
        #
        self.kernel_invariants.update({
            "n_blocks", "n_attempts", "remote_trigger_time", "ff_wait_delay",

            "pi_pulse_freq_729", "pi_pulse_time_729",
            "pi_over_2_pulse_freq_729", "pi_over_2_pulse_time_729",
            "second_readout_pi_pulse_freq_729", "second_readout_pi_time_729",

            "att_729", "att_397_cooling", "att_397_readout", "att_866", "att_854",

            "detection_window", "drive_duration_393",
            "doppler_cooling_time", "pmt_sample_time", "repumping_duration",
            "time_397_sigma", "threshold_pmt_count",

            "freq_397_cooling", "freq_397_readout", "freq_866", "freq_854",
            "freq_393", "att_393", "freq_397_sigma", "att_397_sigma",

            "do_pi_over_2_pulse", "do_second_readout", "state_prep_w_397",
        })

    # ------------------------------------------------------------------
    # 2. PREPARE (Logic & Parameter Fetching)
    # ------------------------------------------------------------------
    @override
    def exp_prepare(self):
        self.max_loop = int(self.n_blocks * self.n_attempts)

        # Initialize Datasets
        dataset_names = [
            't0_marker', 'ttl_ff', 'PMT_readout', 'PMT_second_readout']  # 'trigger_ts', 'readout_counter'
        for name in dataset_names:
            self.set_dataset(name, np.full(self.max_loop, np.nan), broadcast=False)

        # --- AUTO SAVE PARAMETERS ---
        self.save_parameters_to_hdf5()

    # ------------------------------------------------------------------
    # 3. HELPER KERNELS (Fast toggles)
    # ------------------------------------------------------------------
    @kernel
    def run_doppler_cool(self):
        """
        Doppler Cooling. Assumes 866 is already set to Cooling Freq.
        Only toggles 397.
        """
        delay_mu(1000)
        self.dds_397.set_frequency(self.freq_397_cooling)
        delay_mu(1000)
        self.dds_397.set_att(self.att_397_cooling)

        delay_mu(100)
        self.dds_397.sw.on()
        self.dds_866.sw.on()
        delay(self.doppler_cooling_time)
        self.dds_397.sw.off()
        self.dds_866.sw.off()
        delay_mu(100)

    @kernel
    def run_readout(self) -> TInt32:
        """
        Atomic state readout. Sets 397 to readout resonance, gates PMT.
        Assumes 866 is already set to usual frequency and attenuation.
        """
        delay_mu(1000)
        self.dds_397.set_frequency(self.freq_397_readout)
        delay_mu(1000)
        self.dds_397.set_att(self.att_397_readout)
        delay_mu(100)
        self.dds_866.sw.on()
        self.dds_397.sw.on()
        delay(10*us)
        ttl_pmt_input = self.PMT
        num_pmt_pulses = ttl_pmt_input.count(
            ttl_pmt_input.gate_rising(self.pmt_sample_time))
        delay(30*us)

        self.dds_397.sw.off()
        self.dds_866.sw.off()
        delay_mu(100)

        return num_pmt_pulses

    # ------------------------------------------------------------------
    # 4. MAIN EXPERIMENT
    # ------------------------------------------------------------------
    def run(self):
        self.run_kernel()

    # ------------------------------------------------------------------
    # MAIN KERNEL
    # ------------------------------------------------------------------
    @kernel
    def run_kernel(self):
        self.core.reset()
        print("Initializing devices")

        # self.dm.init_DDS()

        print("Running feedforward")

        # ---  DATASET CACHE ---
        # trigger_ts_events = [0.0] * self.max_loop
        t0_ts_events = [0.0] * self.max_loop
        detect_ts_events = [0.0] * self.max_loop
        # readout_counter_idx = [-1] * self.max_loop
        ion_readout1_events = [-1] * self.max_loop
        ion_readout2_events = [-1] * self.max_loop

        # --- INITIALIZATION ---
        self.core.break_realtime()

        print("866:", self.freq_866, self.att_866)
        self.core.break_realtime()
        print("854:", self.freq_854, self.att_854)
        self.core.break_realtime()
        print("393:", self.freq_393, self.att_393)
        self.core.break_realtime()

        print("397 cooling:", self.freq_397_cooling, self.att_397_cooling)
        self.core.break_realtime()
        print("397 readout:", self.freq_397_readout, self.att_397_readout)
        self.core.break_realtime()

        self.dds_866.set_att(self.att_866)
        self.dds_866.set(self.freq_866)
        self.dds_866.sw.off()

        for _ in range(10):
            self.run_doppler_cool()

        self.core.break_realtime()

        self.dds_854.set_att(self.att_854)
        self.dds_854.set(self.freq_854)
        self.dds_854.sw.off()

        self.dds_393.set_att(self.att_393)
        self.dds_393.set(self.freq_393)
        self.dds_393.sw.off()

        self.dds_397_sigma.set_att(self.att_397_sigma)
        self.dds_397_sigma.set(self.freq_397_sigma)
        self.dds_397_sigma.sw.off()

        print(self.att_393, self.freq_393)

        self.core.break_realtime()

        # Set 729 Attenuation ONCE
        self.dds_729.set_att(self.att_729)
        # Frequency to the Pi Pulse
        self.dds_729.set(self.pi_pulse_freq_729)

        self.dds_729.sw.off()
        # self.core.break_realtime()

        # Remote communication lines (Must match your device_db)
        trig_out = self.feed_forward_trigger  # Sends 8ns pulse to remote lab
        ff_in = self.ttl_spcm2  # Receives TTL signal back from EO converter
        trig_out.off()

        self.core.break_realtime()

        # Setup counters
        readout_counter = 0
        block_i = 0

        n_blocks_int = int(self.n_blocks)
        n_attempts_int = int(self.n_attempts)

        self.core.break_realtime()

        for _ in range(10):
            self.run_doppler_cool()

        print('Exp loop', n_blocks_int, n_attempts_int)
        self.core.break_realtime()

        # --- MAIN EXPERIMENT LOOP ---
        while block_i < n_blocks_int:

            delay_mu(5000)  # 5us
            self.run_doppler_cool()  # 10us
            delay_mu(1000)  # 1us

            # --- SINGLE PHOTON GENERATION AND DETECTION ATTEMPT LOOP ---
            attempt_j = 0
            while attempt_j < n_attempts_int:
                data_idx = block_i * n_attempts_int + attempt_j
                delay_mu(1000)  # 1us

                # Check
                # Clear input FIFO from EO converter noise before we begin
                # while ff_in.timestamp_mu(now_mu()) >= 0:
                #    pass

                # 1. Trigger Remote Lab
                # trigger_ts_events[data_idx] = self.core.mu_to_seconds(now_mu())
                trig_out.pulse(self.remote_trigger_time)  # 8ns
                # trig_out.on()

                # --- State Preparation ---
                with parallel:  # 3us
                    self.dds_866.sw.pulse(self.repumping_duration)
                    self.dds_854.sw.pulse(self.repumping_duration)

                delay_mu(1000)  # 1us

                if self.state_prep_w_397:  # 3us
                    with parallel:
                        self.dds_866.sw.pulse(self.time_397_sigma)
                        self.dds_397_sigma.sw.pulse(self.time_397_sigma)
                    delay_mu(1000)  # 1us

                # --- Excitation and Detection ---
                t0_mu = now_mu()  # Definition of t=0 in a given attempt
                # --- Single photon excitation pulse ---
                # with parallel:
                self.dds_393.sw.pulse(self.drive_duration_393)
                # Can test with TTL15
                # self.feed_forward_simulated.pulse(self.remote_trigger_time)

                # Wait for Fiber Transit / Remote Lab Processing
                delay(self.ff_wait_delay)

                # trig_out.off()

                # Look for the remote Feed-Forward signal
                edge_ff = ff_in.gate_rising(self.detection_window)
                t_edge_ff = ff_in.timestamp_mu(edge_ff)

                delay_mu(4000)  # Check how much delay is really needed
                # --- Check if there was a click ---
                if (t_edge_ff > 0):
                    # --- There was a click, move directly to do 729 operations ---

                    # --- Pi Pulse ---
                    delay_mu(500)
                    self.dds_729.sw.pulse(self.pi_pulse_time_729)

                    # --- Pi/2 Pulse (if enabled) ---
                    if self.do_pi_over_2_pulse:
                        delay_mu(5000)
                        self.dds_729.set(self.pi_over_2_pulse_freq_729)
                        self.dds_729.sw.pulse(self.pi_over_2_pulse_time_729 / 2)

                    # --- Ion State Readout 1 ---
                    readout1_pmt_counts = self.run_readout()
                    # --- Store result in Ion Readout 1 array ---
                    ion_readout1_events[data_idx] = readout1_pmt_counts

                    # --- Ion State Readout 2 (if enabled) and only if Readout 1 was "Dark"---
                    if self.do_second_readout and (readout1_pmt_counts < self.threshold_pmt_count):
                        self.dds_729.set(self.second_readout_pi_pulse_freq_729)
                        delay_mu(100)
                        self.dds_729.sw.pulse(self.second_readout_pi_time_729)

                        readout2_pmt_counts = self.run_readout()
                        # --- Store result in Ion Readout 1 array ---
                        ion_readout2_events[data_idx] = readout2_pmt_counts

                    delay_mu(5000)

                    # Reset any changes in 729 aom frequencies for the next attempt
                    self.dds_729.set(self.pi_pulse_freq_729)

                    # Save timestamps into cache
                    t0_ts_events[data_idx] = self.core.mu_to_seconds(t0_mu)
                    detect_ts_events[data_idx] = self.core.mu_to_seconds(t_edge_ff)
                    # readout_counter_idx[data_idx] = readout_counter
                    readout_counter += 1
                    while ff_in.timestamp_mu(now_mu()) >= 0:
                        delay_mu(10)
                        pass

                    delay_mu(5000)
                    break
                # --- If there was NO feed-forward signal received ---
                else:
                    # while ff_in.timestamp_mu(now_mu()) >= 0:
                    #     pass
                    delay_mu(5000)

                attempt_j += 1

            block_i += 1

        self.core.break_realtime()

        self.run_doppler_cool()
        self.dds_397.sw.on()
        self.dds_866.sw.on()

        self.core.break_realtime()
        print(readout_counter)
        self.core.break_realtime()
        for i in range(self.max_loop):
            # trigger_ts = trigger_ts_events[i]
            t0_ts = t0_ts_events[i]
            detect_ts = detect_ts_events[i]
            # readout_count = readout_counter_idx[i]
            ion_readout1 = ion_readout1_events[i]
            ion_readout2 = ion_readout2_events[i]
            # if trigger_ts != 0.0:
            #    self.mutate_dataset("trigger_ts", i, trigger_ts)
            if t0_ts != 0.0:
                self.mutate_dataset("t0_marker", i, t0_ts)
            if detect_ts != 0.0:
                self.mutate_dataset("ttl_ff", i, detect_ts)
            # if readout_counter > -1:
            #    self.mutate_dataset("readout_counter", i, readout_count)
            if ion_readout1 > -1:
                self.mutate_dataset("PMT_readout", i, ion_readout1)
            if ion_readout2 > -1:
                self.mutate_dataset("PMT_second_readout", i, ion_readout2)

        self.core.break_realtime()

        self.run_doppler_cool()
        self.dds_397.sw.on()
        self.dds_866.sw.on()

        print("Readout events:", readout_counter)

    # ------------------------------------------------------------------
    # ANALYSIS AND SAVING
    # ------------------------------------------------------------------
    def analyze(self):
        rid = self.scheduler.rid if hasattr(self.scheduler, "rid") else 0
        print(f"Program and analysis finished for RID: {rid}")
        print("------------------------------------")

    # ------------------------------------------------------------------
    def save_parameters_to_hdf5(self):
        """
        Saves all kernel invariants + manually specified extras to the HDF5.
        Replicates the logic from feedforwardexp.py.
        """
        print("Saving parameters to HDF5...")
        extra_params = []

        all_param_names = list(self.kernel_invariants) + extra_params

        for key in all_param_names:
            if not hasattr(self, key):
                continue

            value = getattr(self, key)
            dataset_name = f"parameters.exp_args.{key}"

            data_to_save = None

            if value is None:
                continue

            if isinstance(value, (int, float, np.int32, np.int64, np.float64)):
                if np.isnan(value):
                    continue
                data_to_save = [value]
            elif isinstance(value, bool):
                data_to_save = [int(value)]
            elif isinstance(value, str):
                data_to_save = [value]

            if data_to_save is not None:
                # print(key, data_to_save)
                try:
                    self.set_dataset(dataset_name, data_to_save, broadcast=True)
                except Exception as e:
                    print(f"Error saving '{dataset_name}': {e}")

        print("...Parameter saving complete.")
