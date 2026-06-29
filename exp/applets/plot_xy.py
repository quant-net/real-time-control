"""
XY plot applet for ARTIQ datasets.

The applet plots one or more Y data series against X values. It supports
dataset-provided labels, units, scaling factors, plot titles, and experiment
RIDs, and it updates only after the optional trigger dataset allows a redraw.
"""

import applets.plot as parent
import pyqtgraph
import PyQt5
import numpy as np

__author__ = 'Elia Perego, You-Wei Cheah'w


class SimpleApplet(parent.SimpleApplet):
    """
    Dataset registration wrapper for XYPlot.

    Registers the plot title, RID, X/Y data, trigger, selected plot index, axis
    labels, units, and scale factors consumed by XYPlot.
    """

    def add_datasets(self):
        """Register datasets accepted by the XY plot applet."""
        # plot title
        self.add_dataset("title", 'plot title', required=False)
        self.add_dataset("rid", "RID for experiment", required=False)

        # x/y data
        self.add_dataset("y", "Y values")
        self.add_dataset("trigger", "", required=False)
        self.add_dataset('i_plot', "", required=False)
        self.add_dataset("x", "X values", required=False)

        # axes
        self.add_dataset("x_label", 'x-axis label', required=False)
        self.add_dataset("x_units", 'x-axis units', required=False)
        self.add_dataset("x_scale", 'x-axis scale', required=False)
        self.add_dataset("y_scale", 'y-axis scale', required=False)
        self.add_dataset("y_label", 'y-axis label', required=False)
        self.add_dataset("y_units", 'y-axis label', required=False)


class XYPlot(parent.Plot):
    """
    Applet widget for plotting X-Y datasets.

    A single trace is plotted by providing one-dimensional x and y arrays.
    Multiple traces can be plotted by providing a two-dimensional y array, where
    each column is drawn as a separate series against the shared x values.

    Style configuration:
        background.color: white by default.
        foreground.color: black by default.
        fit.pen: fitline pen, blue with width 4 by default.
        plot.symbol: point symbols reused across data series.
        plot.size: point symbol sizes reused across data series.
        plot.color: point colors reused across data series.
        axes.size: axis tick font size.
        axes.tick_offset: axis tick text offset.
        axes.label: axis label font options.
        title.size: plot title size.
    """
    style = {
        'background': {'color': 'w'},
        'foreground': {'color': 'k'},
        'fit': {'pen': pyqtgraph.mkPen(color='b', width=4)},
        'plot': {
            'symbol': ['o',  't', 'd', 's', 'd'],
            'size': [10, 12, 15, 10, 10],
            'color': ['r', 'b', 'g', 'm', 'c', 'y'],
            'pen_color': ['r', 'b', 'g', 'm', 'c', 'y'],
            'pen_width': 3,
            'symbol2': ['t', 'd', 's', 'd', 'o'],
            'size2': [12, 15, 10, 10, 10],
            'color2': ['b', 'g', 'm', 'c', 'y', 'r'],
            'pen2_color': ['r', 'b', 'g', 'm', 'c', 'y'],
            'pen2_width': 3,
        },
        'axes': {
            'size': 15,
            'tick_offset': 30,
            'label': {
                'font-size': '15pt',
                "font-bold": "True"
            }
        },
        'title': {'size': '20px'}
    }  # Specifies the style of the plot.

    axis_font = PyQt5.QtGui.QFont()
    started = False

    def data_changed(self, data, metadata, persist, mod_buffer):
        """
        Handle dataset updates and refresh the plot.

        Args:
            data: Updated dataset data.
            metadata: Dataset metadata.
            persist: Dataset persistence flag.
            mod_buffer: Dataset modification buffer.

        Side effects:
            Delegates to the parent plotting pipeline, then runs clean() again
            to preserve the existing applet behavior.
        """
        super().data_changed(data, metadata, persist, mod_buffer)
        self.clean()

    def load(self, data):
        """
        Load XY plot datasets and metadata.

        Args:
            data: Dataset mapping supplied by the applet runner.

        Returns:
            bool|None: False when an existing plot should not redraw because
            the trigger dataset is not set.

        Side effects:
            Sets x, y, title, RID, labels, units, scale factors, and trigger
            state on the widget.
        """
        # Do not plot if not triggered
        self._load(data, 'trigger', default=1, ds_only=False)

        if self.started and not self.trigger:
            return False

        # defaults
        self.x_scale = 1
        self.y_scale = 1
        self.x_label = None
        self.y_label = None
        self.i_plot = None

        """Load the data from datasets"""
        # load dataset values
        self._load(data, ['title', 'x_label', 'y_label', 'x_units', 'y_units'])
        self._load(data, 'x_scale', default=1)
        self._load(data, 'y_scale', default=1)
        self._load(data, ['x', 'y'], default=None)
        self._load(data, 'rid', default=None)

        # don't plot if not triggered
        if self.started and not self.trigger:
            return False
        self.started = True

    def clean(self):
        """
        Clean and scale loaded XY data.

        Converts one-dimensional x and y arrays into two-dimensional arrays so
        the drawing code can handle single and multiple traces uniformly.

        Side effects:
            Updates self.x and self.y in place after applying x_scale and
            y_scale when they are present.
        """
        super().clean()
        # format data so plots also work with 1D arrays
        if len(self.y.shape) == 1:
            self.y = np.array([self.y])
            self.x = np.array([self.x])

        if self.x_scale is not None:
            self.x = self.x / self.x_scale
        if self.y_scale is not None:
            self.y = self.y / self.y_scale

    def validate(self):
        """
        Validate that loaded x and y arrays can be plotted.

        Returns:
            bool: True when x and y dimensions agree, otherwise False.
        """
        try:
            shape = self.y.shape
            if ((shape[0] != self.x.shape[0]) or
                    (shape[1] != self.y.shape[1])):
                return False
            else:
                return True
        except Exception:
            return False

    def draw(self):
        """
        Draw the current XY data and axis labels.

        Side effects:
            Sets the plot title, draws each non-empty data series, and updates
            axis fonts, labels, and units.
        """
        # dimensions of the data
        shape = self.y.shape
        if self.validate() is False:
            self.clean()

        # draw title
        style = self.style['title']
        if self.rid is None:
            title = self.title
        else:
            title = "RID {}: {}".format(self.rid, self.title)
        self.setTitle(title, size=style['size'])

        try:
            for i in range(shape[1]):
                self.draw_series(i)
        except Exception:
            return

        # draw axes
        axis_font = self.axis_font
        axis_font.setPixelSize(self.get_style('axes.size'))

        # draw x axis
        x_axis = self.getAxis('bottom')
        x_axis.tickFont = axis_font

        # somehow tickTextOffset necessary to change tick font
        x_axis.setStyle(tickTextOffset=self.get_style('axes.tick_offset'))
        x_axis.enableAutoSIPrefix(False)
        if self.x_label is not None:
            self.setLabel('bottom', self.x_label, units=self.x_units, **self.get_style("axes.label"))

        # draw y axis
        y_axis = self.getAxis('left')
        y_axis.tickFont = axis_font
        y_axis.setStyle(tickTextOffset=self.get_style('axes.tick_offset'))
        if self.y_label is not None:
            self.setLabel('left', self.y_label, units=self.y_units, **self.get_style("axes.label"))

    def draw_series(self, i):
        """
        Draw a single Y data series.

        Args:
            i (int): Series index to draw from the transposed y data.

        Side effects:
            Adds a pyqtgraph plot item for the selected data series when it is
            not entirely NaN.
        """
        x = self.x
        yy = np.transpose(self.y)
        y = yy[i]

        # don't draw if all values are nan
        if not np.isnan(y).all():
            # style
            brush = pyqtgraph.mkBrush(color=self.get_style('plot.color', i))
            symbol = self.get_style('plot.symbol', i)
            size = self.get_style('plot.size', i)
            pen = pyqtgraph.mkPen(color=self.get_style('plot.pen_color', i), width=self.get_style('plot.pen_width'))

            # plot
            self.plot(x, y, pen=pen, symbol=symbol, size=size, symbolBrush=brush)


def main():
    """Run XYPlot as the applet entry point."""
    applet = SimpleApplet(XYPlot)
    applet.run()


if __name__ == "__main__":
    main()
