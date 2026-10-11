"""P08 Healthscape design sketches, rendered from real CDC PLACES 2025 county rows.

Usage (from the project root; RAW is a scratch dir holding SoQL pulls of swc5-untb for
GHLTH, DENTAL and LONELINESS with columns locationid, stateabbr, locationname,
datavaluetypeid, data_value, low/high_confidence_limit, totalpop18plus, geolocation):
  uv run --with numpy --with scipy --with pillow python design/sketches/render_sketches.py RAW

Writes disc rasters (PNG) for three concepts; render_sheet.mjs wraps them in SVG frames.
Sketch-grade only (VISUAL_DESIGN section 2): PLACES = a flat, geography-seeded raster power
diagram with equal targets; PEOPLE = a Gastner-Newman diffusion warp of that mosaic with a radial
re-normalisation to the circle. solve() with population targets and solve_h() (hierarchical)
are kept because they produced the two rejected iterations (bubbles; convex treemap territories).
The build layout is exact and offline (DR-1).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

RAW = Path(sys.argv[1])
OUT = Path(__file__).parent
RNG = np.random.default_rng(20261011)

# ---------- data ----------
def load(m):
    return [r for r in json.load(open(RAW / f"{m}.json")) if r["stateabbr"] != "US"]

base = {}
for r in load("DENTAL"):  # 2022 measure: all 3,144 counties, gives positions + adults
    lon, lat = r["geolocation"]["coordinates"]
    base[r["locationid"]] = dict(st=r["stateabbr"], name=r["locationname"], lon=lon, lat=lat, adults=int(r["totalpop18plus"]))
fips = sorted(base)
N = len(fips)
idx = {f: i for i, f in enumerate(fips)}

def values(m, t):
    v = np.full(N, np.nan); lo = np.full(N, np.nan); hi = np.full(N, np.nan)
    sup = np.zeros(N, bool); present = np.zeros(N, bool)
    for r in load(m):
        if r["datavaluetypeid"] != t:
            continue
        i = idx[r["locationid"]]; present[i] = True
        if r.get("data_value") is None:
            sup[i] = True
        else:
            v[i] = float(r["data_value"]); lo[i] = float(r["low_confidence_limit"]); hi[i] = float(r["high_confidence_limit"])
    return v, lo, hi, sup, present

adults = np.array([base[f]["adults"] for f in fips], float)
states = np.array([base[f]["st"] for f in fips])

# ---------- projection: Albers CONUS, AK and HI as insets (sketch constants) ----------
def albers(lon, lat, lat1=29.5, lat2=45.5, lat0=23.0, lon0=-96.0):
    p = math.radians
    n = (math.sin(p(lat1)) + math.sin(p(lat2))) / 2
    C = math.cos(p(lat1)) ** 2 + 2 * n * math.sin(p(lat1))
    r0 = math.sqrt(C - 2 * n * math.sin(p(lat0))) / n
    rr = math.sqrt(C - 2 * n * math.sin(p(lat))) / n
    th = n * p(lon - lon0)
    return rr * math.sin(th), r0 - rr * math.cos(th)

xy = np.zeros((N, 2))
for i, f in enumerate(fips):
    b = base[f]
    if b["st"] == "AK":
        x, y = albers(b["lon"], b["lat"], 55, 65, 50, -154); xy[i] = (x * 0.35 - 0.33, y * 0.35 + 0.02)
    elif b["st"] == "HI":
        x, y = albers(b["lon"], b["lat"], 8, 18, 3, -157); xy[i] = (x - 0.09, y + 0.03)
    else:
        xy[i] = albers(b["lon"], b["lat"])
xy[:, 1] = -xy[:, 1]  # screen y down
xy -= np.average(xy, axis=0, weights=None)

# map into the unit disc: polar stretch so the country's extent in each direction touches the rim
ang = np.arctan2(xy[:, 1], xy[:, 0]); rad = np.hypot(xy[:, 0], xy[:, 1])
bins = 72; b = ((ang + np.pi) / (2 * np.pi) * bins).astype(int) % bins
ext = np.array([np.percentile(rad[b == k], 98) if (b == k).sum() > 3 else np.nan for k in range(bins)])
ext = np.where(np.isnan(ext), np.nanmax(ext), ext)
ext = ndimage.uniform_filter1d(np.concatenate([ext[-4:], ext, ext[:4]]), 5)[4:-4]
unit = xy / ext[b, None] * 0.97
unit *= np.minimum(1, 0.97 / np.hypot(unit[:, 0], unit[:, 1]))[:, None]

# ---------- raster power diagram (lifting trick), area targets ----------
def _pixels(R):
    g = np.arange(-R + 0.5, R)
    X, Y = np.meshgrid(g, g)
    inside = X ** 2 + Y ** 2 <= R * R
    return X, inside, np.stack([X[inside], Y[inside]], 1)

def _assign(s, w, P):
    M = w.max() + 1.0
    _, lab = cKDTree(np.column_stack([s, np.sqrt(M - w)])).query(np.column_stack([P, np.zeros(len(P))]), workers=-1)
    return lab

def _iterate(targets, s, w, P, iters, step0, lloyd=0.5, decay=0.992):
    n = len(targets)
    if n == 1:
        return 0.0, P.mean(0, keepdims=True), np.zeros(1)
    T = targets / targets.sum() * len(P)
    best = (9.0, s.copy(), w.copy())
    for it in range(iters):
        lab = _assign(s, w, P)
        A = np.bincount(lab, minlength=n).astype(float)
        err = np.abs(A - T).sum() / len(P)
        if err < best[0]:
            best = (err, s.copy(), w.copy())
        cx = np.bincount(lab, P[:, 0], n); cy = np.bincount(lab, P[:, 1], n); h = A > 0
        cen = s.copy(); cen[h] = np.column_stack([cx[h] / A[h], cy[h] / A[h]])
        s = lloyd * cen + (1 - lloyd) * s
        w = w + step0 * decay ** it * (T - A) / math.pi
        dd, nb = cKDTree(s).query(s, k=min(9, n))
        for _ in range(3):  # every site stays inside its own power cell
            w = np.maximum(w, (w[nb[:, 1:]] - dd[:, 1:] ** 2).max(1) + 0.25)
    return best

def solve(targets, R, coarse_R=300, iters=220, polish=16):
    _, _, Pc = _pixels(coarse_R)
    err, s, w = _iterate(targets, unit * coarse_R + RNG.normal(0, 0.01, (N, 2)), np.zeros(N), Pc, iters, 0.3)
    k = R / coarse_R
    X, inside, P = _pixels(R)
    err, s, w = _iterate(targets, s * k, w * k * k, P, polish, 0.15 * 0.992 ** iters)
    lab = _assign(s, w, P)
    A = np.bincount(lab, minlength=N)
    lab_img = np.full(X.shape, -1); lab_img[inside] = lab
    print(f"solve R={R} area error {err:.3f} (share of disc misallocated / 2 = {err/2:.3f}) empty {int((A == 0).sum())} targets<1px {int((targets / targets.sum() * len(P) < 1).sum())}")
    return lab_img, s, w

def solve_h(targets, R, groups):
    """States first (area = sum of their counties), then counties inside each state's pixels."""
    X, inside, P = _pixels(R)
    gid = sorted(set(groups)); gi = np.array([gid.index(g) for g in groups])
    gt = np.bincount(gi, targets, len(gid))
    gs = np.array([unit[gi == k].mean(0) for k in range(len(gid))]) * R
    _, s, w = _iterate(gt, gs, np.zeros(len(gid)), P, 260, 0.3)
    slab = _assign(s, w, P)
    lab = np.zeros(len(P), int); errs = 0.0
    for k in range(len(gid)):
        members = np.where(gi == k)[0]; Q = P[slab == k]
        if len(Q) == 0: continue
        u = unit[members]
        lo_u, hi_u = u.min(0), u.max(0); lo_q, hi_q = Q.min(0), Q.max(0)
        seed = lo_q + (u - lo_u) / np.maximum(hi_u - lo_u, 1e-9) * (hi_q - lo_q)
        seed = Q[cKDTree(Q).query(seed)[1]] + RNG.normal(0, 0.05, seed.shape)
        e, sk, wk = _iterate(targets[members], seed, np.zeros(len(members)), Q, 160, 0.3)
        errs += e * len(Q)
        lab[slab == k] = members[_assign(sk, wk, Q)] if len(members) > 1 else members[0]
    lab_img = np.full(X.shape, -1); lab_img[inside] = lab
    print(f"solve_h R={R} county area error {errs / len(P):.3f} empty {N - len(np.unique(lab))}")
    return lab_img

def diffusion_warp(lab_img, weights, iters=700):
    """Gastner-Newman diffusion cartogram of an equal-area label raster (sketch grade).
    Density = weight / cell pixels inside the disc, mean density outside (the sea).
    Grid points flow along -grad(rho)/rho; the warped boundary is then re-normalised radially
    to the circle (the build needs a no-flux disc boundary instead: DR-2)."""
    H0 = lab_img.shape[0]; f = 4
    inside0 = lab_img >= 0
    H = H0 // f; pad = H // 2; L = H + 2 * pad
    inside = inside0
    A = np.bincount(lab_img[inside], minlength=N).astype(float)
    dens_c = np.where(A > 0, weights / np.maximum(A, 1), 0)
    rho0 = np.full((L, L), 0.0)
    core = np.where(inside, dens_c[np.maximum(lab_img, 0)], np.nan)
    mean = np.nanmean(core)
    core = np.where(inside, core, mean)
    rho0[pad:pad + H, pad:pad + H] = core[: H * f, : H * f].reshape(H, f, H, f).mean((1, 3))
    rho0[rho0 == 0] = mean
    rho0 = np.where(np.isfinite(rho0), rho0, mean)
    kx = np.fft.fftfreq(L) * 2 * np.pi
    KX, KY = np.meshgrid(kx, kx)
    K2 = KX ** 2 + KY ** 2
    F0 = np.fft.fft2(rho0)
    yy, xx = np.mgrid[0:H0, 0:H0].astype(float)
    py = yy[inside] / f + pad; px = xx[inside] / f + pad
    lab_pts = lab_img[inside]
    t, dt = 0.0, 0.2
    for it in range(iters):
        Ft = F0 * np.exp(-K2 * t)
        rho = np.maximum(np.real(np.fft.ifft2(Ft)), 1e-3 * mean)
        gx = np.real(np.fft.ifft2(1j * KX * Ft)); gy = np.real(np.fft.ifft2(1j * KY * Ft))
        vx = -gx / rho; vy = -gy / rho
        cvx = ndimage.map_coordinates(vx, [py, px], order=1, mode="nearest")
        cvy = ndimage.map_coordinates(vy, [py, px], order=1, mode="nearest")
        cvx = np.nan_to_num(cvx); cvy = np.nan_to_num(cvy)
        step = min(dt, 0.8 / max(np.abs(cvx).max(), np.abs(cvy).max(), 1e-9))
        px += cvx * step; py += cvy * step
        t += step; dt *= 1.02
        if t > 2.0 * L * L: break
    # radial re-normalisation to the circle
    cx = cy = pad + H / 2
    ang = np.arctan2(py - cy, px - cx); rad = np.hypot(px - cx, py - cy)
    b = ((ang + np.pi) / (2 * np.pi) * 180).astype(int) % 180
    ext = np.array([rad[b == k].max() if (b == k).any() else H / 2 for k in range(180)])
    ext = ndimage.uniform_filter1d(ext, 3, mode="wrap")
    rad = rad / ext[b] * (H0 / 2 - 0.5)
    qx = H0 / 2 + rad * np.cos(ang); qy = H0 / 2 + rad * np.sin(ang)
    _, nn = cKDTree(np.column_stack([qx, qy])).query(np.column_stack([xx[inside], yy[inside]]), workers=-1)
    out = np.full(lab_img.shape, -1); out[inside] = lab_pts[nn]
    A2 = np.bincount(out[inside], minlength=N).astype(float)
    T = weights / weights.sum() * inside.sum()
    print(f"diffusion t={t:.0f} iters={it + 1} area error {np.abs(A2 - T).sum() / inside.sum():.3f} empty {int((A2 == 0).sum())}")
    return out

# ---------- colour ----------
def hx(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255

RAW_STOPS = ["#7A3BEE", "#8F5BF3", "#A47CF6", "#BA9DF9", "#CFBFFB", "#E5DFFD", "#FFFFFF"]

def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def unlin(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)

def lum(c):
    return float(lin(c) @ [0.2126, 0.7152, 0.0722])

def match_lum(hue_hex, target):
    """Mix a hue with white or scale it so its relative luminance equals target."""
    h = lin(hx(hue_hex)); lo, hi = 0.0, 1.0
    for _ in range(40):
        t = (lo + hi) / 2
        c = h * (2 * t) if t < 0.5 else h + (1 - h) * (2 * t - 1)
        if float(c @ [0.2126, 0.7152, 0.0722]) < target: lo = t
        else: hi = t
    return unlin(c)

SMOOTH_STOPS = [match_lum("#4FD8C4", lum(hx(s))) for s in RAW_STOPS]

def ramp(q, stops):
    q = np.clip(q, 0, 1) * (len(stops) - 1)
    k = np.minimum(q.astype(int), len(stops) - 2); f = (q - k)[:, None]
    S = np.array([hx(s) if isinstance(s, str) else s for s in stops])
    return S[k] * (1 - f) + S[k + 1] * f

def quant(v):
    ok = ~np.isnan(v); q = np.full(len(v), np.nan)
    order = np.argsort(np.argsort(v[ok])); q[ok] = order / max(1, ok.sum() - 1)
    return q

def hatch(shape, pitch=7, width=1.2, angle=45):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    d = (xx + yy) if angle == 45 else (xx - yy)
    return (d % pitch) < width

def shade(lab, cols, missing, suppressed, unstable, state_of, glow=True, lamp=True):
    H, W = lab.shape
    inside = lab >= 0
    L = np.where(inside, lab, 0)
    img = cols[L]
    # seams: absences of light where neighbouring labels differ; wider between states
    dif_c = np.zeros((H, W), bool); dif_s = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a = L[: H - dy, : W - dx]; b2 = L[dy:, dx:]
        d = a != b2
        dif_c[: H - dy, : W - dx] |= d
        ds = d & (state_of[a] != state_of[b2])
        dif_s[: H - dy, : W - dx] |= ds
    dif_s = ndimage.binary_dilation(dif_s, iterations=1)
    seam = (dif_c | dif_s) & inside
    # light falls away 12% into each seam: a soft edge, never an outline
    dist = ndimage.distance_transform_edt(~dif_s)
    vol = 0.80 + 0.20 * np.clip(dist / 10, 0, 1)
    img = img * vol[..., None]
    if lamp:  # transmitted light: lamp offset up-left, gentle falloff
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.hypot(xx - W * 0.38, yy - H * 0.36) / (W * 0.75)
        img = img * (1.06 - 0.38 * np.clip(r, 0, 1) ** 1.4)[..., None]
    miss = missing[L] & inside
    img[miss] = 0
    img[miss & hatch((H, W), 7, 1.1)] = 0.22
    sup = suppressed[L] & inside
    img[sup] = 0
    img[sup & (hatch((H, W), 6, 1.1) | hatch((H, W), 6, 1.1, -45))] = 0.45
    uns = unstable[L] & inside & ~miss & ~sup
    img[uns & hatch((H, W), 4, 1.4, -45)] *= 0.35
    # county seams are a 14% dip in light, never a line; state seams are true absences of light
    img[dif_c & ~dif_s & inside] *= 0.86
    img[dif_s & inside] = 0
    img[~inside] = 0
    if glow:
        bloom = ndimage.gaussian_filter(img, (24, 24, 0)) * 0.22
        img = 1 - (1 - img) * (1 - bloom)
    return np.clip(img, 0, 1)

def save(img, name):
    Image.fromarray((img * 255).astype(np.uint8)).save(OUT / name)
    print("wrote", name, img.shape)

# ---------- Concept A: the Tissue ----------
v, lo, hi, sup, present = values("GHLTH", "CrdPrv")
missing = ~present
ciw = hi - lo
unstable = (ciw >= np.nanpercentile(ciw, 95)) & ~np.isnan(v)  # sketch rule only (DR-5 sets the real one)
state_ids = {s: k for k, s in enumerate(sorted(set(states)))}
state_of = np.array([state_ids[s] for s in states])
cols = ramp(quant(v), RAW_STOPS)

summary = dict(counties=N, adults=int(adults.sum()),
               ky_pa_adults=int(adults[np.isin(states, ["KY", "PA"])].sum()),
               ghlth_present=int(present.sum()), ghlth_suppressed=int(sup.sum()),
               ghlth_unstable_sketch=int(unstable.sum()),
               raw_stops=RAW_STOPS, smooth_stops=["#%02X%02X%02X" % tuple((np.clip(s, 0, 1) * 255).round().astype(int)) for s in SMOOTH_STOPS])

R_D = 640
lab_eq_d, _, _ = solve(np.ones(N), R_D)
lab_people = diffusion_warp(lab_eq_d, adults)
save(shade(lab_eq_d, ramp(quant(v), RAW_STOPS), missing, sup, unstable, state_of), 'tissue-places-r640.png')
img = shade(lab_people, cols, missing, sup, unstable, state_of)
save(img, "tissue-people-r640.png")

R_M = 520
lab_m = diffusion_warp(solve(np.ones(N), R_M)[0], adults)
save(shade(lab_m, cols, missing, sup, unstable, state_of), "tissue-people-r520.png")

vA, loA, hiA, supA, presA = values("GHLTH", "AgeAdjPrv")
lab_places, _, _ = solve(np.ones(N), 400)
colsA = ramp(quant(vA), RAW_STOPS)
unsA = ((hiA - loA) >= np.nanpercentile(hiA - loA, 95)) & ~np.isnan(vA)
save(shade(lab_places, colsA, ~presA, supA, unsA, state_of), "tissue-places-r400.png")

# smoothed colourway (sketch: shrink toward the state mean by CI width; DR-6 defines the real EB)
var = (ciw / 3.92) ** 2
vs = v.copy()
for s in set(states):
    m = (states == s) & ~np.isnan(v)
    if m.sum() < 2: continue
    mu = np.average(v[m], weights=adults[m]); tau2 = max(np.var(v[m]) - np.mean(var[m]), 0.25)
    B = var[m] / (var[m] + tau2); vs[m] = B * mu + (1 - B) * v[m]
qs = quant(vs)
save(shade(lab_people, ramp(qs, SMOOTH_STOPS), missing, sup, unstable, state_of), "tissue-people-smoothed-r640.png")
summary["sketch_shrink_max_pp"] = float(np.nanmax(np.abs(vs - v)))

# ---------- Concept B: the Thread (Hilbert order, path clipped to a disc) ----------
def hilbert_d(n, x, y):
    d = 0; s = n // 2
    while s > 0:
        rx = 1 if (x & s) > 0 else 0; ry = 1 if (y & s) > 0 else 0
        d += s * s * ((3 * rx) ^ ry)
        if ry == 0:
            if rx == 1: x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        s //= 2
    return d

def hilbert_xy(n, d):
    x = y = 0; s = 1; t = d
    while s < n:
        rx = 1 & (t // 2); ry = 1 & (t ^ rx)
        if ry == 0:
            if rx == 1: x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        x += s * rx; y += s * ry; t //= 4; s *= 2
    return x, y

n = 128
gpos = ((unit + 1) / 2 * (n - 1)).astype(int)
order = np.argsort([hilbert_d(n, int(a), int(b)) for a, b in gpos])
cells = [hilbert_xy(n, d) for d in range(n * n)]
cells = [(x, y) for x, y in cells if (x - n / 2 + 0.5) ** 2 + (y - n / 2 + 0.5) ** 2 <= (n / 2) ** 2]
cum = np.cumsum(adults[order]) / adults.sum() * len(cells)
owner = np.searchsorted(cum, np.arange(len(cells)) + 0.5)
S = 9; Wt = n * S
th = np.zeros((Wt, Wt, 3))
for k in range(len(cells) - 1):
    (x0, y0), (x1, y1) = cells[k], cells[k + 1]
    if abs(x0 - x1) + abs(y0 - y1) != 1: continue
    i = order[min(owner[k], N - 1)]
    c = np.zeros(3) if missing[i] else cols[i]
    xa, xb = sorted((x0 * S + S // 2, x1 * S + S // 2)); ya, yb = sorted((y0 * S + S // 2, y1 * S + S // 2))
    th[ya - 2: yb + 3, xa - 2: xb + 3] = c
th = 1 - (1 - th) * (1 - ndimage.gaussian_filter(th, (10, 10, 0)) * 0.25)
save(np.clip(th, 0, 1), "thread-people.png")

# ---------- Concept C: the plan's settling rings (counties as points in radial bands) ----------
Rr = 560; img = np.zeros((2 * Rr, 2 * Rr, 3))
q = quant(v); ok = ~np.isnan(q)
band = np.where(ok, np.minimum((q * 7).astype(int), 6), 7)
for i in range(N):
    r = Rr * (0.28 + 0.09 * band[i] + RNG.uniform(0, 0.05)); a = RNG.uniform(0, 2 * np.pi)
    x = int(Rr + r * math.cos(a)); y = int(Rr + r * math.sin(a))
    rad = max(1, int(1 + 5 * math.sqrt(adults[i] / adults.max())))
    if 0 <= x < 2 * Rr and 0 <= y < 2 * Rr:
        c = np.array([0.25, 0.25, 0.25]) if not ok[i] else cols[i]
        img[max(0, y - rad): y + rad, max(0, x - rad): x + rad] = c
save(np.clip(img, 0, 1), "rings-plan.png")

json.dump(summary, open(OUT / "sketch_summary.json", "w"), indent=1)
print(json.dumps(summary, indent=1))
