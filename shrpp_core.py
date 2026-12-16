"""
SHRPP-F v5.0: Symmetry-Healed Recursive Photonic Processor
Core Mathematical & Numerical Simulation Engine (`shrpp_core.py`)
Author: Chutiphong Bunloed (2026)
"""

import numpy as np

# Fundamental Golden Ratio & Default Simulation Constants
PHI = (1.0 + np.sqrt(5.0)) / 2.0
TAU0 = 1.0
ALPHA = 0.5
THETA0 = 0.3
GAMMA = 1.0
K0 = 1.0


class SHRPPCore:
    """
    Core C*-algebraic and open quantum system simulation engine for SHRPP-F v5.0.
    """

    def __init__(
        self,
        dimension: int,
        alpha: float = ALPHA,
        gamma: float = GAMMA,
        k0: float = K0,
        tau0: float = TAU0,
        theta0: float = THETA0,
    ):
        if dimension , |3>, |4>) back to codespace (|0>, |1>)
        self.L_heal = np.zeros((dimension, dimension), dtype=complex)
        for i in range(min(3, dimension - 2)):
            self.L_heal[i, i + 2] = 1.0
        self.L_heal_dag = self.L_heal.conj().T

        # Canonical initial perturbed density matrix in error sector
        self.rho_error = np.zeros((dimension, dimension), dtype=complex)
        if dimension > 2:
            self.rho_error[2, 2] = 1.0
        else:
            self.rho_error[0, 0] = 1.0

    # ------------------------------------------------------------------
    # 1. Master Clock & Fibonacci Time Architecture (Sections 5 - 6)
    # ------------------------------------------------------------------

    def fibonacci_sequence(self, n_max: int) -> np.ndarray:
        """
        Generates Fibonacci sequence F_1, F_2, ..., F_{n_max} using float64
        to prevent int64 overflow for n_max >= 93.
        """
        if n_max <= 0:
            return np.array([], dtype=np.float64)
        seq = np.zeros(n_max, dtype=np.float64)
        if n_max >= 1:
            seq[0] = 1.0
        if n_max >= 2:
            seq[1] = 1.0
        for i in range(2, n_max):
            seq[i] = seq[i - 1] + seq[i - 2]
        return seq

    def fibonacci_time(self, n_max: int) -> np.ndarray:
        """Master Clock Fibonacci ticks: t_n = F_n * tau_0."""
        return self.fibonacci_sequence(n_max) * self.tau0

    def fibonacci_amplitudes(self, n_max: int) -> np.ndarray:
        """Golden-ratio damped amplitudes: a_n = phi^(-alpha * n)."""
        idx = np.arange(1, n_max + 1, dtype=np.float64)
        return self.phi ** (-self.alpha * idx)

    def fibonacci_phases(self, n_max: int) -> np.ndarray:
        """Alternating Fibonacci phases: theta_n = (-1)^(n-1) * theta_0."""
        idx = np.arange(n_max, dtype=np.float64)
        return ((-1.0) ** idx) * self.theta0

    # ------------------------------------------------------------------
    # 2. Lindblad Healing Dynamics & Numerical Integrators (Section 12)
    # ------------------------------------------------------------------

    def _lindblad_rhs(self, rho: np.ndarray) -> np.ndarray:
        """Right-hand side of the Lindblad master equation: d(rho)/dt."""
        commutator = -1j * (self.H @ rho - rho @ self.H)
        jump = self.L_heal @ rho @ self.L_heal_dag
        anticomm = 0.5 * (
            self.L_heal_dag @ self.L_heal @ rho + rho @ self.L_heal_dag @ self.L_heal
        )
        return commutator + self.gamma * (jump - anticomm)

    def lindblad_step(
        self, rho: np.ndarray, dt: float, method: str = "rk4"
    ) -> np.ndarray:
        """
        Advances density matrix rho by time step dt while enforcing
        machine-precision Hermiticity and Trace = 1 (< 1e-15 drift).
        """
        if method == "euler":
            rho_new = rho + self._lindblad_rhs(rho) * dt
        elif method == "rk4":
            k1 = self._lindblad_rhs(rho)
            k2 = self._lindblad_rhs(rho + 0.5 * dt * k1)
            k3 = self._lindblad_rhs(rho + 0.5 * dt * k2)
            k4 = self._lindblad_rhs(rho + dt * k3)
            rho_new = rho + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        else:
            raise ValueError(f"Unknown integration method: {method}")

        # Enforce exact Hermiticity and unit trace
        rho_new = 0.5 * (rho_new + rho_new.conj().T)
        tr = np.trace(rho_new)
        if np.abs(tr) > 0:
            rho_new = rho_new / tr
        return rho_new

    def lindblad_evolve(
        self, rho_init: np.ndarray, steps: int, dt: float, method: str = "rk4"
    ) -> np.ndarray:
        """Evolves density matrix rho_init over a given number of time steps."""
        rho = rho_init.copy()
        for _ in range(steps):
            rho = self.lindblad_step(rho, dt, method=method)
        return rho

    # ------------------------------------------------------------------
    # 3. Unified Mirror & Two-Sector Operators (Sections 8 - 10)
    # ------------------------------------------------------------------

    def mirror_components(self) -> list[np.ndarray]:
        """
        Returns the 4 mutually anticommuting 16x16 mirror components:
        [M_sym, M_fold, T_op, T_mir].
        """
        sx = np.array([[0, 1], [1, 0]], dtype=complex)
        sy = np.array([[0, -1j], [1j, 0]], dtype=complex)
        sz = np.array([[1, 0], [0, -1]], dtype=complex)
        i2 = np.eye(2, dtype=complex)

        m_sym = np.kron(np.kron(np.kron(sx, i2), i2), i2)
        m_fold = np.kron(np.kron(np.kron(sy, i2), i2), i2)
        t_op = np.kron(np.kron(np.kron(sz, sx), i2), i2)
        t_mir = np.kron(np.kron(np.kron(sz, sy), i2), i2)
        return [m_sym, m_fold, t_op, t_mir]

    def unified_mirror(self) -> np.ndarray:
        """
        Constructs the 16x16 Unified Mirror involution:
        M_uni = (M_sym + M_fold + T_op + T_mir) / 2, satisfying M_uni^2 = I.
        """
        m_sym, m_fold, t_op, t_mir = self.mirror_components()
        return (m_sym + m_fold + t_op + t_mir) / 2.0

    def generalized_mirror(self, level: int) -> tuple[np.ndarray, float]:
        """
        Constructs level-n generalized mirror M_n with spectral gap Delta M_n = 2 * F_n * k_0.
        Returns (M_n, k_n) where k_n = F_n * k_0.
        """
        f_level = float(np.round((self.phi**level) / np.sqrt(5.0)))
        k = f_level * self.k0
        m = np.zeros((self.d, self.d), dtype=complex)
        half = self.d // 2
        for i in range(half):
            m[i, i] = -k
        for i in range(half, self.d):
            m[i, i] = k
        return m, k

    def sector_projectors(self, level: int) -> tuple[np.ndarray, np.ndarray]:
        """
        Returns codespace projector P_C and error-space projector P_E
        for generalized mirror level n.
        """
        m, k = self.generalized_mirror(level)
        p_c = 0.5 * (self.I - m / k)
        p_e = 0.5 * (self.I + m / k)
        return p_c, p_e

    # ------------------------------------------------------------------
    # 4. State Metrics & Measurement-Free Readout (Sections 14 - 15)
    # ------------------------------------------------------------------

    def purity(self, rho: np.ndarray) -> float:
        """Computes state purity Tr(rho^2)."""
        return float(np.real(np.trace(rho @ rho)))

    def trace_drift(self, rho: np.ndarray) -> float:
        """Computes |Tr(rho) - 1|."""
        return float(np.abs(np.trace(rho) - 1.0))

    def hermiticity_error(self, rho: np.ndarray) -> float:
        """Computes Frobenius norm ||rho - rho^dagger||_F."""
        return float(np.linalg.norm(rho - rho.conj().T, ord="fro"))

    def conditional_expectation(
        self, rho: np.ndarray, level: int = 5
    ) -> np.ndarray:
        """
        Measurement-free algebraic readout E: A -> B (Eq. 10 & Eq. 79).
        Projects observable state onto the symmetry-invariant subalgebra without collapse.
        """
        p_c, p_e = self.sector_projectors(level)
        return p_c @ rho @ p_c + p_e @ rho @ p_e


# ----------------------------------------------------------------------
# 5. Standalone Spectral & Anti-Resonance Functions (Section 6)
# ----------------------------------------------------------------------

def resonance_amplitude(times: np.ndarray, omega: float) -> float:
    """Computes spectral response amplitude |sum_n exp(i * omega * t_n)|."""
    return float(np.abs(np.sum(np.exp(1j * omega * times))))


def resonance_spectrum(times: np.ndarray, omegas: np.ndarray) -> np.ndarray:
    """Evaluates resonance amplitude across a frequency array omegas."""
    # Vectorized outer product for high performance
    phase_matrix = np.exp(1j * np.outer(omegas, times))
    return np.abs(np.sum(phase_matrix, axis=1))


def fib_spectral_function(
    omegas: np.ndarray,
    n_max: int = 15,
    alpha: float = ALPHA,
    theta0: float = THETA0,
    tau0: float = TAU0,
) -> np.ndarray:
    """
    Computes complex Fibonacci spectral function:
    S(omega) = sum_{n=1}^{N} phi^(-alpha*n) * exp(i * (theta_n + omega * t_n)).
    """
    core = SHRPPCore(dimension=2, alpha=alpha, theta0=theta0, tau0=tau0)
    times = core.fibonacci_time(n_max)
    amps = core.fibonacci_amplitudes(n_max)
    phases = core.fibonacci_phases(n_max)

    weights = amps * np.exp(1j * phases)
    phase_matrix = np.exp(1j * np.outer(omegas, times))
    return phase_matrix @ weights
