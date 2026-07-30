from core.experiment_interface import ExperimentInterface, override
from artiq.experiment import Experiment, kernel
from subsequences.ion_storage import IonStorage
from subsequences.turn_off_all import TurnOffAll


# EP NEEDS TO FIND A PURPOSE
class TrapIons(ExperimentInterface, Experiment):
    """Place the system into the ion-storage laser configuration."""

    @override
    def exp_sequences(self):
        """Register ion storage and all-lasers-off subsequences."""
        self.register_sequence(IonStorage(self))
        self.register_sequence(TurnOffAll(self))

    @override
    def exp_parameters(self):
        """Register DDS defaults used by IonStorage."""
        self.pm.register_dds_defaults('dds_397')
        self.pm.register_dds_defaults('dds_866')

    @override
    def exp_prepare(self):
        """Propagate 397/866 nm DDS values into IonStorage."""
        self.IonStorage.freq_397 = self.freq_397
        self.IonStorage.freq_866 = self.freq_866
        self.IonStorage.att_397 = self.att_397
        self.IonStorage.att_866 = self.att_866

    @kernel
    def sequence(self):
        """Turn lasers off, then enable the ion-storage sequence."""
        self.core.break_realtime()
        # self.dm.init_DDS()

        self.TurnOffAll.sequence()
        self.IonStorage.sequence()
