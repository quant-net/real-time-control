"""
Shared plotting helpers for ARTIQ applets.

This module defines the SimpleApplet wrapper used by plot applets and the
Plot base widget. Plot provides the common dataset update flow: load incoming
dataset values, reshape and clean them, validate the result, then redraw the
plot widget.
"""

import artiq.applets.simple as plot_xy_parent
import pyqtgraph

__author__ = 'Elia Perego, You-Wei Cheah'


class SimpleApplet(plot_xy_parent.SimpleApplet):
    """
    Base ARTIQ SimpleApplet wrapper for plot widgets.

    Subclasses override add_datasets() to register the dataset names expected
    by their widget before the applet runner starts.
    """

    def __init__(self, main_widget_class, cmd_description=None,
                 default_update_delay=0.0):
        """
        Initialize the applet and register its datasets.

        Args:
            main_widget_class: Qt widget class used as the applet body.
            cmd_description: Optional command line description.
            default_update_delay (float): Default update delay passed to the
                ARTIQ SimpleApplet parent.

        Side effects:
            Calls add_datasets() so subclasses can declare required datasets.
        """

        super().__init__(main_widget_class,
                         cmd_description,
                         default_update_delay)
        self.add_datasets()

    def add_datasets(self):
        """
        Register datasets required by the applet.

        Subclasses should override this method and call add_dataset() for each
        dataset argument they expose on the command line.
        """
        pass


class Plot(pyqtgraph.PlotWidget):
    """
    Base widget for dataset-backed plot applets.

    Plot implements the common data_changed() pipeline used by the applets:
    load dataset values, reshape them if needed, validate the data, clear the
    widget, and draw the updated plot. Subclasses provide the data-specific
    implementation of the load, reshape, clean, validate, and draw hooks.
    """
    style = {
        'background': {
            'color': 'w'
        },

        'foreground': {
            'color': 'k'
        }
    }  #: default colors are white background with black foreground

    def get_style(self, key, i=0):
        """
        Return a style value using a dotted key.

        Args:
            key (str): Dotted style key such as ``'background.color'``.
            i (int): Series index used when the selected style entry is a list.

        Returns:
            Any: Style value resolved from self.style.
        """

        entry = self.style
        for k in key.split('.'):
            entry = entry[k]
        try:
            if not isinstance(entry, dict):
                entry = entry[i % len(entry)]
        except TypeError:
            pass
        return entry

    def __init__(self, args, req):
        """
        Initialize the plot widget.

        Args:
            args: Applet command line arguments.
            req: Request handle supplied by the applet runner. Currently unused.

        Side effects:
            Applies pyqtgraph global color configuration from self.style.
        """
        # EP Ho aggiunto req per farlo andare
        self.args = args
        self.set_config(pyqtgraph)
        pyqtgraph.PlotWidget.__init__(self)

    def set_config(self, pyqtgraph):
        """
        Apply global pyqtgraph foreground and background colors.

        Args:
            pyqtgraph: Imported pyqtgraph module to configure.
        """
        for element in ('background', 'foreground'):
            pyqtgraph.setConfigOption(element, self.style[element]['color'])

    def data_changed(self, data, metadata, persist, mod_buffer):
        """
        Handle dataset updates from the applet runner.

        Args:
            data: Updated dataset data.
            metadata: Dataset metadata.
            persist: Dataset persistence flag.
            mod_buffer: Dataset modification buffer.

        Side effects:
            Runs the load, reshape, validate, clean, clear, and draw pipeline
            when load() does not return False.
        """
        if self.load(data) is not False:
            self.reshape()
            try:
                pass
            except ValueError:
                print("Error reshaping")
                pass
            else:
                if self.validate() is not False:
                    self.clean()
                    self.clear()
                    self.draw()

    def load(self, data):
        """
        Load dataset values onto the widget.

        Args:
            data: Dataset mapping supplied by the applet runner.
        """
        pass

    def reshape(self):
        """Reshape loaded data into the dimensions expected by draw()."""
        pass

    def clean(self):
        """Clean loaded data before validation and drawing."""
        pass

    def validate(self):
        """
        Validate the loaded data.

        Returns:
            bool|None: False to skip drawing, otherwise a truthy value or None.
        """
        pass

    def draw(self):
        """Draw the current loaded data."""
        pass

    def _load(self, data, key, ds_only=True, default=None):
        """
        Load one or more dataset-backed argument values.

        Args:
            data: Dataset mapping supplied by the applet runner.
            key (str|list[str]): Attribute name or list of names to load.
            ds_only (bool): If False, use the argument value directly when no
                dataset exists for it.
            default: Value assigned when neither the dataset nor argument value
                should be used.

        Side effects:
            Sets attributes on self matching each requested key.
        """
        if isinstance(key, list):
            for k in key:
                self._load(data, k, default)
            return

        argval = getattr(self.args, key)
        val = data.get(argval, (False, default))

        if argval in data.keys():
            val = data[argval]
        else:
            if argval is not None and not ds_only:
                val = argval
            else:
                val = default

        setattr(self, key, val)
