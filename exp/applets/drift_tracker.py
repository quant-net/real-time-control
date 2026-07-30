"""
Qt/matplotlib applet for visualizing drift tracker datasets.

The applet creates the plot window used by the SD drift tracker. It owns the
matplotlib figure, axes, toolbar, and refresh hook used to display line center
and B-field drift data as the backing datasets change.
"""

from PyQt5 import QtGui
from PyQt5.QtWidgets import QMainWindow
from matplotlib.backends.backend_qt5agg import FigureCanvas
from matplotlib.backends.backend_qt5agg import (
    NavigationToolbar2QT as NavigationToolbar)
from matplotlib.figure import Figure
import matplotlib.gridspec as gridspec

__author__ = 'Elia Perego, You-Wei Cheah'


class DriftTracker(QMainWindow):
    """
    Main window for the SD drift tracker plot applet.

    DriftTracker builds the window layout and stores the matplotlib state used
    by the applet runner when drift tracker datasets are updated.
    """

    def __init__(self, args, req):
        """
        Initialize the applet window and request handle.

        Args:
            args: Applet runner arguments. Currently unused.
            req: Request handle supplied by the applet runner.
        """
        super().__init__()
        self.setup()
        self.req = req

    def create_layout(self):
        """
        Create the top-level applet layout.

        The drift plots span the top of the window. Control widgets and the
        spectrum layout are placed below them.
        """
        layout = QtGui.QGridLayout()
        plot_layout = self.create_drift_layout()
        widget_layout = self.create_widget_layout()
        spectrum_layout = self.create_spectrum_layout()
        layout.addLayout(plot_layout, 0, 0, 1, 2)
        layout.addLayout(widget_layout, 1, 0, 1, 1)
        layout.addLayout(spectrum_layout, 1, 1, 1, 1)
        self.setLayout(layout)

    def create_drift_layout(self):
        """
        Create the line center and B-field drift plot area.

        Side effects:
            Creates the matplotlib figure, canvas, axes, toolbar, and line
            containers used by later plot updates.
        """
        layout = QtGui.QVBoxLayout()
        self.fig = Figure()
        # self.fig.patch.set_facecolor("moccasin") EWWW
        # self.fig.patch.set_alpha(0.8)
        self.drift_canvas = FigureCanvas(self.fig)
        self.drift_canvas.setParent(self)
        gs = gridspec.GridSpec(1, 2, wspace=0.15, left=0.07, right=0.93)
        line_drift = self.fig.add_subplot(gs[0, 0])
        line_drift.set_xlabel('Time (min)')
        line_drift.set_ylabel('KHz')
        line_drift.set_title("Line Center Drift")
        self.line_drift = line_drift
        self.line_drift_lines = []
        self.line_drift_fit_line = []
        b_drift = self.fig.add_subplot(gs[0, 1], sharex=line_drift)
        b_drift.set_xlabel('Time (min)')
        b_drift.set_ylabel('mgauss')
        b_drift.set_title("B Field Drift")
        self.b_drift_twin = b_drift.twinx()
        self.b_drift_twin.set_ylabel('Effective Frequency (kHz)')
        self.b_drift_twin_lines = []
        self.b_drift_lines = []
        self.b_drift_fit_line = []
        self.b_drift = b_drift
        self.mpl_toolbar = NavigationToolbar(self.drift_canvas, self)
        layout.addWidget(self.mpl_toolbar)
        layout.addWidget(self.drift_canvas)
        return layout

    def data_changed(self, data, metadata, persist, mod_buffer):
        """
        Refresh the applet after incoming dataset changes.

        Args:
            data: Updated dataset data from the applet runner.
            metadata: Dataset metadata.
            persist: Dataset persistence flag.
            mod_buffer: Dataset modification buffer.
        """
        super().data_changed(data, metadata, persist, mod_buffer)
        self.clean()


def main():
    """Run DriftTracker as the applet entry point."""
    applet = DriftTracker
    applet.run()


if __name__ == "__main__":
    main()
