"""
common.py
==========
Small shared helpers for the drainage design app:
  * ProjectInfo           — title-block details used by the PDF calculation sheet
  * sub()                 — turns shorthand such as Gk, fcu into proper subscripts in the PDF
  * encode/decode_project_state() — the project link (saved inputs packed into a short web token)
"""

import base64
import datetime
import json
import re
import zlib
from dataclasses import dataclass, field

import matplotlib
matplotlib.use("Agg")

# Upright (non-italic) mathtext so subscripts render cleanly in the PDF
matplotlib.rcParams['mathtext.default'] = 'regular'


def sub(txt: str) -> str:
    txt = re.sub(r'\b(n?)([GQ])k\b', r'\1$\2_{k}$', txt)
    txt = txt.replace('βvx', r'$\beta_{vx}$').replace('βvy', r'$\beta_{vy}$')
    txt = re.sub(r'\bfcu\b', r'$f_{cu}$', txt)
    txt = re.sub(r'\bfyv\b', r'$f_{yv}$', txt)
    txt = re.sub(r'\bfy\b', r'$f_{y}$', txt)
    txt = re.sub(r'\bl([xy])\b', r'$l_{\1}$', txt)
    return txt


@dataclass
class ProjectInfo:
    firm_name: str = "INFRAS ENGINEERING SOLUTIONS"
    address: str = "P.O Box 45297-00100 Nairobi"
    tel: str = "+254 723703705"
    email: str = "info@infrasengineering.com"
    logo_path: str = ""            # blank -> logo.png in the same folder
    project_title: str = ""
    checked_by: str = "Eng. S. Muiruri"
    job_no: str = ""
    calc_sheet_no: str = ""
    designer: str = ""
    date: str = field(default_factory=lambda: datetime.date.today().strftime("%d/%m/%Y"))
    revision: str = ""
    element: str = ""

    def element_text(self) -> str:
        return (self.element or "").strip().upper()


def encode_project_state(values: dict) -> str:
    raw = json.dumps(values, separators=(",", ":"), sort_keys=True, default=str).encode("utf-8")
    return base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode("ascii")


def decode_project_state(token: str) -> dict:
    token = token.strip()
    raw = zlib.decompress(base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)))
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("not a project state")
    return data
