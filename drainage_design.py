"""
drainage_design.py
===================
Storm water drainage pipe design exactly as in the Unity Homes SMath worksheet
("STORM WATER DRAINAGE DESIGN"):

    Qdes  = 1/360 * C * I * A/10000 * 1 m/s         (A in m2, I in mm/h, Qdes in m3/s)
    Aprov = pi * D^2 / 4                             (provided area of flow)
    P     = pi * D                                   (wetted perimeter, pipe full)
    Rh    = Aprov / P                                (hydraulic radius)
    V     = 1/n * (Rh / 1 m)^(2/3) * (S/100)^0.5 * 1 m/s      (Manning, S in %)
    Ades  = Qdes / V                                 (design area of flow)
    Water in pipe = Ades / Aprov * 100 %
    Velocity checks passed        when  Vmin < V < Vmax
    Sufficient Flow capacity      when  Ades / Aprov <= 1

The three drop-down lists are the ones in the worksheet.
"""

import math
from dataclasses import dataclass

# ---- the worksheet's drop-down lists (name, value) ----
SURFACES = [("Asphalt/Concrete Pavements", 0.9), ("Brick/Block Pavements", 0.8), ("Roofs", 1.0), ("Lawns", 0.4)]
MATERIALS = [("Concrete", 0.013), ("Cast-Iron", 0.012), ("PVC", 0.010)]
DIAMETERS = [50, 75, 100, 150, 200, 250, 300, 350, 400, 450, 500]       # mm, shown as "150mm"

V_MIN_DEFAULT = 0.45
V_MAX_DEFAULT = 2.5

SURFACE_NAMES = [s[0] for s in SURFACES]
MATERIAL_NAMES = [m[0] for m in MATERIALS]
DIAMETER_NAMES = [f"{d}mm" for d in DIAMETERS]

V_PASS, V_FAIL = "Velocity checks passed", "Velocity checks failed"
A_PASS, A_FAIL = "Sufficient Flow capacity", "Insufficient Flow capacity"


@dataclass
class Pipe:
    name: str = "Storm Drain 1"
    area_m2: float = 1450.0          # area of influence, A
    intensity: float = 130.0         # rainfall intensity, I (mm/h)
    surface: str = "Roofs"
    material: str = "Concrete"
    diameter: str = "300mm"
    slope_pct: float = 0.50          # S (%)
    v_min: float = V_MIN_DEFAULT
    v_max: float = V_MAX_DEFAULT


def runoff_coefficient(surface: str) -> float:
    return dict(SURFACES)[surface]


def manning_n(material: str) -> float:
    return dict(MATERIALS)[material]


def diameter_mm(label: str) -> float:
    return float(label.lower().replace("mm", "").strip())


def design(p: Pipe) -> dict:
    if p.area_m2 <= 0 or p.intensity <= 0:
        raise ValueError("area of influence and rainfall intensity must be greater than zero")
    if p.slope_pct <= 0:
        raise ValueError("the slope must be greater than zero")
    C = runoff_coefficient(p.surface)
    n = manning_n(p.material)
    D = diameter_mm(p.diameter) / 1000.0
    Q = (1.0 / 360.0) * C * p.intensity * (p.area_m2 / 10000.0)
    A_prov = math.pi * D ** 2 / 4.0
    P = math.pi * D
    Rh = A_prov / P
    V = (1.0 / n) * Rh ** (2.0 / 3.0) * (p.slope_pct / 100.0) ** 0.5
    A_des = Q / V
    UR = A_des / A_prov
    v_ok = p.v_min < V < p.v_max
    a_ok = UR <= 1.0
    return dict(C=C, n=n, D=D, Q=Q, A_prov=A_prov, P=P, Rh=Rh, V=V, A_des=A_des, UR=UR, water_pct=UR * 100.0,
                v_ok=v_ok, a_ok=a_ok, v_status=V_PASS if v_ok else V_FAIL, a_status=A_PASS if a_ok else A_FAIL)


def fmt(x: float, dp: int = 4) -> str:
    """Number as SMath shows it: rounded, trailing zeros dropped (0.0750 -> 0.075, 1.0 -> 1)."""
    s = f"{x:.{dp}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s
