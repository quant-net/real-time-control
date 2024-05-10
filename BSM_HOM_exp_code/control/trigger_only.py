from artiq.experiment import *
import time


class TriggerOnly(EnvExperiment):

    def build(self):
        self.setattr_device("core")
        self.setattr_device("ttl4") # Black cable
        self.setattr_device("ttl7") # Green cable
        self.setattr_device("ttl9") # Trigger for time tagger
        self.setattr_argument('toggle_no_delay_trigger',
                              BooleanValue(default=False))
        self.setattr_argument('toggle_trigger_with_delay',
                              BooleanValue(default=False))
        self.setattr_argument('toggle_sync_trigger',
                              BooleanValue(default=False))

        self.setattr_argument(
            'pulse_duration', NumberValue(precision=0, default=10,
                                    scale=1, step=0, type='int',
                                    unit=ns))
        self.setattr_argument(
            'delay_duration', NumberValue(precision=0, default=1,
                                    scale=1, step=0, type='int',
                                    unit=us))

        self.setattr_argument(
            'n_runs', NumberValue(precision=0, default=10,
                                  scale=1, step=0, type='int'))
        
    @kernel
    def run(self):
        self.core.reset()
        self.ttl4.off()
        self.ttl7.off()
        self.ttl9.off()
        condition = False
        counter = 0

        if self.n_runs == 0:
            condition = True
        else:
            condition = False
        delay(1*us)
        
        while condition or (counter < self.n_runs):
            
            self.ttl9.pulse(self.pulse_duration * ns)
            delay(10 * ns)

            with parallel:
                with sequential:
                    if self.toggle_no_delay_trigger:
                        self.ttl4.pulse(self.pulse_duration * ns)
                with sequential:
                    if self.toggle_trigger_with_delay:
                        self.ttl7.pulse(self.pulse_duration * ns)
            delay(1*us)
            counter += 1
