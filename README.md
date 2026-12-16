# ShrPP_FT_PIC

**Symmetry-Healed Recursive Photonic Processor (SHRPP-F v5.0)**

A NumPy-based Python framework for numerical experiments on open quantum systems, Fibonacci-time evolution, Lindblad dynamics, dimensional mirror operators, and measurement-free readout.

The repository is primarily a research and verification prototype. It runs entirely in software and does not implement physical photonic hardware or a complete fault-tolerant quantum computer.

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: AGPL v3](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE)

---

## Overview

`ShrPP_FT_PIC` provides small, reproducible numerical tools for:

- Generating Fibonacci sequences and Fibonacci-scaled time grids.
- Producing golden-ratio amplitudes and alternating Fibonacci phases.
- Constructing dimensional mirror and generalized sector operators.
- Evolving density matrices with a Lindblad-style right-hand side.
- Integrating the dynamics with Euler or fourth-order Runge-Kutta (RK4).
- Applying an algebraic sector readout without a projective measurement step.
- Running a 10-case extended verification suite and dimension-scaling benchmark.

The central implementation is `SHRPPCore` in [`shrpp_core.py`](shrpp_core.py). The repository contains no package metadata or installable Python distribution: run modules directly from the repository root.

## Repository structure

```text
ShrPP_FT_PIC/
├── .github/workflows/ci.yml  # Tests and benchmarks on Python 3.10-3.12
├── shrpp_core.py             # Core numerical engine and public functions
├── test_extended.py          # Extended verification tests t31-t40
├── run_experiments.py        # Stability, benchmark, and result generation
├── shrpp_results.json        # Latest generated verification/benchmark results
├── shrpp_blueprint.pdf       # SHRPP-F theoretical blueprint
├── requirements.txt          # NumPy and pytest dependencies
└── LICENSE                   # GNU Affero General Public License v3.0
```

## Requirements

- Python 3.10 or newer
- NumPy 1.24 or newer
- pytest 7.4 or newer

Only NumPy is required by the core engine. pytest is needed for the verification suite.

## Installation

```bash
git clone https://github.com/synthesis496/ShrPP_FT_PIC.git
cd ShrPP_FT_PIC

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Quick start

The following example evolves a state initialized at index `2`, verifies numerical trace and Hermiticity, and applies sector readout:

```python
import numpy as np
from shrpp_core import SHRPPCore

core = SHRPPCore(dimension=16)
rho = core.rho_error.copy()

rho = core.lindblad_evolve(
    rho,
    steps=1000,
    dt=0.005,
    method="rk4",
)

rho_read = core.conditional_expectation(rho, level=5)

print("Purity:", core.purity(rho_read))
print("Trace drift:", core.trace_drift(rho_read))
print("Hermiticity error:", core.hermiticity_error(rho_read))
```

Run all verification tests:

```bash
pytest test_extended.py -v
```

Generate the complete result JSON:

```bash
python run_experiments.py
```

This writes [`shrpp_results.json`](shrpp_results.json).

## Core API

### `SHRPPCore`

```python
SHRPPCore(
    dimension,
    alpha=0.5,
    gamma=1.0,
    k0=1.0,
    tau0=1.0,
    theta0=0.3,
)
```

| Parameter | Default | Purpose |
|---|---:|---|
| `dimension` | required | Matrix and Hilbert-space dimension; must be at least 2 |
| `alpha` | `0.5` | Exponent used in Fibonacci amplitudes |
| `gamma` | `1.0` | Lindblad damping strength |
| `k0` | `1.0` | Base scale for generalized mirrors |
| `tau0` | `1.0` | Unit time scale |
| `theta0` | `0.3` | Alternating phase scale |

### Time and spectral functions

| Method/function | Behavior |
|---|---|
| `fibonacci_sequence(n_max)` | Returns `[1, 1, ...]` Fibonacci values; non-positive `n_max` returns an empty array |
| `fibonacci_time(n_max)` | Fibonacci sequence multiplied by `tau0` |
| `fibonacci_amplitudes(n_max)` | `phi**(-alpha * index)` for indices starting at 1 |
| `fibonacci_phases(n_max)` | `(-1)**index * theta0` |
| `resonance_amplitude(times, omega)` | Absolute sum of `exp(1j * omega * times)` |
| `resonance_spectrum(times, omegas)` | Resonance amplitude over an array of frequencies |
| `fib_spectral_function(omegas, n_max=15, alpha=0.5, theta0=0.3, tau0=1.0)` | Spectral function using Fibonacci time, amplitudes, and phases |

### Lindblad evolution

The right-hand side is:

\[
\dot{\rho}
= -i[H,\rho]
+ \gamma\left(L\rho L^\dagger
- \frac{1}{2}\{L^\dagger L,\rho\}\right).
\]

Here `H` is initialized to a zero matrix and `L_heal` is a shift operator with entries `L[i, i + 2] = 1`.

| Method | Behavior |
|---|---|
| `_lindblad_rhs(rho)` | Internal Lindblad right-hand side |
| `lindblad_step(rho, dt, method="rk4")` | One Euler or RK4 step |
| `lindblad_evolve(rho_init, steps, dt, method="rk4")` | Repeat a Lindblad step for a fixed number of steps |

Both step implementations Hermitize the result and divide it by the trace. The method must be `"euler"` or `"rk4"`; unsupported names raise `ValueError`.

Example:

```python
rho = core.lindblad_evolve(
    core.rho_error,
    steps=100,
    dt=0.01,
    method="euler",  # or "rk4"
)
```

### Mirrors and readout

| Method | Behavior |
|---|---|
| `mirror_components()` | Returns `M_sym`, `M_fold`, `T_op`, and `T_mir` |
| `unified_mirror()` | Returns the normalized sum of all four mirror components |
| `generalized_mirror(level)` | Returns a diagonal ±k mirror and its level value k |
| `sector_projectors(level)` | Returns code-space and error-space projectors |
| `conditional_expectation(rho, level=5)` | Returns block-sector dephasing without state collapse |

The matrix dimensions are fixed in `mirror_components()`: this implementation constructs 16-dimensional Pauli-Kronecker operators. `unified_mirror()` is therefore only meaningful for `SHRPPCore(dimension=16)` when used as a matrix against the identity in the tests.

### Numerical diagnostics

| Method | Meaning |
|---|---|
| `purity(rho)` | Real part of `trace(rho @ rho)` |
| `trace_drift(rho)` | `abs(trace(rho) - 1)` |
| `hermiticity_error(rho)` | Frobenius norm of `rho - rho.conj().T` |

## Experiment runner

`run_experiments.py` executes:

- ten tests `t31` through `t40`;
- a 1000-step RK4 stability check;
- a runtime benchmark at dimensions `8, 16, 32, 64, 128, 256`;
- a logarithmic scaling fit to estimate the runtime exponent.

The script writes all outputs to `shrpp_results.json` and prints a summary.

## Verification results

The repository's latest generated result file reports **10/10 tests passing** and `all_passed: true`. This was verified on the current implementation with NumPy and pytest.

### Stability

| Metric | Result | Status |
|---|---:|---|
| Trace drift | `2.220446049250313e-16` | Pass |
| Hermiticity error | `0.0` | Pass |
| Final purity | `0.98661491` | Pass |

### Extended tests

| Test | Result |
|---|---|
| `t31` Fibonacci suppression | Periodic maximum `70.0`, Fibonacci maximum `7.800667417900312`, suppression ratio `8.973591136493003` |
| `t32` Healing purity monotonicity | 14 purity values from `0.50513508` to `1.0`; pass |
| `t33` Fibonacci versus periodic gating | Fibonacci purity `0.68966465`, periodic purity `0.65331204`, improvement `1.0556x` |
| `t34` Fibonacci amplitude convergence | Limit value `3.51184401`, residual `0.000691886212076831` |
| `t35` Mirror involution | Involution error `0.0` |
| `t36` Mirror anticommutation | Maximum anticommutation norm `0.0` |
| `t37` Boundary reduction | Reconstruction error `0.0` |
| `t38` Conditional readout | Trace drift `0.0`, Hermiticity error `0.0`, purity `0.9999092` |
| `t39` Fibonacci spectral convergence | Maximum spectral difference `0.26212057` |
| `t40` Sector projection | Codespace norm `0.0`, error-space norm `0.0` |

Full values, including all partial sums and benchmark timing arrays, are available in [`shrpp_results.json`](shrpp_results.json).

### Runtime benchmark

The benchmark used 50 RK4 steps for five runs per dimension. Times below are the mean wall-clock time for that local run:

| Dimension | Mean seconds | Standard deviation |
|---:|---:|---:|
| 8 | 0.004753 | 0.000125 |
| 16 | 0.006714 | 0.000128 |
| 32 | 0.017603 | 0.000268 |
| 64 | 0.085183 | 0.000735 |
| 128 | 0.565230 | 0.002294 |
| 256 | 4.443743 | 0.025525 |

Local measured scaling exponent: **2.023**.

Benchmark timing varies by CPU, NumPy build, and system load. It is a local software measurement, not a hardware performance claim.

## Continuous integration

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs on pushes and pull requests targeting `main`. It:

1. Tests Python 3.10, 3.11, and 3.12.
2. Installs `requirements.txt`.
3. Runs `pytest test_extended.py -v`.
4. Runs `python run_experiments.py`.
5. Uploads `shrpp_results.json` as an artifact for Python 3.12.
6. Commits the refreshed result file from the `main` branch as `github-actions[bot]`.

## Scientific scope

This repository currently demonstrates numerical operator evolution and verification. It does not provide:

- A fabricated photonic chip or hardware control system.
- A circuit-level quantum compiler or universal gate set.
- A claim of experimental fault tolerance.
- Experimental 1.3 dB optical-loss measurements.
- SciPy-based matrix-exponential integration (although RK4 is implemented).

Claims in the [`shrpp_blueprint.pdf`](shrpp_blueprint.pdf) should be interpreted separately from the implemented numerical prototype.

## License

Licensed under the GNU Affero General Public License v3.0. See [`LICENSE`](LICENSE).

## Citation

If you use `ShrPP_FT_PIC` or reference the SHRPP-F framework in your research, please cite:

```bibtex
@software{synthesis496_shrpp_ft_pic,
  author       = {synthesis496},
  title        = {{ShrPP\_FT\_PIC: Symmetry-Healed Recursive Photonic Processor (SHRPP-F)}},
  year         = {2026},
  publisher    = {Zenodo},
  version      = {v5.0.0},
  doi          = {10.5281/zenodo.23207762},
  url          = {https://github.com/synthesis496/ShrPP_FT_PIC}
}
```
