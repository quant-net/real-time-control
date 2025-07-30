from PyQt5 import QtGui
from PyQt5.QtWidgets import QMainWindow
import matplotlib.gridspec as gridspec
from matplotlib.backends.backend_qt5agg import FigureCanvas
from matplotlib.backends.backend_qt5agg import (
    NavigationToolbar2QT as NavigationToolbar)
from matplotlib.figure import Figure


class DriftTracker(QMainWindow):
    def __init__(self, args, req):
        super().__init__()
        self.setup()
        self.req = req

    def create_layout(self):
        layout = QtGui.QGridLayout()
        plot_layout = self.create_drift_layout()
        widget_layout = self.create_widget_layout()
        spectrum_layout = self.create_spectrum_layout()
        layout.addLayout(plot_layout, 0, 0, 1, 2)
        layout.addLayout(widget_layout, 1, 0, 1, 1)
        layout.addLayout(spectrum_layout, 1, 1, 1, 1)
        self.setLayout(layout)

    def create_drift_layout(self):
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
        super().data_changed(data, metadata, persist, mod_buffer)
        self.clean()


def main():
    applet = DriftTracker
    applet.run()


if __name__ == "__main__":
    main()
