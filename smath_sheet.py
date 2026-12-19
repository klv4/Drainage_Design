"""
smath_sheet.py
===============
Writes the drainage calculation as a PDF that looks like the sheet printed from SMath Studio:
A4 page, title block (Project / Project number / Part of structure / Sheet number / Calculation by /
Checked by / Dates), Reference | Calculation | Output columns, red pipe heading, yellow label chips,
grey drop-down boxes, typeset equations with blue units, red status messages with orange arrows.

One pipe line per page ("Sheet number: 1 of 2").  All positions are in points measured from the TOP-LEFT
of the page, copied from the SMath print.
"""

import os

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from drainage_design import fmt

HERE = os.path.dirname(os.path.abspath(__file__))
PW, PH = 595.32, 841.92

# ------------------------------------------------------------------ colours (taken from the SMath print)
BLACK = (0, 0, 0)
BLUE = (0, 0, 1)                         # units
RED = (1, 0, 0)                          # pipe heading
STR_RED = (0xA3 / 255, 0x15 / 255, 0x15 / 255)   # "Velocity checks passed" strings
ORANGE = (1, 0x99 / 255, 0)              # => arrows
CHIP_FILL = (1, 1, 0xE1 / 255)           # label chips
DD_BORDER = (0.235, 0.235, 0.235)        # drop-down box border
CHEVRON = (0.314, 0.314, 0.314)          # drop-down chevron
SPIN_BORDER = (0.125, 0.125, 0.184)      # number box border
GREY = (0.663, 0.663, 0.663)

# ------------------------------------------------------------------ fonts
_ARIAL, _ARIAL_B = "Helvetica", "Helvetica-Bold"
_COUR, _COUR_I, _COUR_B = "Courier", "Courier-Oblique", "Courier-Bold"
_TIMES_B = "Times-Bold"
_SLAB, _MONO_B = "Times-Roman", "Courier-Bold"        # replaced below when the font files are present
_REG = False


def _register():
    global _SLAB, _MONO_B, _REG
    if _REG:
        return
    _REG = True
    fd = os.path.join(HERE, "fonts")
    for name, fn in (("UH-Slab", "Arvo-Regular.ttf"), ("UH-MonoB", "DejaVuSansMono-Bold.ttf")):
        try:
            pdfmetrics.registerFont(TTFont(name, os.path.join(fd, fn)))
        except Exception:
            pass
    if "UH-Slab" in pdfmetrics.getRegisteredFontNames():
        _SLAB = "UH-Slab"
    if "UH-MonoB" in pdfmetrics.getRegisteredFontNames():
        _MONO_B = "UH-MonoB"


CH, CHS = 5.76, 4.62          # Courier New character cell at 9.6 pt and at 7.7 pt
SZ, SZS, SZC = 9.6, 7.7, 8.6


def sw(s, font, size):
    return pdfmetrics.stringWidth(s, font, size)


# ------------------------------------------------------------------ drawing surface (top-left coordinates)
class Pg:
    def __init__(self, c):
        self.c = c

    def Y(self, y):
        return PH - y

    def color(self, rgb, fill=True):
        (self.c.setFillColorRGB if fill else self.c.setStrokeColorRGB)(*rgb)

    def line(self, x1, y1, x2, y2, w=0.72, rgb=BLACK):
        self.color(rgb, False)
        self.c.setLineWidth(w)
        self.c.line(x1, self.Y(y1), x2, self.Y(y2))

    def rect(self, x, y, w, h, fill=None, stroke=None, lw=0.72):
        if fill:
            self.color(fill)
        if stroke:
            self.color(stroke, False)
            self.c.setLineWidth(lw)
        self.c.rect(x, self.Y(y + h), w, h, stroke=1 if stroke else 0, fill=1 if fill else 0)

    def rrect(self, x, y, w, h, r, fill=None, stroke=None, lw=0.72):
        if fill:
            self.color(fill)
        if stroke:
            self.color(stroke, False)
            self.c.setLineWidth(lw)
        self.c.roundRect(x, self.Y(y + h), w, h, r, stroke=1 if stroke else 0, fill=1 if fill else 0)

    def text(self, x, base, s, font, size, rgb=BLACK):
        self.color(rgb)
        self.c.setFont(font, size)
        self.c.drawString(x, self.Y(base), s)

    def ctext(self, xc, base, s, font, size, rgb=BLACK):
        self.text(xc - sw(s, font, size) / 2.0, base, s, font, size, rgb)

    def poly(self, pts, w, rgb, join=1, cap=1):
        self.color(rgb, False)
        self.c.setLineWidth(w)
        self.c.setLineJoin(join)
        self.c.setLineCap(cap)
        p = self.c.beginPath()
        p.moveTo(pts[0][0], self.Y(pts[0][1]))
        for x, y in pts[1:]:
            p.lineTo(x, self.Y(y))
        self.c.drawPath(p, stroke=1, fill=0)

    def curve(self, x0, y0, x1, y1, x2, y2, w, rgb):
        """Quadratic-looking arc from (x0,y0) through bulge (x1,y1) to (x2,y2) (cubic with shared handles)."""
        self.color(rgb, False)
        self.c.setLineWidth(w)
        p = self.c.beginPath()
        p.moveTo(x0, self.Y(y0))
        p.curveTo(x1, self.Y(y0 + (y1 - y0) * 0.55), x1, self.Y(y2 - (y2 - y1) * 0.55), x2, self.Y(y2))
        self.c.drawPath(p, stroke=1, fill=0)


# ------------------------------------------------------------------ typeset items
class Item:
    kind = ""

    def w(self):
        raise NotImplementedError

    def draw(self, pg, x, base):
        raise NotImplementedError

    has_sub = False
    ends_sub = False


class Tx(Item):
    kind = "tx"

    def __init__(self, s, font=_COUR, size=SZ, rgb=BLACK):
        self.s, self.font, self.size, self.rgb = s, font, size, rgb

    def w(self):
        return sw(self.s, self.font, self.size)

    def draw(self, pg, x, base):
        pg.text(x, base, self.s, self.font, self.size, self.rgb)


class Var(Item):
    kind = "var"

    def __init__(self, letter, sub=None):
        self.l, self.sub = letter, sub
        self.has_sub = bool(sub)
        self.ends_sub = bool(sub)

    def w(self):
        return CH - 0.1 + CHS * len(self.sub) if self.sub else CH

    def draw(self, pg, x, base):
        pg.text(x, base, self.l, _COUR_I, SZ)
        if self.sub:
            pg.text(x + CH - 0.1, base + 4.3, self.sub, _COUR_I, SZS)


class Num(Item):
    kind = "num"

    def __init__(self, s):
        self.s = s

    def w(self):
        return CH * len(self.s)

    def draw(self, pg, x, base):
        pg.text(x, base, self.s, _COUR, SZ)


class Pi(Item):
    kind = "pi"

    def w(self):
        return 5.8

    def draw(self, pg, x, base):
        pg.text(x, base, "\u03c0" if _MONO_B == "UH-MonoB" else "p", _MONO_B, SZ)


class Unit(Item):
    kind = "unit"

    def __init__(self, s, sup=None):
        self.s, self.sup = s, sup

    def w(self):
        return CH * len(self.s) + (1.4 + CH if self.sup else 0)

    def draw(self, pg, x, base):
        pg.text(x, base, self.s, _COUR, SZ, BLUE)
        if self.sup:
            pg.text(x + CH * len(self.s) + 1.4, base - 6.6, self.sup, _COUR, SZ)


class Dot(Item):
    kind = "dot"

    def w(self):
        return 1.2

    def draw(self, pg, x, base):
        pg.rect(x, base - 3.5, 1.2, 1.2, fill=BLACK)


class Eq(Item):
    kind = "eq"

    def w(self):
        return 6.8

    def draw(self, pg, x, base):
        pg.rect(x, base - 4.2, 6.8, 0.9, fill=BLACK)
        pg.rect(x, base - 2.5, 6.8, 0.9, fill=BLACK)


class Assign(Item):
    kind = "assign"

    def w(self):
        return 8.1

    def draw(self, pg, x, base):
        pg.rect(x, base - 4.7, 1.1, 1.1, fill=BLACK)
        pg.rect(x, base - 2.3, 1.1, 1.1, fill=BLACK)
        pg.rect(x + 2.5, base - 4.3, 5.6, 0.9, fill=BLACK)
        pg.rect(x + 2.5, base - 2.4, 5.6, 0.9, fill=BLACK)


class SupNum(Item):
    kind = "supnum"

    def __init__(self, s, raise_=6.6):
        self.s, self.raise_ = s, raise_

    def w(self):
        return CH * len(self.s)

    def draw(self, pg, x, base):
        pg.text(x, base - self.raise_, self.s, _COUR, SZ)


def _seq_w(items):
    x = 0.0
    prev = None
    for it in items:
        if prev is not None:
            x += gap(prev, it)
        x += it.w()
        prev = it
    return x


def _seq_draw(pg, items, x, base):
    prev = None
    for it in items:
        if prev is not None:
            x += gap(prev, it)
        it.draw(pg, x, base)
        x += it.w()
        prev = it
    return x


class Frac(Item):
    kind = "frac"

    def __init__(self, num, den, unit=False):
        self.num, self.den, self.unit = num, den, unit
        self.has_sub = any(i.has_sub for i in num)

    def _wmax(self):
        return max(_seq_w(self.num), _seq_w(self.den))

    def w(self):
        extra = 0.0
        for part in (self.num, self.den):
            if _seq_w(part) >= self._wmax() - 0.01 and part and part[-1].kind == 'var':
                extra = 1.56
        return self._wmax() + 0.7 + extra

    def draw(self, pg, x, base):
        wm = self._wmax()
        nw, dw = _seq_w(self.num), _seq_w(self.den)
        nb = base - (10.2 if self.has_sub else 5.7)
        _seq_draw(pg, self.num, x + 0.6 + (wm - nw) / 2.0, nb)
        _seq_draw(pg, self.den, x + 0.6 + (wm - dw) / 2.0, base + 6.5)
        pg.line(x, base - 2.45, x + self.w(), base - 2.45, 0.72, BLACK)


def UnitFrac(num, den, sup=None):
    return Frac([Unit(num, sup)], [Unit(den)], unit=True)


class SupFrac(Item):
    kind = "supfrac"

    def __init__(self, num, den):
        self.f = Frac([Num(num)], [Num(den)])

    def w(self):
        return self.f.w()

    def draw(self, pg, x, base):
        self.f.draw(pg, x, base - 23.9)


class Paren(Item):
    kind = "paren"

    def __init__(self, inner, top, bot):
        self.inner, self.top, self.bot = inner, top, bot
        self.has_sub = False

    def w(self):
        return 1.4 + 2.9 + self.inner.w() + 2.8 + 1.5

    def draw(self, pg, x, base):
        t, b = base + self.top, base + self.bot
        m = (t + b) / 2.0
        # left parenthesis
        pg.curve(x + 1.4, t, x - 0.3, m, x + 1.4, b, 0.72, BLACK)
        self.inner.draw(pg, x + 1.4 + 2.9, base)
        xr = x + 1.4 + 2.9 + self.inner.w() + 2.8
        pg.curve(xr, t, xr + 1.8, m, xr, b, 0.72, BLACK)


def gap(prev, cur):
    pk, ck = prev.kind, cur.kind
    if ck == "eq":
        return 2.5 if (pk == "unit" and prev.s == "%") else (4.0 if pk == "frac" else 4.1)
    if ck == "assign":
        return 4.1
    if ck == "dot":
        return 2.6 if pk == "pi" else (2.7 if pk in ("supnum",) else 3.9)
    if pk in ("eq", "assign"):
        base = 2.4 if pk == "eq" else 2.3
        return base + (0.8 if ck in ("frac", "paren") else 0)
    if pk == "dot":
        return 2.55 + (0.7 if ck in ("frac", "paren") else 0)
    if ck == "unit":
        return 3.2
    if ck == "frac" and cur.unit:
        return 3.9
    if ck == "supnum":
        return 1.4 if pk == "unit" else (2.9 if pk == "var" else 2.8)
    if ck == "supfrac":
        return 3.6
    return 0.0


def math_row(pg, items, x, base):
    return _seq_draw(pg, items, x, base)


# ------------------------------------------------------------------ widgets
def chip(pg, x, text_base, s):
    tw = sw(s, _COUR, SZC)
    pg.rrect(x, text_base - 8.6, tw + 7.7, 13.7, 2.6, fill=CHIP_FILL, stroke=BLACK, lw=0.72)
    pg.text(x + 3.6, text_base, s, _COUR, SZC)


def dropdown(pg, top, width, label):
    x = 95.0
    pg.rect(x, top, width, 20.9, fill=(1, 1, 1), stroke=DD_BORDER, lw=0.72)
    pg.text(x + 8.1, top + 12.8, label, _COUR, SZ)
    cx, yc = x + width - 10.95, top + 10.1
    pg.poly([(cx - 3.3, yc - 1.2), (cx, yc + 1.5), (cx + 3.3, yc - 1.2)], 2.2, CHEVRON)


def spinbox(pg, value_txt):
    pg.rect(96.8, 595.8, 69.2, 15.1, fill=(1, 1, 1), stroke=SPIN_BORDER, lw=0.85)
    pg.line(150.8, 595.8, 150.8, 610.9, 0.85, SPIN_BORDER)
    pg.line(150.8, 603.3, 166.0, 603.3, 0.85, SPIN_BORDER)
    pg.poly([(153.7, 600.9), (158.1, 598.2), (162.5, 600.9)], 1.9, BLACK, join=0, cap=0)
    pg.poly([(153.7, 605.4), (158.1, 608.1), (162.5, 605.4)], 1.9, BLACK, join=0, cap=0)
    pg.text(99.1, 606.1, value_txt, _COUR, SZ)


def arrow(pg, cy):
    """Orange double arrow, 17.2 x 10.1 pt like the SMath glyph; cy is the vertical centre."""
    pg.rect(331.6, cy - 2.55, 14.2, 1.7, fill=ORANGE)
    pg.rect(331.6, cy + 0.85, 14.2, 1.7, fill=ORANGE)
    pg.poly([(343.4, cy - 4.4), (348.0, cy), (343.4, cy + 4.4)], 1.9, ORANGE, join=0, cap=0)


# ------------------------------------------------------------------ page frame + title block
def frame(pg, info, sheet_no, sheet_total):
    L, R, T, B = 22.86, 571.4, 24.3, 816.3
    xa, xb = 182.7, 424.6
    pg.line(L, T, R, T)
    pg.line(L, B, R, B)
    pg.line(L, T, L, B)
    pg.line(R, T, R, B)
    pg.line(xa, T, xa, 126.0)
    pg.line(xb, T, xb, 126.0)
    pg.line(xa, 58.1, R, 58.1)
    pg.line(xa, 90.2, R, 90.2)
    pg.line(L, 126.0, R, 126.0)
    pg.line(L, 149.4, R, 149.4)
    pg.line(89.46, 126.0, 89.46, B)
    pg.line(513.9, 126.0, 513.9, B)

    lp = info.get("logo_path") or os.path.join(HERE, "logo.png")
    if os.path.exists(lp):
        try:
            from reportlab.lib.utils import ImageReader
            im = ImageReader(lp)
            iw, ih = im.getSize()
            bw, bh = (xa - L) - 16, 126.0 - T - 16
            s = min(bw / iw, bh / ih)
            pg.c.drawImage(im, L + 8 + (bw - iw * s) / 2, pg.Y(T + 8 + (bh - ih * s) / 2 + ih * s), iw * s, ih * s,
                           mask="auto")
        except Exception:
            pass

    # labels (Arial) and values (slab serif, sized to match Rockwell's widths)
    lab = lambda x, y, s: pg.text(x, y, s, _ARIAL, SZ)
    vsz = 9.0 if _SLAB == "UH-Slab" else 9.6
    val = lambda x, y, s: pg.text(x, y, s, _SLAB, vsz)
    lab(187.2, 38.9, "Project:")
    lab(427.0, 38.9, "Project number:")
    val(187.2, 52.3, info.get("project", ""))
    val(426.9, 52.3, info.get("project_no", ""))
    lab(187.2, 71.3, "Part of structure:")
    lab(427.0, 71.3, "Sheet number:")
    val(189.4, 84.7, info.get("part", ""))
    a = str(sheet_no)
    pg.text(434.2, 83.9, a, _COUR, SZ)
    xo = 434.2 + CH * len(a) + 6.4
    pg.text(xo, 83.3, "of", _COUR_B, SZ)
    pg.text(xo + 2 * CH + 7.2, 83.9, str(sheet_total), _COUR, SZ)
    lab(187.2, 103.7, "Calculation by:")
    lab(427.0, 103.7, "Checked by:")
    val(254.2, 104.2, info.get("calc_by", ""))
    val(454.2 + 0.0 if False else 427.0 + 0.0, 117.1 + 0.0, "") if False else None
    lab(187.2, 116.6, "Date:")
    val(215.3, 117.1, info.get("date1", ""))
    lab(427.0, 116.6, "Date:")
    val(455.0, 117.1, info.get("date2", ""))
    # the "Checked by" name is written to the right of its label, as the Calculation-by name is
    if info.get("checked_by"):
        val(427.0 + sw("Checked by:", _ARIAL, SZ) + 5.3, 104.2, info["checked_by"])

    hs = 12.3 if _SLAB == "UH-Slab" else 11.5
    for xc, s in ((57.65, "Reference"), (306.05, "Calculation"), (540.7, "Output")):
        pg.ctext(xc, 138.4, s, _SLAB, hs)
    pg.ctext(PW / 2.0, 836.6 + 3.0, f"{sheet_no} / {sheet_total}", "Helvetica", 8.3, GREY)


# ------------------------------------------------------------------ one pipe page
def pipe_page(pg, p, R):
    from drainage_design import SURFACE_NAMES  # noqa: F401  (kept for clarity of the dependency)
    # heading (red, Times bold, underlined)
    pg.text(95.8, 165.0, p.name, _TIMES_B, 13.4, RED)
    uw = sw(p.name, _TIMES_B, 13.4) + 3.35
    pg.line(95.8, 167.0, 95.8 + uw, 167.0, 0.96, RED)

    # --- area of influence
    pg.text(95.8, 187.7, "Area of influence,", _ARIAL, SZ)
    math_row(pg, [Var("A"), Assign(), Num(fmt(p.area_m2, 4)), Unit("m", "2")], 174.2, 187.7)
    # --- rainfall intensity
    pg.text(95.8, 213.5, "Rainfall intensity in mm/h,", _ARIAL, SZ)
    math_row(pg, [Var("I"), Assign(), Num(fmt(p.intensity, 4))], 209.5, 213.5)

    # --- surface type
    chip(pg, 94.3, 239.0, "Surface type")
    dropdown(pg, 248.4, 197.3, p.surface)
    pg.text(322.6, 265.4, "Runoff coefficient,", _ARIAL, SZ)
    math_row(pg, [Var("C"), Eq(), Num(fmt(R["C"], 4))], 403.2, 265.3)

    # --- design flow
    qf = [Var("Q", "des"), Eq(), Frac([Num("1")], [Num("360")]), Dot(), Var("C"), Dot(), Var("I"), Dot(),
          Frac([Var("A")], [Num("10000")]), Dot(), Num("1"), UnitFrac("m", "s"), Eq(), Num(fmt(R["Q"], 4)),
          UnitFrac("m", "s", sup="3")]
    math_row(pg, qf, 95.0, 302.9)

    # --- pipe characteristics
    pg.text(95.8, 343.1, "Pipe Characteristics", _ARIAL_B, SZ)
    pg.line(95.8, 344.9, 95.8 + sw("Pipe Characteristics", _ARIAL_B, SZ), 344.9, 0.72)
    chip(pg, 94.3, 368.6, "Pipe Material")
    dropdown(pg, 378.0, 143.3, p.material)
    pg.text(277.2, 388.6, "Manning's coefficient,", _ARIAL, SZ)
    math_row(pg, [Var("n"), Eq(), Num(fmt(R["n"], 4))], 373.7, 388.4)
    chip(pg, 94.3, 420.5, "Pipe Diameter, D")
    dropdown(pg, 429.8, 143.3, p.diameter)

    chip(pg, 94.3, 476.8, "Provided Area of flow")
    math_row(pg, [Var("A", "prov"), Eq(), Frac([Pi(), Dot(), Var("D"), SupNum("2")], [Num("4")]), Eq(),
                  Num(fmt(R["A_prov"], 4)), Unit("m", "2")], 218.2, 477.8)
    chip(pg, 94.3, 510.5, "Wetted perimeter")
    math_row(pg, [Var("P"), Eq(), Pi(), Dot(), Var("D"), Eq(), Num(fmt(R["P"], 4)), Unit("m")], 192.2, 511.6)
    chip(pg, 94.3, 545.8, "Hydraulic radius")
    math_row(pg, [Var("R", "h"), Eq(), Frac([Var("A", "prov")], [Var("P")]), Eq(), Num(fmt(R["Rh"], 4)),
                  Unit("m")], 192.2, 547.0)

    # --- flow characteristics
    pg.text(95.8, 582.8, "Flow Characteristics", _ARIAL_B, SZ)
    pg.line(95.8, 584.6, 95.8 + sw("Flow Characteristics", _ARIAL_B, SZ), 584.6, 0.72)
    spinbox(pg, f"{p.slope_pct:.2f}")
    chip(pg, 175.0, 605.2, "Slope,S (%)")
    vf = [Var("V"), Eq(), Frac([Num("1")], [Var("n")]), Dot(),
          Paren(Frac([Var("R", "h")], [Num("1"), Unit("m")]), -17.6, 9.2), SupFrac("2", "3"), Dot(),
          Paren(Frac([Var("S")], [Num("100")]), -13.3, 9.2), SupNum("0.5", 13.0), Dot(), Num("1"),
          UnitFrac("m", "s"), Eq(), Num(fmt(R["V"], 4)), UnitFrac("m", "s")]
    math_row(pg, vf, 95.0, 657.2)

    pg.text(95.8, 692.4, "Minimum velocity of flow,", _ARIAL, SZ)
    math_row(pg, [Var("V", "min"), Assign(), Num(fmt(p.v_min, 4)), UnitFrac("m", "s")], 206.6, 692.4)
    pg.text(95.8, 724.8, "Maximum velocity of flow,", _ARIAL, SZ)
    math_row(pg, [Var("V", "max"), Assign(), Num(fmt(p.v_max, 4)), UnitFrac("m", "s")], 209.5, 724.8)
    arrow(pg, 726.45)
    vs = f'"{R["v_status"]}"'
    pg.text(min(360.7, 509.5 - sw(vs, _COUR, SZ)), 731.2, vs, _COUR, SZ, STR_RED)

    pg.text(95.8, 761.5, "Design area of flow,", _ARIAL, SZ)
    math_row(pg, [Var("A", "des"), Assign(), Frac([Var("Q", "des")], [Var("V")]), Eq(), Num(fmt(R["A_des"], 4)),
                  Unit("m", "2")], 185.0, 761.5)
    pg.text(95.8, 796.3, "Water in Pipe =", _ARIAL, SZ)
    math_row(pg, [Frac([Var("A", "des")], [Var("A", "prov")]), Dot(), Num("100"), Unit("%"), Eq(),
                  Num(fmt(R["water_pct"], 2)), Unit("%")], 173.6, 793.2)
    arrow(pg, 784.8)
    as_ = f'"{R["a_status"]}"'
    pg.text(min(354.2, 509.5 - sw(as_, _COUR, SZ)), 789.5, as_, _COUR, SZ, STR_RED)


def write_pdf(path, info, pipes_and_results):
    """info: dict(project, project_no, part, calc_by, checked_by, date1, date2, logo_path);
    pipes_and_results: list of (Pipe, result dict). One page per pipe."""
    _register()
    c = canvas.Canvas(path, pagesize=(PW, PH))
    c.setTitle((pipes_and_results[0][0].name if pipes_and_results else "Drainage design"))
    c.setAuthor(info.get("calc_by", "") or "")
    pg = Pg(c)
    n = len(pipes_and_results)
    for i, (p, R) in enumerate(pipes_and_results, 1):
        frame(pg, info, i, n)
        pipe_page(pg, p, R)
        c.showPage()
    c.save()
    return path
