"""
Unity Homes — storm water drainage design
------------------------------------------
Rational Method + Manning's equation, as in the Unity Homes SMath worksheet. Fill in the title block and the
pipe lines (same drop-downs as the worksheet), check the results, download the PDF calculation sheets.

Run locally:
    pip install -r requirements.txt
    streamlit run app.py

Keep these files in the SAME folder:
    app.py  version.py  ui_common.py  common.py  drainage_ui.py  drainage_design.py  smath_sheet.py  fonts/
    (optional) logo.png — a Unity Homes logo, shown in the app header and the PDF title block
"""

import base64
import os

import streamlit as st

st.set_page_config(page_title="Unity Homes — Drainage Design", page_icon="💧", layout="centered")

import ui_common                      # noqa: E402
import drainage_ui                    # noqa: E402
from version import VERSION           # noqa: E402

ui_common.setup()
HERE = os.path.dirname(os.path.abspath(__file__))


def _logo_b64():
    try:
        with open(os.path.join(HERE, "logo.png"), "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    except Exception:
        return ""


logo = _logo_b64()
logo_html = f'<img src="data:image/png;base64,{logo}" style="height:56px;float:right" alt="Unity Homes"/>' if logo else ""
st.markdown(
    "<style>.uh-eyebrow{letter-spacing:.2em;font-size:.75rem;font-weight:700;color:#555;margin-bottom:2px;}"
    ".uh-title{font-family:Arial,Helvetica,sans-serif;font-size:1.9rem;font-weight:700;color:#000;margin:0;}"
    ".uh-rule{border:0;border-top:3px solid #ff0000;margin:8px 0 10px 0;width:90px;}"
    ".uh-sub{color:#333;font-size:.95rem;margin-bottom:14px;}"
    ".uh-foot{margin-top:26px;padding-top:12px;border-top:1px solid #ccc;color:#666;font-size:.8rem;text-align:center;}"
    "</style>"
    f'<div>{logo_html}<div class="uh-eyebrow">UNITY HOMES</div><div class="uh-title">Storm water drainage design</div>'
    '<hr class="uh-rule"/><div class="uh-sub">Design flow from the Rational Method, pipe velocity and capacity from '
    "Manning's equation — the same calculation, drop-downs and checks as the Unity Homes SMath worksheet.</div></div>",
    unsafe_allow_html=True)

drainage_ui.render()

st.markdown(f'<div class="uh-foot">Unity Homes &nbsp;·&nbsp; Storm water drainage design &nbsp;·&nbsp; Version {VERSION}</div>',
            unsafe_allow_html=True)
