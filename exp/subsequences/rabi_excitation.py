from core.experiment_interface import ExperimentInterface, reimplement 
from artiq.experiment import NumberValue, EnumerationValue, kernel
from artiq.language.units import * 


class RabiExcitation(ExperimentInterface):
    @reimplement
    def exp_devices(self): 
        self.dc.register_device('dds_729')

    @reimplement        
    def exp_parameters(self):
        # non on gui
        for n in range(9):
            self.pm.register_parameter(f'carrier_{n}', 0)
        self.pm.register_parameter('carrier', 'S-1/2D-1/2')
        self.pm.register_parameter('sideband', '')
        self.pm.register_parameter('duration', 0)
        self.pm.register_parameter('order', 0)
        self.pm.register_dds_defaults('dds_729', on_gui=False)

    @reimplement
    def exp_sequences(self):
        from subsequences.trap_frequencies import TrapFrequencies
        self.register_sequence(TrapFrequencies(self))

    @reimplement
    def exp_prepare(self):
        try: 
            updated_729_freq = self.calc_frequency(self.carrier, self.sideband, self.order)
        except Exception as e: 
            self.logger.warning('%s', str(e))
            self.root._is_prepared = False
            return
        
        self.freq_729 = updated_729_freq

    def calc_frequency(self, carrier='S-1/2D-1/2', sideband=None, order=0):
        '''calculates the frequency of the 729 drive from the carriers and sidebands
        in the parameter vault
        '''
        carrier_cache = {'S+1/2D-3/2':'carrier0',
                        'S-1/2D-5/2':'carrier1',
                        'S+1/2D-1/2':'carrier2',
                        'S-1/2D-3/2':'carrier3',
                        'S+1/2D+1/2':'carrier4',
                        'S-1/2D-1/2':'carrier5',
                        'S+1/2D+3/2':'carrier6',
                        'S-1/2D+1/2':'carrier7',
                        'S+1/2D+5/2':'carrier8',
                        'S-1/2D+3/2':'carrier9'}
        
        sideband_cache = {'radiofrequency': 'RF_frequency', 
                          'axial': 'axial_frequency', 
                          'radial_1': 'radial_1_frequency', 
                          'radial_2': 'radial_2_frequency'}
        
        freq = getattr(self, carrier_cache[carrier], None)
        if freq is None: 
            raise Exception('carrier not found') 

        if order != 0 :
            sideband_freq = getattr(self.TrapFrequencies, sideband_cache[sideband], None)
            if sideband_freq is None: 
                raise Exception('sideband not found') 

            freq = freq + 1.0*sideband_freq*order
        return freq

    @kernel
    def sequence(self):  
        self.root.dds_729.set_att(self.att_729)
        self.root.dds_729.set(self.freq_729)
        # delay(10 * ms)

        self.root.dds_729.sw.pulse(self.duration)

    @staticmethod
    def register_729_carrier(pm): 
        pm.register_parameter('carrier', 
                                   EnumerationValue([
                                        'S+1/2D-3/2',
                                        'S-1/2D-5/2',
                                        'S+1/2D-1/2',
                                        'S-1/2D-3/2',
                                        'S+1/2D+1/2',
                                        'S-1/2D-1/2',
                                        'S+1/2D+3/2',
                                        'S-1/2D+1/2',
                                        'S+1/2D+5/2',
                                        'S-1/2D+3/2'], 
                                        default='S-1/2D-1/2'))