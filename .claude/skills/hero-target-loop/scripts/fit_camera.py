"""Fit a Blender camera to a target image so the asset can be rendered from the target's own angle.

Give it 6+ correspondences: a 3D point on the asset (metres, scene coordinates) and the pixel where
that same point sits in the target image (read the pixels off the image by eye; wheel axles, ground
contact points and the top of the body work well because they are unambiguous).

  python fit_camera.py points.json
points.json: {"width": 1860, "height": 1180, "sensor": 36, "lens_range": [24, 135],
              "points": [[[x, y, z], [px, py]], ...]}

Prints camera location, look-at target, lens (mm) and the RMS error in pixels. Under ~40 px on a
~1900 px image is good enough for side-by-sides; the target is usually a reinterpretation, not a
photo of the mesh, so it will never be exact. Needs numpy + scipy (use a project venv).
"""
import json, sys
import numpy as np
from scipy.optimize import least_squares

cfg = json.load(open(sys.argv[1]))
W, H, S = cfg["width"], cfg["height"], cfg.get("sensor", 36)
pts = [(np.array(P, float), np.array(q, float)) for P, q in cfg["points"]]
centre = np.mean([P for P, _ in pts], axis=0)
LENS = cfg.get("lens_range", [24, 135])  # keeps the fit from running off to a far camera with a huge lens


def proj(p, P):
    c, t, lens = np.array(p[0:3]), np.array(p[3:6]), p[6]
    f = t - c; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f)
    d = P - c; z = d @ f
    return np.array([d @ r / z * lens / S * W + W / 2, H / 2 - d @ u / z * lens / S * W])


def res(p):
    return np.concatenate([proj(p, P) - q for P, q in pts])


best = None
for az in range(0, 360, 30):
    for dist in (2.5, 4, 6):
        for el in (0.15, 0.5):
            a = np.radians(az)
            p0 = [centre[0] + dist * np.cos(a), centre[1] + dist * np.sin(a), centre[2] + dist * el, *centre, 50]
            try:
                lo = [-np.inf] * 6 + [LENS[0]]; hi = [np.inf] * 6 + [LENS[1]]
                r = least_squares(res, p0, bounds=(lo, hi))
            except Exception:
                continue
            if (best is None or r.cost < best.cost):
                best = r
x = best.x
print("location", [round(float(v), 3) for v in x[0:3]])
print("look_at ", [round(float(v), 3) for v in x[3:6]])
print("lens_mm ", round(float(x[6]), 1), " sensor", S)
print("rms_px  ", round(float(np.sqrt(2 * best.cost / len(best.fun))), 1))
for P, q in pts:
    print(" ", P.tolist(), q.tolist(), "->", [round(float(v)) for v in proj(x, P)])
