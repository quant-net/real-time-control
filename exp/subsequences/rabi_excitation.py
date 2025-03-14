from core.experiment_interface import ExperimentInterface, reimplement 
from artiq.experiment import EnumerationValue, kernel, delay
from artiq.language.units import * 

from subsequences.trap_frequencies import TrapFrequencies
from experiments.drift_tracker_handler import DriftTrackerHandler


class RabiExcitation(ExperimentInterface): 

    sideband_cache = {'radiofrequency': 'RF_frequency', 
                    'axial': 'axial_frequency', 
                    'radial_1': 'radial_1_frequency', 
                    'radial_2': 'radial_2_frequency'}

    sideband_cache_list = sideband_cache.values()

    @reimplement
    def exp_devices(self): 
        self.dm.register_device('dds_729')

    @reimplement        
    def exp_parameters(self):
        # not on gui
        for n in range(9):
            self.pm.register_parameter(f'carrier_{n}', 0.)
        self.pm.register_parameter('duration', 0.)
        self.pm.register_parameter('carrier', 'S-1/2D-1/2')
        self.pm.register_parameter('sideband', '')
        self.pm.register_parameter('order', 0)
        self.pm.register_dds_defaults('dds_729', on_gui=False)          
    
    @reimplement
    def exp_sequences(self):
        self.register_sequence(TrapFrequencies(self))

    @reimplement 
    def exp_prepare(self):
        self.set_729_freq()
    
    @kernel
    def sequence(self): 
        self.root.dds_729.set(self.freq_729)
        delay(50*ns)
        self.root.dds_729.set_att(self.att_729)
        
        self.root.dds_729.sw.pulse(self.duration)

    def calc_frequency(self):
        '''
        Calculates the frequency of the 729 drive from the carriers and sidebands
        in the parameter vault
        '''                

        # Calculate carrier frequencies
        self.DriftTrackerHandler = DriftTrackerHandler(self)
        carriers = self.DriftTrackerHandler.get_current_carriers()               
        freq = carriers.get(self.carrier, None)
        
        if freq is None:             
            raise Exception('carrier not found')

        if self.order != 0 :
            sideband_freq = getattr(self.TrapFrequencies, self.sideband_cache[self.sideband], None)
            if sideband_freq is None: 
                raise Exception('sideband not found') 

            freq = freq + 1.0*sideband_freq*self.order
        
        return freq
    
    def set_729_freq(self):
        correction_freq_729 =  self.calc_frequency()
        self.freq_729 = 220e6 - (.5 * correction_freq_729)
        return self.freq_729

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
        









    # carrier_cache = {'S+1/2D-3/2':'carrier_0',
    #             'S-1/2D-5/2':'carrier_1',
    #             'S+1/2D-1/2':'carrier_2',
    #             'S-1/2D-3/2':'carrier_3',
    #             'S+1/2D+1/2':'carrier_4',
    #             'S-1/2D-1/2':'carrier_5',
    #             'S+1/2D+3/2':'carrier_6',
    #             'S-1/2D+1/2':'carrier_7',
    #             'S+1/2D+5/2':'carrier_8',
    #             'S-1/2D+3/2':'carrier_9'}

    # @kernel
    # def kernel_calculate_frequency(self):
    #     '''
    #     Calculates the frequency of the 729 drive from the carriers and sidebands
    #     in the parameter vault
        
    #     '''

    #     # self.updateLinesKernelVersion()
    #     freq = -9999
    #     max_carrier_idx = len(Carrier.carrier_cache) - 1
    #     if self.carrier_idx < 0 or self.carrier_idx > max_carrier_idx:
    #         raise Exception ('Carrier not found')
    #     else:
    #         print("Here", self.carrier_idx)
    #         freq = Carrier.carrier_cache[self.carrier_idx]
    #         pass

    #     # if self.order != 0:
    #     #     sideband_freq = -9999
    #     #     max_sideband_cache_idx = len(self.sideband_cache_list) -1
    #     #     # TODO: Check how to get sideband from TrapFrequencies, does not seem to work
    #     #     if (self.TrapFrequencies.sideband <= max_sideband_cache_idx 
    #     #             or self.TrapFrequencies.sideband >= 0):
    #     #         sideband_freq = self.sideband_cache_list[self.TrapFrequencies.sideband]
    #     #     else:
    #     #         raise Exception('Sideband not found')
    #     #     freq = freq + (1.0*sideband_freq*self.order)            
        
    #     # TODO
    #     # TEMPORARY Move somewhere else from here 
    #     # self.updateLines()

        
    #     #freq = getattr(self, self.carrier_cache[self.carrier], None)
    #     # if freq is None: 
    #     #     raise Exception('carrier not found') 

    #     # if self.order != 0 :
    #     #     sideband_freq = getattr(self.TrapFrequencies, self.sideband_cache[self.sideband], None)
    #     #     if sideband_freq is None: 
    #     #         raise Exception('sideband not found') 

    #     #     freq = freq + 1.0*sideband_freq*self.order\
    #     return freq
    
    # @kernel
    # def updateLinesKernelVersion(self):
    #     sdTracker.set_measurements_with_bfield_and_line_center(self.magnetic_field, self.frequency_center)
    #     lines = sdTracker.get_current_lines()
    #     # TODO
    #     # self.logger.info("Lines are : ")
    #     # self.logger.info(lines)

    #     # for line in lines: 
    #     #     t, l = line 
    #     #     setattr(self, self.carrier_cache[t], l) 
        
    #     # for n in range(9):
    #     #     print(getattr(self, f'carrier_{n}', 0))
    


    
    # def updateLines(self):
    #     if self.use_lines: 
    #         sdTracker.set_lines([('S-1/2D-1/2', self.d12), ('S-1/2D-5/2', self.d52)])
    #     else: 
    #         sdTracker.set_measurements_with_bfield_and_line_center(self.magnetic_field, self.frequency_center)

    #     lines = sdTracker.get_current_lines()

    #     self.logger.info("Lines are : ")
    #     self.logger.info(lines)

    #     for line in lines: 
    #         t, l = line 
    #         setattr(self, self.carrier_cache[t], l) 
        
    #     for n in range(9):
    #         self.logger.info(getattr(self, f'carrier_{n}', 0))


