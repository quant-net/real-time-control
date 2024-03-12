from artiq.experiment import ScanObject
from random import Random


class StepScan(ScanObject): 
    def __init__(self, start, stop, step, randomize=False, seed=None):
        super.__init__()
        self.start = start
        self.stop = stop
        self.step = step
        self.randomize = randomize
        self.seed = seed

        self.sequence = [] if step ==0 else list(range(start, stop, step))

        if randomize: 
            Random(seed).shuffle(self.sequence)

        print(self.sequence)

    def __iter__(self):
        return iter(self.sequence)
    
    def __len__(self):
        return len(self.sequence)

    def describe(self):
        return {'ty': 'StepScan',
                'start': self.start, 
                'stop': self.stop, 
                'step': self.step, 
                'randomize': self.randomize, 
                'seed': self.seed}