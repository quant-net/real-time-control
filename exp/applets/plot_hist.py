"""
Histogram plot applet for ARTIQ datasets.

The applet draws histogram-style y values against optional bin boundary x
values. It supports dataset-provided plot titles, axis labels, and x-axis
scaling through the ARTIQ TitleApplet wrapper.
"""

import pyqtgraph
from artiq.applets.simple import TitleApplet
import pyqtgraph

__author__ = 'Elia Perego, You-Wei Cheah'


class HistogramPlot(pyqtgraph.PlotWidget):
    """
    Pyqtgraph widget for displaying histogram datasets.

    HistogramPlot reads y values and optional bin boundaries from applet
    datasets, clears the previous display, and draws a filled step plot when
    the x and y dimensions are compatible.
    """

    labelStyle = {
        'font-size': '12pt',
        'font-bolt': 'True'
    }

    def __init__(self, args, req):
        """
        Initialize the histogram plot widget.

        Args:
            args: Applet command line arguments.
            req: Request handle supplied by the applet runner. Currently unused.

        Side effects:
            Applies pyqtgraph global foreground and background colors.
        """
        pyqtgraph.setConfigOption('background', 'w')
        pyqtgraph.setConfigOption('foreground', 'k')
        pyqtgraph.PlotWidget.__init__(self)
        self.args = args

    def data_changed(self, data, mods, title, arg1, arg2):
        """
        Redraw the histogram after dataset updates.

        Args:
            data: Dataset mapping supplied by the applet runner.
            mods: Dataset modification metadata.
            title: Title argument supplied by TitleApplet. Replaced by the
                plot_title dataset when present.
            arg1: Additional applet callback argument.
            arg2: Additional applet callback argument.

        Side effects:
            Clears the plot, draws a step histogram, and updates title and axis
            labels when x and y dimensions match.
        """

        title = ''
        try:
            plot_title = self.args.plot_title
            if plot_title:
                title = data[plot_title]
        except Exception:
            title = ''

        try:
            y = data[self.args.y]

            # fit = data.get(self.args.fit, (False, None))[1]
            # or [1 for _ in range(10)]
            if self.args.x is None:
                x = None
            else:
                x = data[self.args.x]

            # fit = data.get(self.args.fit, (False, None))[1]
            x_units = data.get(self.args.x_units, (False, None))
            x_label = data.get(self.args.x_label, False) or ''
            y_label = data.get(self.args.y_label, False) or ''
        except KeyError:
            return
        if x is None:
            x = list(range(len(y)+1))

        # axis scaling
        if x_units is not None:
            x = x / x_units

        if len(y) and len(x) == len(y) + 1:
            self.clean()
            self.clear()
            self.plot(x, y, stepMode=True, fillLevel=0,
                      brush=(0, 0, 255, 150))
            self.setLabel('bottom', x_label, **self.labelStyle)
            self.setLabel('left', y_label, **self.labelStyle)
            self.setTitle(title)

        else:
            print("Plot Hist: x and y dimensions don't agree")

    def load(self, data):
        """
        Load histogram data.

        Args:
            data: Dataset mapping supplied by the applet runner.
        """
        pass

    def reshape(self):
        """Reshape histogram data into the dimensions expected by draw()."""
        pass

    def clean(self):
        """Clean histogram data before validation and drawing."""
        pass

    def validate(self):
        """
        Validate histogram data.

        Returns:
            bool|None: False to skip drawing, otherwise a truthy value or None.
        """
        pass

    def draw(self):
        """Draw the current histogram data."""
        pass


def main():
    """Run HistogramPlot as the applet entry point."""
    applet = TitleApplet(HistogramPlot)
    applet.add_dataset("y", "Y values")
    applet.add_dataset("x", "Bin boundaries", required=False)
    applet.add_dataset("plot_title", 'Plot title', required=False)
    applet.add_dataset("x_units", 'X-axis units', required=False)
    applet.add_dataset("x_label", 'X-axis label', required=False)
    applet.add_dataset("y_label", 'Y-axis label', required=False)
    applet.add_dataset("fit", '', required=False)
    applet.run()


if __name__ == "__main__":
    main()
