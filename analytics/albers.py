"""Albers equal-area conic positions for the 50 states and DC with Alaska and Hawaii as stated insets (seed geometry only)."""
from __future__ import annotations

import numpy as np


def _albers(lon, lat, lon0, lat0, p1, p2):
    lon, lat = np.radians(lon), np.radians(lat)
    lon0, lat0, p1, p2 = map(np.radians, (lon0, lat0, p1, p2))
    n = (np.sin(p1) + np.sin(p2)) / 2
    C = np.cos(p1) ** 2 + 2 * n * np.sin(p1)
    rho = lambda la: np.sqrt(C - 2 * n * np.sin(la)) / n  # noqa: E731
    th = n * (lon - lon0)
    return np.stack([rho(lat) * np.sin(th), rho(lat0) - rho(lat) * np.cos(th)], 1)


def positions(lon, lat, state):
    lon, lat, state = np.asarray(lon, float), np.asarray(lat, float), np.asarray(state)
    xy = _albers(lon, lat, -96, 37.5, 29.5, 45.5)
    ak, hi = state == "AK", state == "HI"
    la = np.where(lon[ak] > 0, lon[ak] - 360, lon[ak])
    a = _albers(la, lat[ak], -154, 50, 55, 65) * 0.35 + np.array([-0.33, -0.43])
    h = _albers(lon[hi], lat[hi], -157, 13, 8, 18) + np.array([-0.17, -0.45])
    xy[ak], xy[hi] = a, h
    return xy
