from artiq.experiment import * 
from control.step_range import StepScan

class TimeScanning(EnvExperiment): 
    def build(self): 
        

        self.setatt_argument(
            'scan_duration', 
            Scannable(default=StepScan(0, 100000, 100))
        )

    def prepare(self):
        print(list(self.scan_duration))
        self.scan_duration = [int(n) for n in self.scan_duration]
        self.scan_duration.sort()
        print(self.scan_duration)

    def build(self): 
        self.core.break_time()
        d_duration = 0
        idx = 0
        with parallel: 
            with sequential: 
                self.ttl.on()
                self.ttl.pulse(duration * us)
            with sequential: 
                delay(d_duration * us)
                d_duration = self.scan_duration[idx]




class Paused(Exception): 
    pass 


class asd(HasEnvironment): 
    def __init__(self, managers_or_parent, *args, **kwargs): 
        if self._name is None: 
            self._name = self.__class__.__name__
        if self._logger_name is None: 
            self._logger_name = f'{self._name}_logger'
            self.create_logger() 

        self.data_collected = []

        super().__init__(managers_or_parent, *args, **kwargs)

    def _initialize_scan(self, resume):
        self._logger().debug('_inizialize_scan()')

        # if not resume: 
        #     # TODO
        #     pass 
        # else: 
        #     self.prepare_scan()

        # self.report()   

        self._logger.debug("call run_before_scan")
        self.run_before_scan()

    @portable
    def _run_scan(self, resume=False):
        self._logger.debug('_run_scan()')

        n_points = self.n_points 
        n_warmup_points = self.n_warmup_points
        n_measurement = self.n_measurement
        n_repeatitions = self.n_repeatitions 
        warmup_points = self.warmup_points
        idx_points = self._idx_points 
        points = self.points

        try:    
            # warm up 
            self.warmup = True 
            self.warmup = False 

            while idx_points < n_points: 
                current_point = points[idx_points]

        except Paused: 
            self._paused = True
        
        finally: 
            self.cleanup()



        n_points = self.n_points 
        n_warmup_points = self.n_warmup_points
        n_measurement = self.n_measurement
        n_repeatitions = self.n_repeatitions 
        points = self._points_flatten 
        warmup_points = self.warmup_points
        idx_points = self._idx_points 
        n_passes = self.n_passes

        try: 
            while self._idx_pass < n_passes:
                last_pass = self._idx_pass == (n_passes - 1)
                offset = self._idx_passes * n_repeatitions




                self._idx = 0 
                self._idx_passes += 1
            
            self._idx_passes = 0

        except Paused: 
            self._paused = True
        
        finally: 
            self.cleanup()

    @portable
    def _run_single_point(self, ): 
        # warm up 
        self.warmup = True 
        self.warmup = False 

        while self._idx < npoints - 1: 
            current_point = points[self._idx]




    def _loop(self, idx_point, point, nshots): 
        if self.scheduler.check_pause(): 
            raise Paused
        
        self.set_scan_point(idx_point, point) 

        for i_shot in range(nshots): 
            counts = self.sequence(point)

# ****************************************************

    def build(self, **kwargs):
        self.__dict__update(kwargs)
        self.setattr_device('scheduler')
        self.setattr_device('core')

    def create_logger(self): 
        import logging
        self._logger = logging.getLogger(self._logger_name)

    def run(self, resume=False): 
        self._initialize_scan(resume)

        if resume: 
            #TODO 
            pass
        else: 
            self._logger.debug("compiling core scan")
            self._run_scan(resume)   

        self._logger.debug('scan completed')
        self._logger.debug("call run_after_scan")
        self.run_after_scan()
         
    def sequence(self, point): 
        raise NotImplementedError('Sequence() method must be implemented')
    
    def run_before_scan(self): 
        pass

    def run_after_scan(self):
        pass

    @portable
    def set_scan_point(self, idx_point, point): 
        pass

    def scan_arguments(self, npasses={}, nrepeats={}, nbins={}): 
        