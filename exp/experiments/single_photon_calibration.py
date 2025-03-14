from core.experiment_interface import reimplement
from core.scan import Scan
from artiq.experiment import Experiment, kernel, NumberValue, delay, parallel, sequential
from subsequences.state_preparation import StatePreparation
from artiq.language.units import * 

class SinglePhotonGeneration(Scan, Experiment):

    @reimplement
    def exp_devices(self):
        self.dm.register_device('TDC')

    @reimplement 
    def exp_sequences(self):
        self.register_sequence(StatePreparation(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('dummy_scan_param', 1, '', 1, 1, 1)

        self.pm.register_dds_defaults('dds_866', on_gui=True)
        self.pm.register_dds_defaults('dds_397', on_gui=True)
        
        # This is the number of attemps to generate single photons per block 
        self.pm.register_parameter('n_attempts',
                                   NumberValue(default=1000, type="int",
                                               precision=0, scale=1,
                                               step=1, min=1))
        
        # This is the number of times the entire sequence (from state prep) is run
        self.pm.register_parameter('n_blocks', 
                                   NumberValue(default=100000, type="int",
                                               precision=0, scale=1,
                                               step=1, min=1)) 
        self.pm.register_parameter('pumping_duration', 
                                   NumberValue(default=500e-6, unit='us'))
        self.pm.register_parameter('acquisition_duration', 
                                   NumberValue(default=500e-6, unit='us'))

        # The number of shots must be set here. 
        self.root.n_shots = self.n_blocks

    @reimplement 
    def exp_prepare(self):
        self.StatePreparation.optical_pumping_enabled = False

    @kernel 
    def sequence(self, idx_scan_value, scan_value, idx_shot):        
        self.core.reset()
        self.core.break_realtime()     # EP CHECK THIS

        self.StatePreparation.sequence()

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        delay(50*ns)

        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        delay(50*ns)
        
        for _ in range(self.n_attempts):
            self.root.dds_397.sw.pulse(self.pumping_duration)

            delay(4 * us)
            with parallel: 
                self.root.dds_866.sw.pulse(self.acquisition_duration) 
                self.root.TDC.pulse(self.acquisition_duration)
            delay(4 * us)

        return 0 # No need to update any dataset
    


class SinglePhotonGeneration(Scan, Experiment):
    @reimplement
    def exp_devices(self):
        self.dm.register_device('TDC')

    @reimplement 
    def exp_sequences(self):
        self.register_sequence(StatePreparation(self))

    @reimplement
    def exp_parameters(self):
        self.register_scan_parameter('dummy_scan_param', 1, '', 1, 1, 1)

        self.pm.register_dds_defaults('dds_866', on_gui=True)
        self.pm.register_dds_defaults('dds_397', on_gui=True)
        
        # This is the number of attemps to generate single photons per block 
        self.pm.register_parameter('n_attempts',
                                   NumberValue(default=1000, type="int",
                                               precision=0, scale=1,
                                               step=1, min=1))
        
        # This is the number of times the entire sequence (from state prep) is run
        self.pm.register_parameter('n_blocks', 
                                   NumberValue(default=100000, type="int",
                                               precision=0, scale=1,
                                               step=1, min=1)) 
        self.pm.register_parameter('pumping_duration', 
                                   NumberValue(default=500e-6, unit='us'))
        self.pm.register_parameter('acquisition_duration', 
                                   NumberValue(default=500e-6, unit='us'))
        self.root.n_shots = self.n_blocks

    @kernel 
    def sequence(self):        
        self.StatePreparation.sequence()

        self.root.dds_397.set_att(self.att_397)
        self.root.dds_397.set(self.freq_397)
        delay(50*ns)

        self.root.dds_866.set_att(self.att_866)
        self.root.dds_866.set(self.freq_866)
        delay(50*ns)
        
        for _ in range(self.n_attempts):
            self.root.dds_397.sw.pulse(self.pumping_duration)

            delay(4 * us)
            with parallel: 
                self.root.dds_866.sw.pulse(self.acquisition_duration) 
                self.root.TDC.pulse(self.acquisition_duration)
            delay(4 * us)

        return 0 # No need to update any dataset