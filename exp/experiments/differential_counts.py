from core.experiment_interface import override
from core.scan import Scan
from artiq.experiment import Experiment, NumberValue, parallel, kernel, delay
from artiq.language.units import ns
from subsequences.pmt_counter import PmtCounter
from subsequences.sp_excitation import SPExcitation
from datasets.experiment_model import ExperimentModel

__author__ = 'Elia Perego, You-Wei Cheah'


class DifferentialReadout(Scan, Experiment):
    """Scan that records total, background, and differential PMT counts."""

    @override
    def exp_sequences(self):
        """Register PMT counting and 397/866 nm excitation subsequences."""
        self.register_sequence(PmtCounter(self))
        self.register_sequence(SPExcitation(self))

    @override
    def exp_parameters(self):
        """Register dummy scan, readout timing, DDS defaults, and shot layout."""
        self.register_scan_parameter('points', 0, '', 0, 1, 2000)
        self.pm.register_parameter('readout_duration',
                                   NumberValue(default=100.e-3, unit='ms'))
        self.pm.register_dds_defaults('dds_397')
        self.pm.register_dds_defaults('dds_866')

        self.n_dataseries = 3

        # The number of shots must be set here.
        self.root.n_shots = 2

    # Technically: Do no scan, and just have two points, or hide it
    @override
    def exp_prepare(self):
        """Create the experiment dataset and propagate readout parameters."""
        # Register dataset
        self.root.n_dataseries = self.n_dataseries

        x_label = getattr(self.root, 'x_label', '')
        x_units = getattr(self.root, 'x_units', '')
        x_scale = getattr(self.root, 'x_scale', 1)

        self.exp_model = ExperimentModel(self,
                                         namespace=f'{self.root.name}',
                                         mirror=True,
                                         broadcast=True,
                                         save=True,
                                         persist=True,
                                         enable_histograms=True,
                                         enable_fit=True,
                                         x_label=x_label,
                                         x_units=x_units,
                                         x_scale=x_scale,
                                         y_label='Population',
                                         y_units='',
                                         plot_title=f'{self.root.name}')
        self.register_dataset(self.exp_model)

        # Assign values to not-scannable parameters
        self.SPExcitation.duration = self.readout_duration
        self.SPExcitation.att_866 = self.att_866
        self.SPExcitation.freq_866 = self.freq_866
        self.SPExcitation.att_397 = self.att_397
        self.SPExcitation.freq_397 = self.freq_397
        self.PmtCounter.readout_duration = self.readout_duration

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        """
        Run one background or fluorescence-counting shot.

        Returns:
            int: PMT counts for the selected shot mode.
        """

        self.root.dds_397.set(frequency=self.freq_397)
        delay(500 * ns)
        self.root.dds_397.set_att(self.att_397)

        self.root.dds_866.set(frequency=self.freq_866)
        delay(500 * ns)
        self.root.dds_866.set_att(self.att_866)

        self.root.dds_397.sw.on()

        if idx_shot == 0:
            with parallel:
                self.root.dds_866.sw.off()
                counts = self.PmtCounter.sequence()
            return counts

        with parallel:
            self.root.dds_866.sw.on()
            counts = self.PmtCounter.sequence()
        return counts

    @override
    def exp_datasets(self, idx_scan_value, scan_value, readouts):
        """Store total, background, and differential counts for one scan point."""
        background = readouts[0]
        total = readouts[1]
        diff = total - background

        results = (total, background, diff)
        self.root.dataset.mutate_plot(idx_scan_value, scan_value, results)

        # tell the current_scan applet to redraw itself
        self.root.dataset.set('plots.trigger', 1, which='mirror')
        self.root.dataset.set('plots.trigger', 0, which='mirror')
