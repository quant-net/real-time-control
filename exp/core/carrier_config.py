__author__ = 'Elia Perego, You-Wei Cheah'


class Carrier:

    """
    Defines the available carrier transitions for a trapped calcium-ion (Ca+)
    qubit system.
    """

    default_type = 'S-1/2D-1/2'

    carrier_types = [
        'S+1/2D-3/2',
        'S-1/2D-5/2',
        'S+1/2D-1/2',
        'S-1/2D-3/2',
        'S+1/2D+1/2',
        'S-1/2D-1/2',
        'S+1/2D+3/2',
        'S-1/2D+1/2',
        'S+1/2D+5/2',
        'S-1/2D+3/2'
    ]
