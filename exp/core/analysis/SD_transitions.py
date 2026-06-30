from fractions import Fraction
import scipy.constants as const

__author__ = 'Elia Perego, You-Wei Cheah'


class EnergyLevel(object):
    """
    Represents an atomic energy level and its Zeeman sublevels in an external
    magnetic field.

    This class computes the Lande g-factor for a given electronic configuration
    and uses it to determine the energy splitting of magnetic sublevels under
    the influence of a magnetic field (Zeeman effect). Energies are expressed
    in frequency units (Hz) via division by Planck's constant.

    Attributes:
        spectroscopic_notation (dict[str, int]):
            Maps spectroscopic letter labels to their corresponding orbital
            angular momentum quantum numbers:
                'S' -> 0, 'P' -> 1, 'D' -> 2.

        spectroscopic_notation_rev (dict[int, str]):
            Reverse mapping from orbital angular momentum quantum numbers to
            spectroscopic letter labels:
                0 -> 'S', 1 -> 'P', 2 -> 'D'.

        L (int):
            Orbital angular momentum quantum number of the energy level.

        sublevels_m (list[Fraction]):
            List of all magnetic quantum numbers m_j for this level, ranging
            from -J to +J in integer steps.

        energy_scale (float):
            The energy scaling factor per unit magnetic field per m_j sublevel,
            computed as (g * mu_B / h). Expressed in Hz/T. For reference, this
            is approximately 1.4 MHz/Gauss for the S_1/2 state of Ca+.
    """

    spectoscopic_notation = {
        'S': 0,
        'P': 1,
        'D': 2,
    }

    spectoscopic_notation_rev = {
        0: 'S',
        1: 'P',
        2: 'D',
    }

    def __init__(self, angular_momentum_l, total_angular_momentum_j,
                 spin_s='1/2'):
        """
        Initialise an EnergyLevel instance.

        Computes the Lande g-factor and enumerates all magnetic sublevels
        m_j for the specified electronic configuration.

        Args:
            angular_momentum_l (int or str):
                Orbital angular momentum quantum number L. Can be provided as
                an integer (e.g. 0, 1, 2) or as a spectroscopic letter label
                (e.g. 'S', 'P', 'D').
            total_angular_momentum_j (str or Fraction):
                Total angular momentum quantum number J, provided as a string
                fraction (e.g. '1/2', '5/2').
            spin_s (str or Fraction, optional):
                Electron spin quantum number S. Defaults to '1/2', appropriate
                for a single valence electron system such as Ca+.
        """
        # Convert spectroscopic notation string to integer if necessary
        if isinstance(angular_momentum_l, str):
            angular_momentum_l = self.spectoscopic_notation[angular_momentum_l]

        total_angular_momentum_j = Fraction(total_angular_momentum_j)
        spin_s = Fraction(spin_s)

        S = spin_s
        self.L = L = angular_momentum_l
        J = total_angular_momentum_j

        lande_factor = self.lande_factor(S, L, J)

        # Enumerate all magnetic sublevels from -J to +J.
        # 2*J is always an integer, so .numerator gives the correct step count.
        self.sublevels_m = [-J + i for i in range(1 + (2 * J).numerator)]

        # Energy scale in Hz per Tesla per unit m_j: g * mu_B / h
        # (~1.4 MHz/Gauss for the S_1/2 state of Ca+)
        self.energy_scale = (lande_factor * const.value('Bohr magneton')
                             / const.h)

    def lande_factor(self, S, L, J):
        '''computes the lande g factor'''
        g = Fraction(3, 2) + Fraction(S * (S + 1) - L * (L + 1),  2 * J * (J + 1))
        return g

    def magnetic_to_energy(self, B):
        '''given the magnitude of the magnetic field, returns all energies of all zeeman sublevels'''
        energies = [(self.energy_scale * m * B) for m in self.sublevels_m]
        representations = [self.frac_to_string(m) for m in self.sublevels_m]
        return zip(self.sublevels_m, energies, representations)

    def frac_to_string(self, sublevel):
        """
        Convert a magnetic sublevel into an SD transition label fragment.

        Args:
            sublevel (Fraction): Magnetic quantum number.

        Returns:
            str: Spectroscopic label with explicit sign, such as 'S+1/2'.
        """
        # Helper class for converting energy levels to strings
        sublevel = str(sublevel)
        if not sublevel.startswith('-'):
            sublevel = '+' + sublevel
        together = self.spectoscopic_notation_rev[self.L] + sublevel
        return together


class EnergyLevel_CA_ion(EnergyLevel):
    '''
    Class for describing the energy levels of Calcium Ions. This is specific to Ca+ because it uses
    precisely measured g factors of the S and D states in the calculations.
    '''

    def lande_factor(self, S, L, J):
        """
        Return measured Ca+ Lande g-factors for supported S and D states.

        Args:
            S (Fraction): Spin quantum number.
            L (Fraction): Orbital angular momentum quantum number.
            J (Fraction): Total angular momentum quantum number.

        Returns:
            float: Measured g-factor for the requested state.
        """
        g_factor_S = 2.00225664  # Eur Phys JD 25 113-125
        g_factor_D = 1.2003340   # PRL 102, 023002 (2009)
        if S == Fraction('1/2') and L == Fraction('0') and J == Fraction('1/2'):
            g = g_factor_S
        elif S == Fraction('1/2') and L == Fraction('2') and J == Fraction('5/2'):
            g = g_factor_D
        return g


class SDTransitions(object):
    """
    Compute S-D transition labels and Zeeman-shifted energies for Ca+.

    The helper enumerates allowed transitions between S1/2 and D5/2 magnetic
    sublevels, converts transition labels to magnetic quantum numbers, and
    solves for magnetic field and zero-field offset from two measured lines.
    """

    S = EnergyLevel_CA_ion('S', '1/2')
    D = EnergyLevel_CA_ion('D', '5/2')
    allowed_transitions = [0, 1, 2]

    def transitions(self):
        """
        Return all allowed S-D transition labels at zero magnetic field.

        Returns:
            list[str]: Transition labels such as 'S-1/2D-5/2'.
        """
        transitions = []
        for m_s, E_s, repr_s in self.S.magnetic_to_energy(0):
            for m_d, E_d, repr_d in self.D.magnetic_to_energy(0):
                if abs(m_d-m_s) in self.allowed_transitions:
                    name = repr_s + repr_d
                    transitions.append(name)
        return transitions

    def get_transition_energies(self, B, zero_offset=0):
        '''returns the transition enenrgies where zero_offset is the 0-field transition energy between S and D'''
        ans = []
        for m_s, E_s, repr_s in self.S.magnetic_to_energy(B):
            for m_d, E_d, repr_d in self.D.magnetic_to_energy(B):
                if abs(m_d-m_s) in self.allowed_transitions:
                    name = repr_s + repr_d
                    diff = E_d - E_s
                    diff += zero_offset
                    ans.append((name, diff))
        return ans

    def energies_to_magnetic_field(self, transitions):
        """
        Calculate magnetic field and line-center offset from two transitions.

        Args:
            transitions (sequence): Two ``(transition_name, frequency)`` pairs.

        Returns:
            tuple(float, float): Magnetic field and zero-field frequency offset.

        Raises:
            Exception: If the wrong number of transitions is supplied or either
            transition is not allowed.
        """
        # Given two points in the form [(S-1/2D5+1/2, 1.0 MHz), (-1/2, 5+/2, 2.0 MHz)], calculates the magnetic field
        try:
            transition1, transition2 = transitions
        except ValueError:
            raise Exception("Wrong number of inputs in energies_to_magnetic_field")
        ms1, md1 = self.str_to_fractions(transition1[0])
        ms2, md2 = self.str_to_fractions(transition2[0])
        en1, en2 = transition1[1], transition2[1]
        if abs(md1 - ms1) not in self.allowed_transitions or abs(md2 - ms2) not in self.allowed_transitions:
            raise Exception("Such transitions are not allowed")
        s_scale = self.S.energy_scale
        d_scale = self.D.energy_scale
        B = (en2 - en1) / (d_scale * (md2 - md1) - s_scale * (ms2 - ms1))
        offset = en1 - (md1 * d_scale - ms1 * s_scale) * B
        return B, offset

    def str_to_fractions(self, inp):
        """
        Convert a transition label into S and D magnetic quantum numbers.

        Args:
            inp (str): Transition label such as 'S-1/2D+1/2'.

        Returns:
            tuple(Fraction, Fraction): S-state and D-state magnetic sublevels.
        """
        # Takes S-1/2D5+1/2 and converts to Fraction(-1/2), Fraction(1/2)
        return Fraction(inp[1:5]), Fraction(inp[6:10])
