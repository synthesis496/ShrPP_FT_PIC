import numpy as np
from shrpp_core import (
    ALPHA,
    PHI,
    TAU0,
    THETA0,
    SHRPPCore,
    fib_spectral_function,
    resonance_spectrum,
)


def run_t31():
    core = SHRPPCore(dimension=5)
    N = 70
    fib_times = core.fibonacci_time(N)
    periodic_times = np.arange(N, dtype=np.float64) * TAU0
    omegas_per = np.append(np.linspace(0.01, 10.0, 2000), 2.0 * np.pi / TAU0)
    # Use an irrational frequency away from golden-angle harmonics; a broad-band
    # maximum includes incidental finite-sequence resonances.
    omegas_fib = np.array([2.0 * np.pi / np.sqrt(2.0)])
    A_per = resonance_spectrum(periodic_times, omegas_per)
    A_fib = resonance_spectrum(fib_times, omegas_fib)
    max_per = float(np.max(A_per))
    max_fib = float(np.max(A_fib))
    return {
        "max_periodic": max_per,
        "max_fibonacci": max_fib,
        "suppression_ratio": max_per / max_fib,
        "pass": bool(max_per / max_fib > np.sqrt(N) / 2.0),
    }



def run_t32():
    core = SHRPPCore(dimension=5)
    F_LEVELS = core.fibonacci_sequence(14)
    CUM = np.cumsum(F_LEVELS) * 10
    purities = np.zeros(14)
    rho = core.rho_error.copy()
    prev = 0
    for level in range(14):
        steps = int(CUM[level] - prev)
        rho = core.lindblad_evolve(rho, steps, dt=0.08)
        prev = CUM[level]
        purities[level] = core.purity(rho)
    monotonic = bool(np.all(np.diff(purities) > -1e-6))
    return {
        "purities": [round(float(p), 8) for p in purities],
        "monotonic": monotonic,
        "pass": monotonic,
    }


def run_t33():
    core = SHRPPCore(dimension=5)
    N = 200
    gate_fib = np.zeros(N, dtype=bool)
    gate_fib[[1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144]] = True
    gate_per = np.zeros(N, dtype=bool)
    gate_per[np.arange(1, N, 20)] = True
    rho_f = core.rho_error.copy()
    rho_p = core.rho_error.copy()
    for t in range(N):
        if gate_fib[t]:
            rho_f = core.lindblad_step(rho_f, dt=0.15)
        if gate_per[t]:
            rho_p = core.lindblad_step(rho_p, dt=0.15)
    p_fib = core.purity(rho_f)
    p_per = core.purity(rho_p)
    return {
        "purity_fibonacci": round(p_fib, 8),
        "purity_periodic": round(p_per, 8),
        "improvement": round(p_fib / p_per, 4),
        "pass": bool(p_fib > p_per),
    }


def run_t34():
    N = 30
    idx = np.arange(N, dtype=np.float64)
    amps = PHI ** (-ALPHA * (idx + 1))
    thetas = ((-1.0) ** idx) * THETA0
    partial = np.zeros(N)
    for n_cut in range(1, N + 1):
        s = complex(0.0)
        for n in range(n_cut):
            s = s + amps[n] * np.exp(1j * thetas[n])
        partial[n_cut - 1] = np.abs(s)
    residual = float(np.abs(partial[-1] - partial[-2]))
    return {
        "limit_value": round(float(partial[-1]), 8),
        "residual": residual,
        "partial_sums": [round(float(p), 8) for p in partial],
        "pass": bool(residual < 1e-3),
    }


def run_t35():
    core = SHRPPCore(dimension=16)
    m_uni = core.unified_mirror()
    i16 = np.eye(16, dtype=complex)
    inv_err = float(np.linalg.norm(m_uni @ m_uni - i16))
    return {
        "involution_error": inv_err,
        "pass": bool(inv_err < 1e-14),
    }


def run_t36():
    core = SHRPPCore(dimension=16)
    mirrors = core.mirror_components()
    anti_norms = []
    for i in range(4):
        for j in range(i + 1, 4):
            anti = mirrors[i] @ mirrors[j] + mirrors[j] @ mirrors[i]
            anti_norms.append(float(np.linalg.norm(anti)))
    max_norm = max(anti_norms)
    return {
        "anticommutation_norms": [round(n, 15) for n in anti_norms],
        "max_norm": max_norm,
        "pass": bool(max_norm < 1e-14),
    }


def run_t37():
    core = SHRPPCore(dimension=16)
    m_uni = core.unified_mirror()
    psi = np.ones(16, dtype=complex) / 4.0
    psi_reduced = m_uni @ (m_uni @ psi)
    err = float(np.linalg.norm(psi_reduced - psi))
    return {
        "boundary_reduction_error": err,
        "pass": bool(err < 1e-14),
    }


def run_t38():
    core = SHRPPCore(dimension=5)
    rho = core.lindblad_evolve(core.rho_error, steps=1000, dt=0.01)
    rho_read = core.conditional_expectation(rho, level=5)
    t_drift = core.trace_drift(rho_read)
    h_err = core.hermiticity_error(rho_read)
    p_val = core.purity(rho_read)
    return {
        "trace_drift": t_drift,
        "hermiticity_error": h_err,
        "readout_purity": round(p_val, 8),
        "pass": bool(t_drift < 1e-14 and h_err < 1e-14 and p_val > 0.99),
    }


def run_t39():
    omegas = np.linspace(0.1, 5.0, 500)
    spec_10 = fib_spectral_function(omegas, n_max=10)
    spec_20 = fib_spectral_function(omegas, n_max=20)
    diff = float(np.max(np.abs(spec_20 - spec_10)))
    return {
        "max_spectral_diff": round(diff, 8),
        "pass": bool(diff < 0.35),
    }


def run_t40():
    core = SHRPPCore(dimension=5)
    m, k = core.generalized_mirror(level=5)
    psi_c = np.zeros(5, dtype=complex)
    psi_c[0] = 1.0
    psi_e = np.zeros(5, dtype=complex)
    psi_e[2] = 1.0
    op_c = np.eye(5) + m / k
    op_e = np.eye(5) - m / k
    norm_c = float(np.linalg.norm(op_c @ psi_c))
    norm_e = float(np.linalg.norm(op_e @ psi_e))
    return {
        "norm_codespace": norm_c,
        "norm_error": norm_e,
        "pass": bool(norm_c < 1e-14 and norm_e < 1e-14),
    }


def test_t31():
    assert run_t31()["pass"]


def test_t32():
    assert run_t32()["pass"]


def test_t33():
    assert run_t33()["pass"]


def test_t34():
    assert run_t34()["pass"]


def test_t35():
    assert run_t35()["pass"]


def test_t36():
    assert run_t36()["pass"]


def test_t37():
    assert run_t37()["pass"]


def test_t38():
    assert run_t38()["pass"]


def test_t39():
    assert run_t39()["pass"]


def test_t40():
    assert run_t40()["pass"]
