from core.experiment_interface import ExperimentInterface, reimplement 
from artiq.experiment import NumberValue, EnumerationValue
from artiq.language.units import * 


class TrapFrequencies(ExperimentInterface): 
    @reimplement 
    def exp_parameters(self): 
        self.pm.register_parameter('RF_frequency', 
                              NumberValue(43e6, 'MHz'))
        self.pm.register_parameter('axial_frequency', 
                                NumberValue(1e6, 'MHz'))
        self.pm.register_parameter('radial_1_frequency', 
                              NumberValue(1e6, 'MHz'))
        self.pm.register_parameter('radial_2_frequency', 
                              NumberValue(1e6, 'MHz'))
        
    @staticmethod
    def register_trap_sideband(pm): 
        pm.register_parameter('sideband', 
                              EnumerationValue([
                                  'radiofrequency', 
                                  'axial',
                                  'radial_1',
                                  'radial_2'
                              ], 
                              default='axial'))