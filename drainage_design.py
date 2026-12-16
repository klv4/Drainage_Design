"""
drainage_design.py
===================
Storm water drainage pipe design (Rational Method + Manning's equation, pipe flowing full).
This follows the SMath worksheet "Universal One Acre Plot - Storm Water Drainage Design":

    Q    = C * I * A / 360              (A in hectares, I in mm/h, Q in m3/s)
    Ap   = pi * D^2 / 4                 (area provided)
    R    = D / 4                        (hydraulic radius, full pipe)
    V    = (1/n) * R^(2/3) * S^(1/2)    (Manning, S as a fraction)
    Areq = Q / V                        (flow area required)
    UR   = Areq / Ap                    (utilisation ratio, must not exceed the limit)
    V must lie between the minimum and maximum velocity limits.

Each pipe line is checked on its own (its own area of influence, as in the worksheet).
"""

import math
import re
from dataclasses import dataclass

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches

from calc_sheet import CalcSheet

STD_DIAMETERS = [100, 150, 200, 225, 250, 300, 375, 450, 525, 600, 750, 900, 1050, 1200]
V_MIN_DEFAULT = 0.45
V_MAX_DEFAULT = 2.5
UR_MAX_DEFAULT = 1.0


@dataclass
class PipeInput:
    name: str = "Storm line 1"
    area_m2: float = 1970.0          # area of influence
    intensity: float = 130.0         # rainfall intensity, mm/h
    C: float = 0.9                   # runoff coefficient
    n: float = 0.013                 # Manning's roughness
    dia_mm: float = 300.0            # internal diameter
    slope_pct: float = 0.5           # gradient in per cent
    v_min: float = V_MIN_DEFAULT
    v_max: float = V_MAX_DEFAULT
    ur_max: float = UR_MAX_DEFAULT


def _full_pipe(dia_mm, n, slope_pct):
    D = dia_mm / 1000.0
    S = slope_pct / 100.0
    Ap = math.pi * D * D / 4.0
    R = D / 4.0
    V = (1.0 / n) * R ** (2.0 / 3.0) * math.sqrt(S)
    return D, S, Ap, R, V


def design_pipe(inp: PipeInput) -> dict:
    if inp.area_m2 <= 0 or inp.intensity <= 0 or inp.C <= 0:
        raise ValueError("area, rainfall intensity and runoff coefficient must be greater than zero")
    if inp.n <= 0 or inp.dia_mm <= 0 or inp.slope_pct <= 0:
        raise ValueError("Manning's n, diameter and gradient must be greater than zero")
    A_ha = inp.area_m2 / 10000.0
    Q = inp.C * inp.intensity * A_ha / 360.0
    D, S, Ap, R, V = _full_pipe(inp.dia_mm, inp.n, inp.slope_pct)
    Qcap = V * Ap
    A_req = Q / V
    UR = A_req / Ap
    v_ok = inp.v_min <= V <= inp.v_max
    ur_ok = UR <= inp.ur_max
    warnings = []
    if V < inp.v_min:
        warnings.append(f"Velocity {V:.2f} m/s is below the minimum {inp.v_min:g} m/s — silting is likely. "
                        f"Use a steeper gradient or a smaller pipe.")
    if V > inp.v_max:
        warnings.append(f"Velocity {V:.2f} m/s is above the maximum {inp.v_max:g} m/s — scour is likely. "
                        f"Use a flatter gradient or a rougher/larger pipe.")
    if not ur_ok:
        warnings.append(f"Utilisation ratio {UR:.3f} exceeds the limit {inp.ur_max:g} — the pipe is too small "
                        f"for this flow.")

    # all standard sizes at this gradient / roughness
    table = []
    for d in STD_DIAMETERS:
        D2, S2, Ap2, R2, V2 = _full_pipe(d, inp.n, inp.slope_pct)
        ur2 = (Q / V2) / Ap2
        ok2 = (ur2 <= inp.ur_max) and (inp.v_min <= V2 <= inp.v_max)
        table.append(dict(dia=d, V=V2, Qcap=V2 * Ap2, UR=ur2, ok=ok2))
    passing = [t["dia"] for t in table if t["ok"]]
    suggest = passing[0] if passing else None

    # gradient range that keeps the velocity between its limits for this pipe
    Rt = R ** (2.0 / 3.0)
    s_min = (inp.v_min * inp.n / Rt) ** 2 * 100.0
    s_max = (inp.v_max * inp.n / Rt) ** 2 * 100.0
    return dict(A_ha=A_ha, Q=Q, D=D, S=S, Ap=Ap, R=R, V=V, Qcap=Qcap, A_req=A_req, UR=UR, v_ok=v_ok,
                ur_ok=ur_ok, ok=v_ok and ur_ok, warnings=warnings, table=table, suggest=suggest,
                s_min=s_min, s_max=s_max, one_in=100.0 / inp.slope_pct)


# =============================================================================== sketches
def sk_pipe_section(ax, inp: PipeInput, R: dict):
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-1.9, 1.9)
    ax.set_ylim(-2.35, 1.45)
    cy = 0.35
    ax.add_patch(patches.Circle((0, cy), 1.0, facecolor="#cfe3f5", edgecolor="#1F4E78", lw=2.2))
    ax.add_patch(patches.Circle((0, cy), 1.0 + 0.09, facecolor="none", edgecolor="#555555", lw=0.8))
    ax.annotate("", xy=(-1.0, cy), xytext=(1.0, cy), arrowprops=dict(arrowstyle="<->", lw=1.0, color="#333333"))
    ax.text(0, cy + 0.08, f"D = {inp.dia_mm:g} mm", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax.text(0, -1.0, f"Ap = {R['Ap']:.4f} m²", ha="center", va="center", fontsize=6.8)
    ax.text(0, -1.3, f"R = D/4 = {R['R']:.4f} m", ha="center", va="center", fontsize=6.8)
    ax.text(0, -2.0, "PIPE SECTION (FLOWING FULL)", ha="center", va="center", fontsize=6.3, fontweight="bold")


def sk_pipe_profile(ax, inp: PipeInput, R: dict):
    ax.axis("off")
    ax.set_xlim(0, 10)
    ax.set_ylim(-2.2, 3.6)
    drop = 1.6
    ax.plot([0.8, 9.2], [2.2, 2.2 - drop], color="#1F4E78", lw=5.5, solid_capstyle="butt")
    ax.plot([0.8, 9.2], [2.2 - 0.22, 2.2 - drop - 0.22], color="#1F4E78", lw=0.8)
    ax.plot([0.8, 9.2], [2.2 - drop - 0.22] * 2, color="#777777", lw=0.8, ls="--")
    ax.plot([0.8, 0.8], [-1.0, 2.55], color="#999999", lw=0.5)
    ax.annotate("", xy=(8.2, 1.2), xytext=(5.2, 1.7), arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#2d6da3"))
    ax.text(6.4, 2.35, "FLOW", fontsize=6.8, color="#2d6da3", fontweight="bold", ha="center")
    ax.text(5.0, -0.55, f"Gradient S = {inp.slope_pct:g} %   (1 in {R['one_in']:.0f})", ha="center", fontsize=7.2,
            fontweight="bold")
    ax.text(5.0, -1.0, f"V = {R['V']:.2f} m/s   ·   Q = {R['Q']:.4f} m³/s", ha="center", fontsize=6.9)
    ax.text(5.0, -1.8, "PIPE PROFILE", ha="center", fontsize=6.3, fontweight="bold")


# =============================================================================== PDF
def drainage_pdf_filename(project_title: str, site: str) -> str:
    base = " ".join(x for x in ["Drainage design", (project_title or "").strip() or (site or "").strip()] if x)
    return re.sub(r'[\\/:*?"<>|]', "-", base) + ".pdf"


def _ok(flag: bool) -> str:
    return "OK" if flag else "NOT OK"


def drainage_pdf(info, pipes, results, filename: str, site: str = "") -> str:
    """pipes: list of PipeInput; results: list of design_pipe() dicts (same order)."""
    S = CalcSheet(info)
    S.title(("STORM WATER DRAINAGE DESIGN" + (f" — {site.strip().upper()}" if site.strip() else "")))
    S.line("Pipe sizes are checked flowing full using the Rational Method for the design flow and Manning's "
           "equation for the pipe velocity and capacity. Each pipe line is checked for its own area of influence.",
           fs=7.4, indent=0.0)

    for k, (p, R) in enumerate(zip(pipes, results), 1):
        S.section_title(f"PIPE {k}: {p.name.strip().upper() or 'PIPE LINE'}")
        S.figure_row([(lambda ax, p=p, R=R: sk_pipe_section(ax, p, R), 1.95),
                      (lambda ax, p=p, R=R: sk_pipe_profile(ax, p, R), 3.4)], 1.5)

        S.heading("Design data:")
        S.line(f"Area of influence, A = {p.area_m2:g} m² = {R['A_ha']:.4f} ha", indent=0.04)
        S.line(f"Rainfall intensity, I = {p.intensity:g} mm/h;   runoff coefficient, C = {p.C:g}", indent=0.04)
        S.line(f"Pipe diameter, D = {p.dia_mm:g} mm;   Manning's n = {p.n:g};   gradient, S = {p.slope_pct:g} % "
               f"(1 in {R['one_in']:.0f})", indent=0.04)
        S.gap(0.4)

        S.heading("Design flow, Q = C I A / 360", ref="Rational Method\n(A in ha, I in mm/h)")
        S.line(f"Q = {p.C:g} × {p.intensity:g} × {R['A_ha']:.4f} / 360 = {R['Q']:.4f} m³/s", indent=0.04,
               out=f"Q = {R['Q']:.4f} m³/s")
        S.gap(0.4)

        S.heading("Pipe flowing full:")
        S.line(f"Area provided, Ap = π D² / 4 = π × {R['D']:.3f}² / 4 = {R['Ap']:.4f} m²", indent=0.04,
               out=f"Ap = {R['Ap']:.4f} m²")
        S.line(f"Hydraulic radius, R = D / 4 = {R['D']:.3f} / 4 = {R['R']:.4f} m", indent=0.04,
               out=f"R = {R['R']:.4f} m")
        S.line(f"Velocity, V = (1/n) R^(2/3) S^(1/2) = (1/{p.n:g}) × {R['R']:.4f}^(2/3) × {R['S']:.5f}^(1/2) "
               f"= {R['V']:.2f} m/s", indent=0.04, ref="Manning's equation", out=f"V = {R['V']:.2f} m/s")
        S.line(f"Pipe capacity, Qcap = V × Ap = {R['V']:.2f} × {R['Ap']:.4f} = {R['Qcap']:.4f} m³/s", indent=0.04,
               out=f"Qcap = {R['Qcap']:.4f} m³/s")
        S.gap(0.4)

        S.heading("Checks:")
        S.line(f"Required flow area, Areq = Q / V = {R['Q']:.4f} / {R['V']:.2f} = {R['A_req']:.4f} m²", indent=0.04,
               out=f"Areq = {R['A_req']:.4f} m²")
        S.line(f"Utilisation ratio, UR = Areq / Ap = {R['A_req']:.4f} / {R['Ap']:.4f} = {R['UR']:.3f}   "
               f"({'≤' if R['ur_ok'] else '>'} {p.ur_max:g})", indent=0.04, bold=True,
               out=f"UR = {R['UR']:.3f}   {_ok(R['ur_ok'])}", color='black' if R['ur_ok'] else '#8B1E2E')
        S.line(f"Velocity limits: {p.v_min:g} m/s ≤ V = {R['V']:.2f} m/s ≤ {p.v_max:g} m/s", indent=0.04, bold=True,
               out=f"V   {_ok(R['v_ok'])}", color='black' if R['v_ok'] else '#8B1E2E')
        S.line(f"Gradient range that keeps V within the limits for this pipe: {R['s_min']:.2f} % to "
               f"{R['s_max']:.2f} %", indent=0.04, fs=7.2)
        if R["ok"]:
            S.line("Pipe is adequate for the design flow.", bold=True, indent=0.04, out="ADEQUATE")
        else:
            for w in R["warnings"]:
                S.line("⚠ " + w, color='#8B1E2E', fs=7.4, indent=0.04)
            if R["suggest"]:
                S.line(f"Smallest standard diameter that passes at this gradient: {R['suggest']} mm", indent=0.04,
                       fs=7.4)
        S.gap(0.8)

    S.section_title("SUMMARY OF PIPE LINES")
    rows = []
    for k, (p, R) in enumerate(zip(pipes, results), 1):
        rows.append([f"{k}. {p.name.strip() or 'Pipe line'}", f"{p.area_m2:g}", f"{R['Q']:.4f}", f"{p.dia_mm:g}",
                     f"{p.slope_pct:g}", f"{R['V']:.2f}", f"{R['UR']:.3f}", _ok(R['ok'])])
    S.table(["Pipe line", "Area (m²)", "Q (m³/s)", "D (mm)", "S (%)", "V (m/s)", "UR", "Result"], rows,
            [0.28, 0.10, 0.11, 0.09, 0.08, 0.10, 0.09, 0.15])
    meta = {"Title": filename.rsplit("/", 1)[-1].rsplit(".", 1)[0], "Author": info.designer or info.firm_name}
    return S.save(filename, meta)
