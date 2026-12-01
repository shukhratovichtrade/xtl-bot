"""Gann hisob-kitobi: 5 ta resistance va 5 ta support (kasrli doimiylar boʻyicha)."""
import math
import re

# (doimiy, kasr, burchak) — 1.000 = 360°
CONSTANTS = [(0.125, "1/8", 45), (0.25, "1/4", 90), (0.375, "3/8", 135),
             (0.5, "1/2", 180), (0.625, "5/8", 225)]
SCALES = ("auto", "1", "100", "10000")


def parse_price(text):
    """'1,0850' yoki '1.0850' -> ('1.0850', 1.085). Notoʻgʻri boʻlsa None."""
    t = text.strip().replace(" ", "").replace(",", ".")
    if not re.fullmatch(r"\d*\.?\d+", t):
        return None
    value = float(t)
    return (t, value) if value > 0 else None


def pick_scale(price, scale="auto"):
    if scale == "auto":
        return 10000 if price < 10 else 1
    return int(scale)


def decimals(text, k):
    d = len(text.split(".")[1]) if "." in text else 0
    return min(max(d, 5 if k == 10000 else 3 if k == 100 else 2), 8)


def compute(price, k):
    """R(n) = (sqrt(P*k) + f)^2 / k ;  S(n) = (sqrt(P*k) - f)^2 / k"""
    root = math.sqrt(price * k)
    res, sup = [], []
    for f, _, _ in CONSTANTS:
        res.append((root + f) ** 2 / k)
        r = root - f
        sup.append(r ** 2 / k if r > 0 else 0.0)
    return res, sup
