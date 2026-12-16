"""
calc_sheet.py
==============
Calculation-sheet page writer used by the slab-design reports. It reproduces the
same template as the beam report: a title block on every page (logo, project
title, job no, by / checked by, element, date, sheet no), then
References | Calculation | Output columns, section bars, bordered tables and
sketches.

    sheet = CalcSheet(project_info)
    sheet.title("PANEL 5 BETWEEN GRIDS 8-13/H-B")
    sheet.section_title("LOADING")
    sheet.line("Topping s/w = 0.1 x 24 = 2.40 kN/m2", ref="BS 6399-1:1996\\nTable 1", out="Gk = 7.65 kN/m2")
    sheet.save("Panel 5.pdf")
"""

import os
import re
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_pdf import PdfPages

from common import sub

BLUE = '#1F4E78'


# ---------------------------------------------------------------- subscripts
_RULES = [
    (r"\bAs,req\b", r"$A_{s,req}$"), (r"\bAs,prov\b", r"$A_{s,prov}$"),
    (r"\bAsv\b", r"$A_{sv}$"), (r"\bAs'", r"$A_{s}'$"), (r"\bAs\b", r"$A_{s}$"),
    (r"\bsv\b", r"$s_{v}$"), (r"\bbw\b", r"$b_{w}$"), (r"\bbf\b", r"$b_{f}$"), (r"\bbv\b", r"$b_{v}$"),
    (r"\bhf\b", r"$h_{f}$"), (r"\bMR\b", r"$M_{R}$"), (r"\bvc\b", r"$v_{c}$"), (r"\bfs\b", r"$f_{s}$"),
    (r"\bβsx\b", r"$\\beta_{sx}$"), (r"\bβsy\b", r"$\\beta_{sy}$"),
    (r"\bmsx\b", r"$m_{sx}$"), (r"\bmsy\b", r"$m_{sy}$"),
    (r"\bdx\b", r"$d_{x}$"), (r"\bdy\b", r"$d_{y}$"),
    (r"\bγm\b", r"$\\gamma_{m}$"), (r"\bγG\b", r"$\\gamma_{G}$"), (r"\bγQ\b", r"$\\gamma_{Q}$"),
]


def _apply(pat, rep, text):
    parts = text.split("$")
    for i in range(0, len(parts), 2):          # even parts are outside $...$ math
        parts[i] = re.sub(pat, rep, parts[i])
    return "$".join(parts)


def sub2(text: str) -> str:
    """Beam-report subscripts (nG_k, f_cu, l_x ...) plus the slab-design ones (A_s, b_w, h_f, v_c ...)."""
    for pat, rep in _RULES:
        text = _apply(pat, rep, text)
    return sub(text)


class CalcSheet:
    PAGE_W_IN, PAGE_H_IN = 9.0, 12.4
    LEFT, RIGHT = 0.05, 0.95
    REF_W, OUT_W = 0.11, 0.14
    TOP, BOTTOM = 0.878, 0.05
    STEP = 0.0165
    ROWS = [0.986, 0.958, 0.934, 0.910, 0.890]

    def __init__(self, info, logo_path=None):
        self.p = info
        self.X0 = self.LEFT + self.REF_W
        self.X1 = self.RIGHT - self.OUT_W
        self.XL = self.LEFT + 0.22
        self.XA, self.XB = self.X0 - 0.008, self.X1 + 0.004
        self.pages = []
        self.fig = self.ax = None
        self.y = self.TOP
        self.ref_y = self.out_y = 2.0
        self.rules = []
        self.logo_img = None
        try:
            lp = logo_path or getattr(info, "logo_path", "") or os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "logo.png")
            self.logo_img = plt.imread(lp)
        except Exception:
            self.logo_img = None
        self.new_page()

    # ------------------------------------------------------------ page + title block
    def new_page(self, columns=True):
        p = self.p
        LEFT, RIGHT, ROWS, XL = self.LEFT, self.RIGHT, self.ROWS, self.XL
        XA, XB, X0, X1 = self.XA, self.XB, self.X0, self.X1
        PW, PH = self.PAGE_W_IN, self.PAGE_H_IN
        fig = plt.figure(figsize=(PW, PH))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.axis('off'); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_autoscale_on(False)

        def box(x0, y0, x1, y1):
            ax.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor='none',
                                            edgecolor='black', lw=0.9, zorder=3))

        rend = fig.canvas.get_renderer()
        inv = ax.transData.inverted()

        def fit_text(t, maxw, min_fs=5.0):
            def w_():
                bb = t.get_window_extent(rend)
                return inv.transform((bb.x1, 0))[0] - inv.transform((bb.x0, 0))[0]
            while w_() > maxw and t.get_fontsize() > min_fs:
                t.set_fontsize(t.get_fontsize() - 0.5)
            txt = t.get_text()
            while w_() > maxw and len(txt) > 3:
                txt = txt[:-2]
                t.set_text(txt.rstrip() + "…")

        def cell(x0, y0, x1, y1, label, value, vfs=8, bold=True):
            box(x0, y0, x1, y1)
            ax.text(x0 + 0.004, y1 - 0.003, label, fontsize=5.8, fontweight='bold', color='#444444', va='top')
            t = ax.text((x0 + x1) / 2, y0 + (y1 - y0) * 0.36, value, fontsize=vfs, ha='center', va='center',
                        fontweight='bold' if bold else 'normal')
            fit_text(t, (x1 - x0) - 0.012)

        box(LEFT, ROWS[3], XL, ROWS[0])
        if self.logo_img is not None:
            ww = 0.165
            hh = ww * PW / PH * self.logo_img.shape[0] / self.logo_img.shape[1]
            iax = ax.inset_axes([LEFT + 0.0275, ROWS[0] - 0.004 - hh, ww, hh])
            iax.imshow(self.logo_img); iax.axis('off')
            ty = ROWS[0] - 0.004 - hh - 0.003
        else:
            tt = ax.text((LEFT + XL) / 2, ROWS[0] - 0.006, p.firm_name, fontsize=8, fontweight='bold',
                         ha='center', va='top')
            fit_text(tt, (XL - LEFT) - 0.01)
            ty = ROWS[0] - 0.024
        for k, t in enumerate([p.address, f"Tel: {p.tel}" if p.tel else "",
                               f"Email: {p.email}" if p.email else ""]):
            if t:
                tt = ax.text((LEFT + XL) / 2, ty - k * 0.0085, t, fontsize=5.2, ha='center', va='top')
                fit_text(tt, (XL - LEFT) - 0.01, min_fs=4.0)
        cell(XL, ROWS[1], 0.78, ROWS[0], "Project Title:", p.project_title or p.element_text(), vfs=10)
        cell(0.78, ROWS[1], RIGHT, ROWS[0], "Job No:", p.job_no, vfs=8.5)
        cell(XL, ROWS[2], 0.62, ROWS[1], "By:", p.designer, vfs=8.5, bold=False)
        cell(0.62, ROWS[2], RIGHT, ROWS[1], "Checked by:", p.checked_by, vfs=8.5, bold=False)
        cell(XL, ROWS[3], 0.62, ROWS[2], "Element:", p.element_text() or "SLAB DESIGN", vfs=8)
        cell(0.62, ROWS[3], 0.78, ROWS[2], "Date:", p.date, vfs=8, bold=False)
        cell(0.78, ROWS[3], RIGHT, ROWS[2], "Sheet No:", "", vfs=8)
        if columns:
            for (xa, xb, t) in ((LEFT, XA, "References"), (XA, XB, "Calculation"), (XB, RIGHT, "Output")):
                box(xa, ROWS[4], xb, ROWS[3])
                ax.text((xa + xb) / 2, (ROWS[3] + ROWS[4]) / 2, t, fontsize=8, fontweight='bold',
                        ha='center', va='center')
            ax.add_patch(patches.Rectangle((LEFT, 0.04), RIGHT - LEFT, ROWS[4] - 0.04, facecolor='none',
                                            edgecolor='black', lw=0.9, zorder=3))
            rules = [ax.plot([XA, XA], [0.04, ROWS[4]], color='black', lw=0.7, zorder=3)[0],
                     ax.plot([XB, XB], [0.04, ROWS[4]], color='black', lw=0.7, zorder=3)[0]]
        else:
            rules = []
            ax.add_patch(patches.Rectangle((LEFT, 0.04), RIGHT - LEFT, ROWS[3] - 0.04, facecolor='none',
                                            edgecolor='black', lw=0.9, zorder=3))
        self.fig, self.ax, self.y, self.ref_y, self.out_y, self.rules = fig, ax, self.TOP, 2.0, 2.0, rules
        self.pages.append(fig)

    # ------------------------------------------------------------ flow helpers
    def ensure_space(self, h):
        if self.y - h < self.BOTTOM:
            self.new_page()

    def chars_for(self, fs, width_frac):
        return max(20, int(width_frac * self.PAGE_W_IN / (0.56 * fs / 72.0)))

    @staticmethod
    def _rl(t):
        """Rendered width (in characters) — a $...$ subscript group is about 0.8 of its letters."""
        def w(m):
            inner = re.sub(r'[{}_\\]', '', m.group(0).strip('$'))
            return 'X' * max(1, round(len(inner) * 0.8))
        return len(re.sub(r'\$[^$]*\$', w, t))

    def wrap_out(self, out):
        res = []
        for ln in out.split("\n"):
            cur = ""
            for w in ln.split(" "):
                cand = (cur + " " + w) if cur else w
                if self._rl(cand) <= 17 or not cur:
                    cur = cand
                else:
                    res.append(cur)
                    cur = w
            res.append(cur)
        return res

    def fit(self, h, ref="", out=""):
        n_o = len(self.wrap_out(sub2(out))) if out else 0
        n_r = len(sub2(ref).split("\n")) if ref else 0
        y = self.y
        lows = [y - h]
        if n_o:
            lows.append(min(y, self.out_y) - n_o * 0.0135)
        if n_r:
            lows.append(min(y, self.ref_y) - n_r * 0.0125)
        if min(lows) < self.BOTTOM:
            self.new_page()

    def side(self, ref="", out=""):
        ref, out = sub2(ref), sub2(out)
        y = self.y
        if ref:
            yr = min(y, self.ref_y)
            self.ax.text(self.LEFT + 0.004, yr, ref, fontsize=6.8, color='#666666', style='italic', va='top')
            self.ref_y = yr - (ref.count("\n") + 1) * 0.0125 - 0.004
        if out:
            lines_ = self.wrap_out(out)
            yo = min(y, self.out_y)
            self.ax.text(self.X1 + 0.01, yo, "\n".join(lines_), fontsize=7.6, color=BLUE,
                         fontweight='bold', va='top')
            self.out_y = yo - len(lines_) * 0.0135 - 0.004

    def line(self, txt, indent=0.0, bold=False, fs=7.8, ref="", out="", color='black'):
        txt = sub2(txt)
        wrapped = textwrap.wrap(txt, self.chars_for(fs, self.X1 - self.X0 - indent), subsequent_indent="    ",
                                break_long_words=False, break_on_hyphens=False) or [""]
        self.fit(len(wrapped) * self.STEP, ref, out)
        self.side(ref, out)
        for k, w in enumerate(wrapped):
            self.ax.text(self.X0 + indent, self.y - k * self.STEP, w, fontsize=fs, va='top', color=color,
                         fontweight='bold' if bold else 'normal')
        self.y -= len(wrapped) * self.STEP

    def heading(self, txt, ref="", out=""):
        self.fit(self.STEP * 2.5, ref, out)
        self.side(ref, out)
        txt = sub2(txt)
        self.ax.text(self.X0, self.y, txt, fontsize=8.6, fontweight='bold', va='top')
        wline = min(self.X1 - self.X0, len(txt.replace("$", "")) * 0.0068)
        self.ax.plot([self.X0, self.X0 + wline], [self.y - 0.0135] * 2, color='black', lw=0.7)
        self.y -= self.STEP * 1.25

    def gap(self, k=0.5):
        self.y -= self.STEP * k

    def section_title(self, text):
        self.y = min(self.y, self.out_y, self.ref_y)
        self.ensure_space(0.12)           # keep a section bar together with some content
        self.ax.add_patch(patches.Rectangle((self.LEFT, self.y - 0.022), self.RIGHT - self.LEFT, 0.028,
                                             facecolor=BLUE, edgecolor='none', zorder=1))
        self.ax.text(0.5, self.y - 0.008, text, fontsize=10.5, fontweight='bold', color='white',
                     ha='center', va='center', zorder=2)
        self.y -= 0.042

    def table(self, headers, rows, col_fracs, row_h=0.021, fontsize=7.3, ref="", out=""):
        headers = [sub2(h) for h in headers]
        rows = [[sub2(str(c)) for c in r] for r in rows]
        height = row_h * (len(rows) + 1)
        self.fit(height + 0.01, ref, out)
        y0 = self.y - height
        self.side(ref, out)
        tbl = self.ax.table(cellText=rows, colLabels=headers, bbox=[self.X0, y0, self.X1 - self.X0, height],
                            colWidths=col_fracs, cellLoc='center')
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(fontsize)
        for j in range(len(headers)):
            c = tbl[0, j]
            c.set_facecolor(BLUE); c.get_text().set_color('white')
            c.get_text().set_fontweight('bold'); c.get_text().set_fontsize(fontsize)
        for (r, c), cell in tbl.get_celld().items():
            cell.set_edgecolor('#AAAAAA'); cell.set_linewidth(0.5)
        self.y = y0 - 0.012

    def title(self, ttl):
        """Bold, underlined, centred title (wraps onto two lines if it cannot fit)."""
        if not ttl:
            return
        axp, fig_ = self.ax, self.fig
        rend = fig_.canvas.get_renderer()
        inv = axp.transData.inverted()
        maxw = (self.X1 - self.X0) - 0.02

        def extent(txt, fs):
            t_ = axp.text(0, 0, txt, fontsize=fs, fontweight='bold')
            bb = t_.get_window_extent(rend)
            t_.remove()
            return inv.transform((bb.x0, bb.y0))[0], inv.transform((bb.x1, bb.y1))[0]

        width_of = lambda txt, fs: (lambda e: e[1] - e[0])(extent(txt, fs))
        lines_, fs_t = [ttl], None
        for fs in (10.5, 10, 9.5, 9, 8.5):
            if width_of(ttl, fs) <= maxw:
                fs_t = fs
                break
        if fs_t is None:
            fs_t = 9.5
            lines_ = textwrap.wrap(ttl, width=len(ttl) // 2 + 6, break_long_words=False)
            while max(width_of(l_, fs_t) for l_ in lines_) > maxw and fs_t > 6.5:
                fs_t -= 0.5
        self.ensure_space(len(lines_) * 0.026 + 0.03)
        xc = (self.X0 + self.X1) / 2
        for l_ in lines_:
            axp.text(xc, self.y, l_, fontsize=fs_t, fontweight='bold', ha='center', va='top')
            ux0, ux1 = extent(l_, fs_t)
            axp.plot([xc - (ux1 - ux0) / 2, xc + (ux1 - ux0) / 2], [self.y - 0.0145] * 2, color='black', lw=1.0)
            self.y -= 0.026
        self.y -= 0.014

    # ------------------------------------------------------------ sketches
    def figure_row(self, items, height_in, ref="", out=""):
        """items = [(draw_fn(ax), width_in), ...] drawn left to right in the calculation column."""
        h = height_in / self.PAGE_H_IN
        self.fit(h + 0.01, ref, out)
        self.side(ref, out)
        x = self.X0
        for fn, w_in in items:
            w = w_in / self.PAGE_W_IN
            sax = self.ax.inset_axes([x, self.y - h, w, h])
            fn(sax)
            x += w + 0.008
        self.y -= h + 0.01

    def sketch_with_text(self, draw_fn, w_in, h_in, lines, ref="", out=""):
        """One sketch on the left with worked lines to its right."""
        w = w_in / self.PAGE_W_IN
        tx = self.X0 + w + 0.015
        cw = self.chars_for(7.6, self.X1 - tx)
        wrapped = []
        for ln in lines:
            wrapped += textwrap.wrap(sub2(ln), cw, subsequent_indent="   ", break_long_words=False,
                                     break_on_hyphens=False) or [""]
        h = max(h_in / self.PAGE_H_IN, len(wrapped) * self.STEP) + 0.01
        self.fit(h, ref, out)
        self.side(ref, out)
        sax = self.ax.inset_axes([self.X0, self.y - h_in / self.PAGE_H_IN, w, h_in / self.PAGE_H_IN])
        draw_fn(sax)
        for k, wl in enumerate(wrapped):
            self.ax.text(tx, self.y - k * self.STEP, wl, fontsize=7.6, va='top',
                         fontweight='bold' if k == 0 else 'normal')
        self.y -= h

    # ------------------------------------------------------------ output
    def save(self, filename, meta=None):
        with PdfPages(filename, metadata=meta or {}) as pdf:
            for n, f in enumerate(self.pages, 1):
                f.axes[0].text((0.78 + self.RIGHT) / 2, self.ROWS[3] + 0.0075, f"{n} of {len(self.pages)}",
                               fontsize=8.5, fontweight='bold', ha='center', va='center')
                pdf.savefig(f)
                plt.close(f)
        return filename
