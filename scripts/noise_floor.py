#!/usr/bin/env python3
"""Table A1: effect of the voltage-measurement noise at no load, Eq. (34) against a linear closed-loop simulation.

Loop: sampled observer, linear feedback of slope k' = 240 1/s, one-sample command delay, no load (D = 0), no saturation,
white noise of standard deviation sigma_v on v_dc only. Prints the table; nothing is stored.
Usage: python scripts/noise_floor.py [seconds of simulated time, default 400]
"""
import math, os, sys
import numpy as np, yaml
from numba import njit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = yaml.safe_load(open(os.path.join(ROOT, "configs", "nominal.yaml"), encoding="utf-8"))
v = lambda a, b: float(C[a][b]["value"])
TS, CV, TF, TE, KMIN, BETA = v("timing", "Ts"), v("control", "cv"), v("supervision", "tau_f"), v("supervision", "tau_env"), v("supervision", "k_min"), v("supervision", "beta")
SIGV, KP = 0.2, 240.0


@njit(cache=False)
def loop(nu, lam, ts, cv, kp, tf, te):
    e = xi = z = q = dprev = f = env = 0.0; dec = math.exp(-ts / te); n = len(nu); D = np.empty(n); F = np.empty(n); E = np.empty(n)
    for k in range(n):
        y = e + nu[k]; dh = z + lam * y
        f += ts / tf * ((dh - dprev) / ts - f); dprev = dh; env = max(abs(f) / lam, env * dec)
        g = -dh - cv * y - kp * (y + cv * xi)          # commanded input divided by C
        D[k] = dh; F[k] = f / lam; E[k] = env
        xi += ts * y; z += ts * (-lam * z - lam * (g + lam * y)); e += ts * q; q = g
    return D, F, E


if __name__ == "__main__":
    n = int((float(sys.argv[1]) if len(sys.argv) > 1 else 400.0) / TS); nu = SIGV * np.random.default_rng(0).standard_normal(n); m = int(1.0 / TS)
    print("lambda | sigma_Dhat: Eq. (34), simulation | sigma_eps: Eq. (34), simulation | mean eps | mean k_s   (V/s)")
    for lam in (100.0, 250.0, 800.0):
        a, al = lam * TS, TS / TF; D, F, E = (x[m:] for x in loop(nu, lam, TS, CV, KP, TF, TE))
        sd = lam * SIGV * math.sqrt(2 / (2 - a)); se = SIGV / TF * math.sqrt(2 * (2 * (a + al) - a * al) / ((a + al - a * al) * (2 - a) * (2 - al)))
        # D~ = D_total - Dhat with zero load, i.e. the spread of Dhat itself
        print(f"{lam:6.0f} | {sd:6.1f} {D.std():6.1f} | {se:6.1f} {F.std():6.1f} | {E.mean():5.0f} | {KMIN + BETA * E.mean():5.0f}")
