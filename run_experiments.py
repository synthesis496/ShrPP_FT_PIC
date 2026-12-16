import json
import time
import numpy as np
from shrpp_core import SHRPPCore
from test_extended import (
    run_t31,
    run_t32,
    run_t33,
    run_t34,
    run_t35,
    run_t36,
    run_t37,
    run_t38,
    run_t39,
    run_t40,
)


def run_stability_check():
    core = SHRPPCore(dimension=16)
    rho = core.rho_error.copy()
    rho_evolved = core.lindblad_evolve(rho, steps=1000, dt=0.005, method="rk4")
    t_drift = core.trace_drift(rho_evolved)
    h_err = core.hermiticity_error(rho_evolved)
    return {
        "trace_drift": t_drift,
        "hermiticity_error": h_err,
        "final_purity": round(core.purity(rho_evolved), 8),
        "pass": bool(t_drift < 1e-15 and h_err < 1e-15),
    }


def run_benchmark():
    DIMS = [8, 16, 32, 64, 128, 256]
    TIMES = []
    TIMES_STD = []
    for dim in DIMS:
        core = SHRPPCore(dimension=dim)
        rho_b = np.zeros((dim, dim), dtype=complex)
        rho_b[0, 0] = 1.0
        runs = []
        for _ in range(5):
            start = time.perf_counter()
            rho_t = rho_b.copy()
            for _ in range(50):
                rho_t = core.lindblad_step(rho_t, dt=0.001, method="rk4")
            runs.append(time.perf_counter() - start)
        TIMES.append(float(np.mean(runs)))
        TIMES_STD.append(float(np.std(runs)))
    LOG_D = np.log(np.array(DIMS, dtype=float))
    LOG_T = np.log(np.array(TIMES))
    COEFFS = np.polyfit(LOG_D, LOG_T, 1)
    return {
        "dimensions": DIMS,
        "times": [round(t, 6) for t in TIMES],
        "std": [round(s, 6) for s in TIMES_STD],
        "scaling_exponent": round(float(COEFFS[0]), 4),
    }


def main():
    test_suite = {
        "t31": run_t31(),
        "t32": run_t32(),
        "t33": run_t33(),
        "t34": run_t34(),
        "t35": run_t35(),
        "t36": run_t36(),
        "t37": run_t37(),
        "t38": run_t38(),
        "t39": run_t39(),
        "t40": run_t40(),
    }
    stability = run_stability_check()
    benchmark = run_benchmark()

    passed_count = sum(1 for v in test_suite.values() if v["pass"])
    total_count = len(test_suite)

    results = {
        **test_suite,
        "stability": stability,
        "benchmark": benchmark,
        "summary": {
            "tests_passed": passed_count,
            "tests_total": total_count,
            "all_passed": bool(passed_count == total_count and stability["pass"]),
        },
    }

    with open("shrpp_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print(f"Verification Complete: {passed_count}/{total_count} passed.")
    print(f"Scaling Exponent: {benchmark['scaling_exponent']}")


if __name__ == "__main__":
    main()
