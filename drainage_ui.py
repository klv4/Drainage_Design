"""Drainage design tab: storm water pipe sizing (Rational Method + Manning), one or more pipe lines."""

import datetime

import matplotlib.pyplot as plt
import streamlit as st

from common import ProjectInfo
from drainage_design import (PipeInput, design_pipe, drainage_pdf, drainage_pdf_filename, sk_pipe_section,
                             sk_pipe_profile, STD_DIAMETERS, V_MIN_DEFAULT, V_MAX_DEFAULT, UR_MAX_DEFAULT)
from ui_common import W, project_link_section

CUSTOM = "Custom"
MAX_PIPES = 20

# Starting values for the first two pipe lines come from the SMath worksheet (Block line pipes, Storm line 1).
# name, area m2, C, n, diameter mm, gradient %
DEFAULT_PIPES = [("Block line pipes", 150.0, 1.0, 0.010, 150, 0.5),
                 ("Storm line 1", 1970.0, 0.9, 0.013, 300, 0.5)]


def _default(i):
    if i < len(DEFAULT_PIPES):
        return DEFAULT_PIPES[i]
    return (f"Pipe line {i + 1}", 500.0, 0.9, 0.013, 225, 0.5)


def _fig_show(fn, w=2.6, h=2.2):
    fig, ax = plt.subplots(figsize=(w, h))
    fn(ax)
    st.pyplot(fig, width="content")
    plt.close(fig)


def _ok(flag):
    return "✅ OK" if flag else "⚠️ NOT OK"


def render():
    d0 = ProjectInfo()
    # ---------------- 1. project information ----------------
    st.subheader("1. Project information")
    c1, c2 = st.columns(2)
    project_title = W(c1, "text_input", "Project title", key="dr_proj_title")
    job_no = W(c2, "text_input", "Job No.", key="dr_job")
    designer = W(c1, "text_input", "Designed by", key="dr_designer")
    checked_by = W(c2, "text_input", "Checked by", value=d0.checked_by, key="dr_checked")
    date = W(c1, "date_input", "Date", value=datetime.date.today(), format="DD/MM/YYYY",
             key="dr_date").strftime("%d/%m/%Y")
    revision = W(c2, "text_input", "Revision", value="A", key="dr_rev")
    site = W(c1, "text_input", "Site / plot", placeholder="e.g. Universal one acre plot", key="dr_site")
    calc_no = W(c2, "text_input", "Calculation sheet No.", key="dr_calcno")
    with st.expander("Company details (shown in the title block)"):
        e1, e2 = st.columns(2)
        firm = W(e1, "text_input", "Firm name", value=d0.firm_name, key="dr_firm")
        address = W(e2, "text_input", "Address", value=d0.address, key="dr_address")
        tel = W(e1, "text_input", "Tel", value=d0.tel, key="dr_tel")
        email = W(e2, "text_input", "Email", value=d0.email, key="dr_email")
    element = ("STORM WATER DRAINAGE " + site.strip()).strip().upper()
    info = ProjectInfo(firm_name=firm, address=address, tel=tel, email=email, project_title=project_title,
                       job_no=job_no, designer=designer, checked_by=checked_by, date=date, revision=revision,
                       element=element, calc_sheet_no=calc_no)

    # ---------------- 2. design criteria ----------------
    st.subheader("2. Design criteria")
    k1, k2, k3, k4 = st.columns(4)
    intensity = W(k1, "number_input", "Rainfall intensity I (mm/h)", min_value=1.0, value=130.0, step=1.0,
                  format="%.1f", key="dr_I")
    v_min = W(k2, "number_input", "Minimum velocity (m/s)", min_value=0.0, value=V_MIN_DEFAULT, step=0.05,
              format="%.2f", key="dr_vmin")
    v_max = W(k3, "number_input", "Maximum velocity (m/s)", min_value=0.5, value=V_MAX_DEFAULT, step=0.1,
              format="%.2f", key="dr_vmax")
    ur_max = W(k4, "number_input", "Maximum utilisation ratio", min_value=0.1, max_value=1.0, value=UR_MAX_DEFAULT,
               step=0.05, format="%.2f", key="dr_urmax")
    st.caption("The velocity limits (0.45 to 2.5 m/s) and the utilisation limit (1.0) are the ones used in the "
               "SMath worksheet — change them if your design criteria differ.")

    # ---------------- 3. pipe lines ----------------
    st.subheader("3. Pipe lines")
    count = int(W(st, "number_input", "Number of pipe lines", min_value=1, max_value=MAX_PIPES, value=2, step=1,
                  key="dr_count"))
    pipes, results = [], []
    for i in range(count):
        nm0, a0, c0, n0, d0_, s0 = _default(i)
        with st.container(border=True):
            p1, p2 = st.columns([2, 1])
            name = W(p1, "text_input", f"Pipe line {i + 1} — name", value=nm0, key=f"dr_{i}_name")
            area = W(p2, "number_input", "Area of influence (m²)", min_value=1.0, value=a0, step=10.0,
                     format="%.1f", key=f"dr_{i}_area")
            q1, q2, q3, q4 = st.columns(4)
            C = W(q1, "number_input", "Runoff coeff. C", min_value=0.05, max_value=1.0, value=c0, step=0.05,
                  format="%.2f", key=f"dr_{i}_C")
            n = W(q2, "number_input", "Manning's n", min_value=0.005, max_value=0.05, value=n0, step=0.001,
                  format="%.3f", key=f"dr_{i}_n")
            dia_opts = STD_DIAMETERS + [CUSTOM]
            dia_sel = W(q3, "selectbox", "Pipe diameter (mm)", options=dia_opts, index=dia_opts.index(d0_),
                        key=f"dr_{i}_dsel")
            if dia_sel == CUSTOM:
                dia = W(q3, "number_input", "Diameter (mm)", min_value=50, max_value=3000, value=250, step=1,
                        key=f"dr_{i}_dia")
            else:
                dia = dia_sel
            slope = W(q4, "number_input", "Gradient S (%)", min_value=0.01, max_value=30.0, value=s0, step=0.05,
                      format="%.2f", key=f"dr_{i}_S")
            q4.caption(f"= 1 in {100.0 / slope:.0f}")

            inp = PipeInput(name=name, area_m2=area, intensity=intensity, C=C, n=n, dia_mm=float(dia),
                            slope_pct=slope, v_min=v_min, v_max=v_max, ur_max=ur_max)
            try:
                R = design_pipe(inp)
            except Exception as ex:                      # noqa
                st.error(f"Pipe line {i + 1} could not be designed with these inputs: {ex}")
                return
            pipes.append(inp)
            results.append(R)
            _show_pipe(i, inp, R)

    # ---------------- 4. summary ----------------
    st.subheader("4. Summary")
    st.table([{"Pipe line": f"{i + 1}. {p.name}", "Area (m²)": f"{p.area_m2:g}", "Q (m³/s)": f"{R['Q']:.4f}",
               "D (mm)": f"{p.dia_mm:g}", "S (%)": f"{p.slope_pct:g}", "V (m/s)": f"{R['V']:.2f}",
               "UR": f"{R['UR']:.3f}", "Result": _ok(R["ok"])}
              for i, (p, R) in enumerate(zip(pipes, results))])
    if all(R["ok"] for R in results):
        st.success("All pipe lines pass the velocity and capacity checks.")
    else:
        st.warning("One or more pipe lines fail a check — see the messages under each pipe line.")

    # ---------------- 5. PDF + project link ----------------
    st.subheader("5. PDF report & saved project")
    pdf_name = drainage_pdf_filename(project_title, site)
    if st.button("Generate PDF report", key="dr_gen_pdf"):
        with st.spinner("Preparing the calculation sheet..."):
            path = drainage_pdf(info, pipes, results, pdf_name, site)
        with open(path, "rb") as f:
            st.download_button("Download PDF report", f, file_name=pdf_name, mime="application/pdf",
                               key="dr_dl_pdf")
    project_link_section(pdf_name[:-4], "", "dr_base_url", noun="drainage design app")


def _show_pipe(i, inp, R):
    for w in R["warnings"]:
        st.warning(w)
    st.progress(min(max(R["UR"], 0.0), 1.0), text=f"Utilisation ratio {R['UR']:.3f}   (limit {inp.ur_max:g})")
    rows = [
        ("Design flow Q = C I A / 360", f"{inp.C:g} × {inp.intensity:g} × {R['A_ha']:.4f} ha / 360 = "
                                        f"**{R['Q']:.4f} m³/s**"),
        ("Pipe area Ap / hydraulic radius R", f"{R['Ap']:.4f} m² / {R['R']:.4f} m"),
        ("Velocity V (Manning)", f"{R['V']:.2f} m/s   (limits {inp.v_min:g} to {inp.v_max:g})   {_ok(R['v_ok'])}"),
        ("Pipe capacity Qcap", f"{R['Qcap']:.4f} m³/s"),
        ("Required flow area Areq = Q / V", f"{R['A_req']:.4f} m²"),
        ("Utilisation ratio UR = Areq / Ap", f"{R['UR']:.3f}   (limit {inp.ur_max:g})   {_ok(R['ur_ok'])}"),
        ("Gradient range for the velocity limits", f"{R['s_min']:.2f} % to {R['s_max']:.2f} %"),
    ]
    st.table([{"Item": a, "Result": b} for a, b in rows])
    if R["suggest"]:
        st.caption(f"Smallest standard diameter that passes at this gradient: **{R['suggest']} mm**.")
    else:
        st.caption("No standard diameter passes at this gradient — try a different gradient.")
    with st.expander("Other pipe sizes at this gradient"):
        st.table([{"D (mm)": t["dia"], "V (m/s)": f"{t['V']:.2f}", "Qcap (m³/s)": f"{t['Qcap']:.4f}",
                   "UR": f"{t['UR']:.3f}", "Result": _ok(t["ok"])} for t in R["table"]])
    with st.expander("Sketches"):
        c1, c2 = st.columns(2)
        with c1:
            _fig_show(lambda ax: sk_pipe_section(ax, inp, R))
        with c2:
            _fig_show(lambda ax: sk_pipe_profile(ax, inp, R), w=3.6)
