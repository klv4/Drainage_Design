"""The drainage design page. Inputs, drop-downs and result colours follow the Unity Homes SMath worksheet."""

import datetime
import re

import streamlit as st

from drainage_design import (Pipe, design, fmt, SURFACE_NAMES, MATERIAL_NAMES, DIAMETER_NAMES, V_MIN_DEFAULT,
                             V_MAX_DEFAULT, runoff_coefficient, manning_n)
from smath_sheet import write_pdf
from ui_common import W, project_link_section

MAX_PIPES = 20

# name, area m2, intensity, surface, material, diameter, slope %   (first two = the SMath sheet's pipes)
DEFAULT_PIPES = [("Block Drain Pipes", 150.0, 130.0, "Roofs", "PVC", "150mm", 0.50),
                 ("Storm Drain 1", 1450.0, 130.0, "Roofs", "Concrete", "300mm", 0.50)]

CSS = """
<style>
/* ---- look of the SMath worksheet: yellow label chips, boxed drop-downs, red heading, blue units ---- */
[data-testid="stWidgetLabel"] p{background:#FFFFE1;border:1px solid #000;border-radius:5px;padding:1px 8px;
    font-family:"Courier New",Courier,monospace;font-size:.84rem;color:#000;display:inline-block;margin:0 0 2px 0;}
div[data-baseweb="select"]>div{background:#fff;border:1px solid #3c3c3c;border-radius:0;
    font-family:"Courier New",Courier,monospace;color:#000;}
div[data-baseweb="select"] svg{fill:#505050;}
div[data-baseweb="input"]{border-radius:0;border:1px solid #20202f;background:#fff;}
div[data-baseweb="input"] input{font-family:"Courier New",Courier,monospace;color:#000;}
.sm-title{color:#ff0000;font-family:"Times New Roman",Times,serif;font-weight:700;font-size:1.35rem;
    text-decoration:underline;margin:2px 0 6px 0;}
.sm{font-family:Arial,Helvetica,sans-serif;font-size:.98rem;color:#000;line-height:2.0;}
.sm .m{font-family:"Courier New",Courier,monospace;}
.sm i{font-family:"Courier New",Courier,monospace;}
.sm .u{color:#0000ff;font-family:"Courier New",Courier,monospace;}
.sm .chip{background:#FFFFE1;border:1px solid #000;border-radius:5px;padding:1px 7px;
    font-family:"Courier New",Courier,monospace;font-size:.84rem;margin-right:8px;}
.sm .arrow{color:#ff9900;font-weight:700;font-size:1.25rem;margin:0 10px 0 28px;}
.sm .st{color:#a31515;font-family:"Courier New",Courier,monospace;}
.sm .hd{font-weight:700;text-decoration:underline;}
.sm .tb{display:grid;grid-template-columns:1fr 1fr;border:1px solid #000;margin-bottom:6px;}
.sm .tb div{border:1px solid #000;padding:2px 8px;line-height:1.5;margin:-0.5px;}
.sm .tb small{display:block;color:#000;}
.sm .tb b{font-family:"Rockwell","Arvo","Courier New",serif;font-weight:600;}
</style>
"""


def _u(s):
    return f'<span class="u">{s}</span>'


def _row(chip, body):
    c = f'<span class="chip">{chip}</span>' if chip else ""
    return f'<div>{c}{body}</div>'


def _sheet_html(p, R):
    """The result lines, coloured like the worksheet."""
    m = lambda s: f'<span class="m">{s}</span>'
    rows = [
        _row("Design flow", f'<i>Q<sub>des</sub></i> = {m("1/360")} &middot; <i>C</i> &middot; <i>I</i> &middot; '
                            f'{m("A/10000")} &middot; {m("1")} {_u("m/s")} = {m(fmt(R["Q"]))} {_u("m<sup>3</sup>/s")}'),
        _row("Provided Area of flow", f'<i>A<sub>prov</sub></i> = {m("&pi;&middot;D&sup2;/4")} = '
                                      f'{m(fmt(R["A_prov"]))} {_u("m<sup>2</sup>")}'),
        _row("Wetted perimeter", f'<i>P</i> = {m("&pi;&middot;D")} = {m(fmt(R["P"]))} {_u("m")}'),
        _row("Hydraulic radius", f'<i>R<sub>h</sub></i> = {m("A<sub>prov</sub>/P")} = {m(fmt(R["Rh"]))} {_u("m")}'),
        _row("", f'<i>V</i> = {m("1/n")} &middot; (<i>R<sub>h</sub></i>/1 {_u("m")})<sup>2/3</sup> &middot; '
                 f'(<i>S</i>/100)<sup>0.5</sup> &middot; 1 {_u("m/s")} = {m(fmt(R["V"]))} {_u("m/s")}'),
        _row("", f'Minimum velocity of flow, <i>V<sub>min</sub></i> := {m(fmt(p.v_min))} {_u("m/s")}'),
        _row("", f'Maximum velocity of flow, <i>V<sub>max</sub></i> := {m(fmt(p.v_max))} {_u("m/s")}'
                 f'<span class="arrow">&rArr;</span><span class="st">"{R["v_status"]}"</span>'),
        _row("", f'Design area of flow, <i>A<sub>des</sub></i> := {m("Q<sub>des</sub>/V")} = {m(fmt(R["A_des"]))} '
                 f'{_u("m<sup>2</sup>")}'),
        _row("", f'Water in Pipe = {m("A<sub>des</sub>/A<sub>prov</sub>")} &middot; 100 {_u("%")} = '
                 f'{m(fmt(R["water_pct"], 2))} {_u("%")}'
                 f'<span class="arrow">&rArr;</span><span class="st">"{R["a_status"]}"</span>'),
    ]
    return '<div class="sm">' + "".join(rows) + "</div>"


def _flat(h):
    return "".join(line.strip() for line in h.splitlines())


def _fname(project, part):
    base = " - ".join(x for x in ["Drainage design", (project or "").strip()] if x)
    return re.sub(r'[\\/:*?"<>|]', "-", base) + ".pdf"


def render():
    st.markdown(CSS, unsafe_allow_html=True)
    today = datetime.date.today()

    # ---------------- title block ----------------
    st.subheader("1. Title block")
    st.caption("These fill the title block at the top of every page of the PDF.")
    c1, c2 = st.columns(2)
    project = W(c1, "text_input", "Project", placeholder="e.g. MIXED DEVELOPMENT 1AB-02", key="dr_project")
    project_no = W(c2, "text_input", "Project number", placeholder="e.g. UHK-UBB", key="dr_project_no")
    part = W(c1, "text_input", "Part of structure", value="STORM WATER DRAINAGE DESIGN", key="dr_part")
    sheet_note = c2.text_input("Sheet number", value="automatic — 1 of 2, 2 of 2 ...", disabled=True)
    calc_by = W(c1, "text_input", "Calculation by", key="dr_calc_by")
    checked_by = W(c2, "text_input", "Checked by", key="dr_checked_by")
    date1 = W(c1, "date_input", "Date (calculation)", value=today, format="DD-MM-YYYY", key="dr_date1")
    date2 = W(c2, "date_input", "Date (checked)", value=today, format="DD-MM-YYYY", key="dr_date2")

    # ---------------- limits ----------------
    st.subheader("2. Velocity limits")
    v1, v2 = st.columns(2)
    v_min = W(v1, "number_input", "Minimum velocity of flow (m/s)", min_value=0.0, value=V_MIN_DEFAULT, step=0.05,
              format="%.2f", key="dr_vmin")
    v_max = W(v2, "number_input", "Maximum velocity of flow (m/s)", min_value=0.5, value=V_MAX_DEFAULT, step=0.1,
              format="%.2f", key="dr_vmax")

    # ---------------- pipe lines ----------------
    st.subheader("3. Pipe lines")
    count = int(W(st, "number_input", "Number of pipe lines", min_value=1, max_value=MAX_PIPES, value=2, step=1,
                  key="dr_count"))
    done = []
    for i in range(count):
        d = DEFAULT_PIPES[i] if i < len(DEFAULT_PIPES) else (f"Storm Drain {i}", 500.0, 130.0, "Roofs", "Concrete",
                                                             "225mm" if "225mm" in DIAMETER_NAMES else "200mm", 0.50)
        with st.container(border=True):
            name = W(st, "text_input", f"Pipe line {i + 1} — heading", value=d[0], key=f"dr_{i}_name")
            a1, a2 = st.columns(2)
            area = W(a1, "number_input", "Area of influence, A (m²)", min_value=1.0, value=d[1], step=10.0,
                     format="%.1f", key=f"dr_{i}_A")
            inten = W(a2, "number_input", "Rainfall intensity in mm/h, I", min_value=1.0, value=d[2], step=5.0,
                      format="%.1f", key=f"dr_{i}_I")
            s1, s2 = st.columns([2, 1])
            surface = W(s1, "selectbox", "Surface type", options=SURFACE_NAMES, index=SURFACE_NAMES.index(d[3]),
                        key=f"dr_{i}_surf")
            s2.markdown(_flat(f'<div class="sm"><br/>Runoff coefficient, <i>C</i> = '
                              f'<span class="m">{fmt(runoff_coefficient(surface))}</span></div>'),
                        unsafe_allow_html=True)
            st.markdown("<div class='sm'><span class='hd'>Pipe Characteristics</span></div>", unsafe_allow_html=True)
            m1, m2 = st.columns([2, 1])
            material = W(m1, "selectbox", "Pipe Material", options=MATERIAL_NAMES, index=MATERIAL_NAMES.index(d[4]),
                         key=f"dr_{i}_mat")
            m2.markdown(_flat(f'<div class="sm"><br/>Manning\'s coefficient, <i>n</i> = '
                              f'<span class="m">{fmt(manning_n(material))}</span></div>'), unsafe_allow_html=True)
            dia = W(st, "selectbox", "Pipe Diameter, D", options=DIAMETER_NAMES, index=DIAMETER_NAMES.index(d[5]),
                    key=f"dr_{i}_dia")
            st.markdown("<div class='sm'><span class='hd'>Flow Characteristics</span></div>", unsafe_allow_html=True)
            slope = W(st, "number_input", "Slope,S (%)", min_value=0.01, max_value=100.0, value=d[6], step=0.01,
                      format="%.2f", key=f"dr_{i}_S")

            p = Pipe(name=name, area_m2=area, intensity=inten, surface=surface, material=material, diameter=dia,
                     slope_pct=slope, v_min=v_min, v_max=v_max)
            try:
                R = design(p)
            except Exception as ex:                     # noqa
                st.error(f"Pipe line {i + 1} could not be designed with these inputs: {ex}")
                return
            st.markdown(f'<div class="sm-title">{name}</div>', unsafe_allow_html=True)
            st.markdown(_flat(_sheet_html(p, R)), unsafe_allow_html=True)
            done.append((p, R))

    # ---------------- summary ----------------
    st.subheader("4. Summary")
    st.table([{"Pipe line": f"{i + 1}. {p.name}", "Q (m³/s)": fmt(R["Q"]), "Pipe": f"{p.material} {p.diameter}",
               "S (%)": f"{p.slope_pct:.2f}", "V (m/s)": fmt(R["V"]), "Water in pipe": f"{fmt(R['water_pct'], 2)} %",
               "Velocity": "✅ passed" if R["v_ok"] else "⚠️ failed",
               "Capacity": "✅ sufficient" if R["a_ok"] else "⚠️ insufficient"}
              for i, (p, R) in enumerate(done)])

    # ---------------- PDF + project link ----------------
    st.subheader("5. PDF & saved project")
    info = dict(project=project, project_no=project_no, part=part, calc_by=calc_by, checked_by=checked_by,
                date1=date1.strftime("%d-%m-%Y"), date2=date2.strftime("%d-%m-%Y"))
    pdf_name = _fname(project, part)
    if st.button("Generate PDF", key="dr_gen_pdf"):
        with st.spinner("Preparing the calculation sheets..."):
            path = write_pdf(pdf_name, info, done)
        with open(path, "rb") as f:
            st.download_button("Download PDF", f, file_name=pdf_name, mime="application/pdf", key="dr_dl_pdf")
    project_link_section(pdf_name[:-4], "", "dr_base_url", noun="drainage design app")
