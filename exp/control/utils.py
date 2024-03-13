import re
# from artiq.experiment import *

def camel_to_snake(text):
    pattern = re.compile(r'(?<!^)(?=[A-Z])')
    return pattern.sub('_', text).lower()


def calc_freq(carrier='S-1/2D-1/2', sideband=None,order=0):
    '''
    calculates the frequency of the 729 DP drive from the carriers
    and sidebands in the parameter vault
    '''

    carrier_translation = {'S+1/2D-3/2':'c0',
                           'S-1/2D-5/2':'c1',
                           'S+1/2D-1/2':'c2',
                           'S-1/2D-3/2':'c3',
                           'S+1/2D+1/2':'c4',
                           'S-1/2D-1/2':'c5',
                           'S+1/2D+3/2':'c6',
                           'S-1/2D+1/2':'c7',
                           'S+1/2D+5/2':'c8',
                           'S-1/2D+3/2':'c9',
                           }
    #print "230984", self.parameters.Carriers[carrier_translation[carrier]]
    #print carrier_translation[carrier]
    #freq=self.parameters.Carriers[carrier_translation[carrier]]

    try:
        freq = self.parameters.Carriers[carrier_translation[carrier]]
    except:
        raise Exception('carrier not found')

    if order != 0 :
        try:
            freq = freq+ 1.0*self.parameters.TrapFrequencies[sideband]*order
        except:
            raise Exception('sideband not found')
    return freq
