from core.analysis.SD_transitions import sdTransitions, fitter
import numpy
import time 


class sdTracker: 
    def __init__(self): 
        self.start_time = time.time()
        self.sd_transitions = sdTransitions()
        self.fitter = fitter()
        self.t_measure_line_center = numpy.array([])
        self.line_center = numpy.array([])
        self.t_measure_B = numpy.array([])
        self.B_field = numpy.array([])

    def set_lines(self, lines):
        '''takes the names and frequencies of two lines and performs tracking'''
        if not len(lines) == 2: 
            raise Exception("Please provide measurement for two lines")
        
        name1, f1 = lines[0]
        name2, f2 = lines[1]
        if name1 not in self.sd_transitions.transitions() or name2 not in self.sd_transitions.transitions():
            raise Exception("Lines do not match known transitions")
        if name1 == name2: raise Exception("Provided measurements must be of different lines")
        
        B, freq = self.sd_transitions.energies_to_magnetic_field( ( (name1,f1),(name2,f2) ))
        self.set_measurements_with_bfield_and_line_center(B, freq)

    def set_measurements_with_bfield_and_line_center(self, B, freq):
        '''takes the Bfield and the line center and sets up tracking'''
        t_measure = time.time() - self.start_time

        # arrays which contain the time when the measurement was taken
        self.t_measure_B = numpy.append(self.t_measure_B , t_measure)
        self.t_measure_line_center= numpy.append(self.t_measure_line_center, t_measure)

        # arrays of B_field and line center
        self.B_field = numpy.append(self.B_field , B)
        self.line_center = numpy.append(self.line_center , freq)

    def get_current_lines(self):
        lines = []
        B = self.B_field[-1]
        center = self.line_center[-1]
        result = self.sd_transitions.get_transition_energies(B, center)

        for name,freq in result:
            lines.append((name, freq))
        return lines