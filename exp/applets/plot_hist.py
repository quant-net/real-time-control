import PyQt5  # make sure pyqtgraph imports Qt5
import pyqtgraph
import numpy as np
from artiq.applets.simple import TitleApplet


class HistogramPlot(pyqtgraph.PlotWidget):
    labelStyle = {'font-size': '12pt', "font-bolt": "True"}

    def __init__(self, args, req):
        # EP Ho aggiunto req per farlo andare 
        print(req)
        pyqtgraph.setConfigOption('background', 'w')
        pyqtgraph.setConfigOption('foreground', 'k')
        pyqtgraph.PlotWidget.__init__(self)
        self.args = args


    def data_changed(self, data, mods, title, arg1, arg2):
        
        title = ''
        try:
            plot_title = self.args.plot_title
            #print(plot_title, data[plot_title], data)
            if plot_title:
                title = data[plot_title]                
        except:            
            title = ''
        # print(data)
        try:
            y = data[self.args.y]
            
            # fit = data.get(self.args.fit, (False, None))[1] or [1 for _ in range(10)]
            if self.args.x is None:
                x = None
            else:
                x = data[self.args.x]
            #print('hist_data', data, self.args)
            fit = data.get(self.args.fit, (False, None))[1]
            x_units = data.get(self.args.x_units, (False, None))
            x_label = data.get(self.args.x_label, False) or ""
            y_label = data.get(self.args.y_label, False) or ""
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

            # # draw fit
            # if fit is not None:
            #     # style
            #     pen = pyqtgraph.mkPen(color='r', width=4)                
            #     self.plot(np.linspace((x[1] + x[0]) / 2, (x[-1] + x[-2]) / 2, len(y)), fit, pen=pen)
        else:
            print("Plot Hist: x and y dimensions don't agree")


    def load(self, data):
        """Load the data from datasets"""
        pass

    def reshape(self):
        """Reshape data into the correct dimension"""
        pass

    def clean(self):
        """Clean the data so it can be plotted"""
        pass

    def validate(self):
        """Validate the data can be plotted"""
        pass

    def draw(self):
        """Plot the data"""
        pass


def main():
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