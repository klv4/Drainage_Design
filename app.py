"""
Infras Engineering Solutions — storm water drainage design
-----------------------------------------------------------
Rational Method + Manning's equation, pipe flowing full. One page: project details, design criteria,
any number of pipe lines, a summary, a PDF calculation sheet and a project link.

Run locally:
    pip install -r requirements.txt
    streamlit run app.py

Keep these files in the SAME folder:
    app.py  version.py  ui_common.py  drainage_ui.py  drainage_design.py  calc_sheet.py  common.py  logo.png
"""

import base64
import os

import streamlit as st

st.set_page_config(page_title="Infras Engineering — Drainage Design", page_icon="💧", layout="centered")

import ui_common                      # noqa: E402
import drainage_ui                    # noqa: E402
from common import ProjectInfo        # noqa: E402
from version import VERSION           # noqa: E402

ui_common.setup()

HERE = os.path.dirname(os.path.abspath(__file__))
CO = ProjectInfo()                    # company defaults


def _logo_b64():
    try:
        with open(os.path.join(HERE, "logo.png"), "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    except Exception:
        return ""


CSS = """
<style>
.hero{background:linear-gradient(120deg,#12324f 0%,#1F4E78 55%,#2d6da3 100%);border-radius:18px;padding:30px 32px;
      display:flex;align-items:center;justify-content:space-between;gap:24px;margin:4px 0 22px 0;
      box-shadow:0 8px 24px rgba(18,50,79,.25);}
.hero .eyebrow{letter-spacing:.18em;font-size:.72rem;font-weight:700;color:#9ec5e8;margin-bottom:6px;}
.hero h1{color:#fff;font-size:1.85rem;line-height:1.2;margin:0 0 10px 0;padding:0;font-weight:700;}
.hero p{color:#d6e6f5;margin:0;font-size:.98rem;line-height:1.5;}
.hero .logo{background:#fff;border-radius:14px;padding:14px 16px;flex:0 0 auto;box-shadow:0 4px 14px rgba(0,0,0,.18);}
.hero .logo img{height:64px;display:block;}
.steps{display:flex;gap:12px;margin:0 0 18px 0;flex-wrap:wrap;}
.step{flex:1 1 150px;background:#f3f8fd;border:1px solid #d9e4ef;border-radius:12px;padding:12px 14px;}
.step b{color:#1F4E78;display:block;font-size:.78rem;letter-spacing:.08em;margin-bottom:3px;}
.step span{color:#33465a;font-size:.86rem;}
.foot{margin-top:26px;padding-top:14px;border-top:1px solid #d9e4ef;color:#6b7c8e;font-size:.8rem;text-align:center;}
@media (max-width:640px){.hero{flex-direction:column;align-items:flex-start}}
</style>
"""


def html(block):
    """Render an HTML block with the indentation flattened (so Markdown never treats it as code)."""
    st.markdown("".join(line.strip() for line in block.splitlines()), unsafe_allow_html=True)


st.markdown(CSS, unsafe_allow_html=True)

logo = _logo_b64()
logo_html = (f'<div class="logo"><img src="data:image/png;base64,{logo}" alt="Infras Engineering Solutions"/></div>'
             if logo else "")
html(f"""
<div class="hero">
  <div>
    <div class="eyebrow">{CO.firm_name}</div>
    <h1>Storm water drainage design</h1>
    <p>Design flow from the Rational Method, pipe velocity and capacity from Manning's equation — every step shown, ready to print.</p>
  </div>
  {logo_html}
</div>
""")
html("""
<div class="steps">
  <div class="step"><b>1 · ENTER</b><span>Project details, rainfall and the pipe lines.</span></div>
  <div class="step"><b>2 · CHECK</b><span>Velocity and capacity checks update as you type.</span></div>
  <div class="step"><b>3 · PRINT</b><span>Download the PDF calculation sheet.</span></div>
  <div class="step"><b>4 · SAVE</b><span>Download a project link and reopen it later to edit.</span></div>
</div>
""")

drainage_ui.render()

html(f"""
<div class="foot">{CO.firm_name} &nbsp;·&nbsp; {CO.address} &nbsp;·&nbsp; Tel: {CO.tel} &nbsp;·&nbsp; {CO.email}<br/>Drainage design · Version {VERSION}</div>
""")
