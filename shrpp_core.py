import numpy as np

PHI = (1.0 + np.sqrt(5.0)) / 2.0
TAU0 = 1.0
ALPHA = 0.5
THETA0 = 0.3
GAMMA = 1.0
K0 = 1.0


class SHRPPCore:

    def __init__(
        self,
        dimension: int,
        alpha: float = ALPHA,
        gamma: float = GAMMA,
        k0: float = K0,
        tau0: float = TAU0,
        theta0: float = THETA0,
    ):
        if dimension < 2:
            raise ValueError("Dimension must be at least 2.")

        self.d = dimension
        self.alpha = alpha
        self.gamma = gamma
        self.k0 = k0
        self.phi = PHI
        self.tau0 = tau0
        self.theta0 = theta0

        self.I = np.eye(dimension, dtype=complex)
        self.H = np.zeros((dimension, dimension), dtype=complex)

        self.L_heal = np.zeros((dimension, dimension), dtype=complex)
        for i in range(min(3, dimension - 2)):
            self.L_heal[i, i + 2] = 1.0
        self.L_heal_dag = self.L_heal.conj().T

        self.rho_error = np.zeros((dimension, dimension), dtype=complex)
        if dimension > 2:
            self.rho_error[2, 2] = 1.0
        else:
            self.rho_error[0, 0] = 1.0

    def fibonacci_sequence(self, n_max: int) -> np.ndarray:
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
        return self.fibonacci_sequence(n_max) * self.tau0

    def fibonacci_amplitudes(self, n_max: int) -> np.ndarray:
        idx = np.arange(1, n_max + 1, dtype=np.float64)
        return self.phi ** (-self.alpha * idx)

    def fibonacci_phases(self, n_max: int) -> np.ndarray:
        idx = np.arange(n_max, dtype=np.float64)
        return ((-1.0) ** idx) * self.theta0

    def _lindblad_rhs(self, rho: np.ndarray) -> np.ndarray:
        commutator = -1j * (self.H @ rho - rho @ self.H)
        jump = self.L_heal @ rho @ self.L_heal_dag
        anticomm = 0.5 * (
            self.L_heal_dag @ self.L_heal @ rho + rho @ self.L_heal_dag @ self.L_heal
        )
        return commutator + self.gamma * (jump - anticomm)

    def lindblad_step(
        self, rho: np.ndarray, dt: float, method: str = "rk4"
    ) -> np.ndarray:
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

        rho_new = 0.5 * (rho_new + rho_new.conj().T)
        tr = np.trace(rho_new)
        if np.abs(tr) > 0:
            rho_new = rho_new / tr
        return rho_new

    def lindblad_evolve(
        self, rho_init: np.ndarray, steps: int, dt: float, method: str = "rk4"
    ) -> np.ndarray:
        rho = rho_init.copy()
        for _ in range(steps):
            rho = self.lindblad_step(rho, dt, method=method)
        return rho

    def mirror_components(self) -> list[np.ndarray]:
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
        m_sym, m_fold, t_op, t_mir = self.mirror_components()
        return (m_sym + m_fold + t_op + t_mir) / 2.0

    def generalized_mirror(self, level: int) -> tuple[np.ndarray, float]:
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
        m, k = self.generalized_mirror(level)
        p_c = 0.5 * (self.I - m / k)
        p_e = 0.5 * (self.I + m / k)
        return p_c, p_e

    def purity(self, rho: np.ndarray) -> float:
        return float(np.real(np.trace(rho @ rho)))

    def trace_drift(self, rho: np.ndarray) -> float:
        return float(np.abs(np.trace(rho) - 1.0))

    def hermiticity_error(self, rho: np.ndarray) -> float:
        return float(np.linalg.norm(rho - rho.conj().T, ord="fro"))

    def conditional_expectation(
        self, rho: np.ndarray, level: int = 5
    ) -> np.ndarray:
        p_c, p_e = self.sector_projectors(level)
        return p_c @ rho @ p_c + p_e @ rho @ p_e


def resonance_amplitude(times: np.ndarray, omega: float) -> float:
    return float(np.abs(np.sum(np.exp(1j * omega * times))))


def resonance_spectrum(times: np.ndarray, omegas: np.ndarray) -> np.ndarray:
    phase_matrix = np.exp(1j * np.outer(omegas, times))
    return np.abs(np.sum(phase_matrix, axis=1))


def fib_spectral_function(
    omegas: np.ndarray,
    n_max: int = 15,
    alpha: float = ALPHA,
    theta0: float = THETA0,
    tau0: float = TAU0,
) -> np.ndarray:
    core = SHRPPCore(dimension=2, alpha=alpha, theta0=theta0, tau0=tau0)
    times = core.fibonacci_time(n_max)
    amps = core.fibonacci_amplitudes(n_max)
    phases = core.fibonacci_phases(n_max)

    weights = amps * np.exp(1j * phases)
    phase_matrix = np.exp(1j * np.outer(omegas, times))
    return phase_matrix @ weights
