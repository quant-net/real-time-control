from artiq.experiment import *
from datetime import datetime as dt
from sequences.utils import create_parent_path, save_dataset
import numpy as np
import time


class Pulse(EnvExperiment):

    def build(self):
        self.g_start_time = dt.now()
        self.setattr_device("core")
        self.setattr_device("ttl0") # Loop back from TTL8
        self.setattr_device("ttl1") # Function Generator
        self.setattr_device("ttl3") # SNSPD input

        self.setattr_device("ttl4") # Black cable
        self.setattr_device("ttl7") # Green cable
        self.setattr_device("ttl12") # Switch
        self.setattr_device("ttl14") # Flip mirror
        self.setattr_device("ttl8") # Loop back to TTL0


        # CLI inputs
        self.setattr_argument('toggle_switch',
                              BooleanValue(default=False))
        self.setattr_argument('toggle_mirror',
                              BooleanValue(default=False))
        self.setattr_argument('help',
                              BooleanValue(default=False))


    def prepare(self):
        self.switch = self.ttl12
        self.mirror = self.ttl14                
        print(f'Flip switch: {self.toggle_switch}')
        print(f'Flip mirror: {self.toggle_mirror}')

    @kernel
    def run(self):
        self.core.reset()
        self.switch.off()
        self.mirror.off()
        delay(1*us)
        pulse_duration = 2 * s
        delay_duration = 5 * s

        self.core.break_realtime()
        #with parallel:
        if self.toggle_switch:
            self.ttl12.pulse(pulse_duration)

        if self.toggle_mirror:
            delay(0.5*us)
            self.ttl14.pulse(pulse_duration)
        delay(delay_duration)
