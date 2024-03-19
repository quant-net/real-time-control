from control.time_scanning import ExpScaffold 
from artiq.experiment import EnvExperiment, NumberValue, parallel, kernel
from artiq.experiment import *



class RepumpD(ExpScaffold, EnvExperiment):
    def exp_devices(self): 
        self.dc.register_device('dds_854')
        self.dc.register_device('dds_866')

        print(dir(self))
        print(dir(self.dc._sequencer))
        self.a854 = self.dc.get_device_reference(self.dc._device_names['dds_854'])
        self.a866 = self.dc.get_device_reference(self.dc._device_names['dds_866'])

        

    def exp_parameters(self):
        self.pdb.register_param('freq_866',
                              NumberValue(default=80, unit='MHz'))
        self.pdb.register_param('att_866',
                              NumberValue(default=0, unit='dB'))
        self.pdb.register_param('duration_866', 
                              NumberValue(default=0, unit='ms'))
        self.pdb.register_param('freq_854', 
                              NumberValue(default=80, unit='MHz'))
        self.pdb.register_param('att_854', 
                              NumberValue(default=0, unit='dB'))
        self.pdb.register_param('duration_854', 
                              NumberValue(default=0, unit='ms'))
    
    def exp_scan_parameters(self):
        self.pdb.register_scan_param('test', 0, 1, 1)
        self.pdb.select_scan_param('test')

        

    @kernel
    def set_devices_before_scan_value(self, idx_scan_value, scan_value):
        self.core.reset()
        # self.dc.initialize_DDS('dds_866')
        # self.dc.initialize_DDS('dds_854')
        self.urukul0_ch2.init()
        self.urukul0_ch1.init()
        self.urukul0_ch2.set()
        self.urukul0_ch1.set()
        self.urukul0_ch2.set_frequency(self.freq_866) 
        self.urukul0_ch1.set_frequency(self.freq_854) 

    @kernel
    def sequence(self, idx_scan_value, scan_value, idx_shot):
        self.core.reset()
        delay(10*ms)
        
        # self.dc.initialize_DDS('dds_866')
        # self.dc.initialize_DDS('dds_854')
        
        self.urukul0_ch2.init()
        delay(10*ms)
        
        self.urukul0_ch1.init()
        delay(10*ms)


        self.urukul0_ch1.sw.off()
        self.urukul0_ch1.set_att(1.0)
        self.urukul0_ch2.set_att(1.0)
        self.urukul0_ch1.set_frequency(1*MHz) 
        self.urukul0_ch2.set_frequency(self.freq_854) 


        while True:
            with parallel: 
                self.urukul0_ch2.sw.on()
                self.urukul0_ch1.sw.on()