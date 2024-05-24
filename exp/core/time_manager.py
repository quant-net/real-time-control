class Event: 
    def __init__(self, timestamp, description):
        self.timestamp = timestamp 
        self.description = description

class TimeManager(): 
    deviceTimeLines = {}

    def __init__(self, sequencer): 
        self._sequencer = sequencer 
        
    def event(self, timestamp, name, method, arg):
        event = Event(timestamp, str(f'{method} : {arg}'))
        self.deviceTimeLines.setdefault(name, []).append(event)

        print(event.description)

