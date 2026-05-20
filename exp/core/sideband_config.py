__author__ = 'Elia Perego, You-Wei Cheah'


class Sideband:

    """
    Defines the available motional sideband modes for a trapped calcium-ion
    (Ca+) qubit system.
    """

    default_type = 'axial'

    fullname_map = {
        'radiofrequency': 'RF_frequency',       # RF micromotion frequency
        'axial': 'axial_frequency',             # Axial COM mode (default)
        'radial_1': 'radial_1_frequency',       # First transverse radial mode
        'radial_2': 'radial_2_frequency',       # Second transverse radial mode
    }
