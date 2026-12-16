"""
ui_common.py
=============
Helpers for the drainage design page:
  * W()  — every input widget goes through it so the value can be saved in the project link
           and the widget can be pre-filled when a saved project is opened.
  * setup() — called once at the top of every run (reads the ?p=... project link).
  * project_link_section() — the "Save this project" download button (.html link file).
"""

import datetime

import streamlit as st

from common import encode_project_state, decode_project_state

VERSION = 1          # project-link format version


def setup():
    ss = st.session_state
    ss.setdefault("_loaded", {})
    ss["_reg_prev"] = ss.get("_reg", {})
    ss["_reg"] = {}
    tok = st.query_params.get("p")
    if tok and ss.get("_p_used") != tok:
        try:
            state = decode_project_state(tok)
            ss["_p_used"] = tok
            st.query_params.clear()
            if state.get("_v") == VERSION:
                ss["_loaded"] = state
            else:
                st.warning("This project link was saved by a different version of the app, so it cannot be "
                           "reopened. Please enter the project again and save a new link.")
        except Exception:
            st.error("This project link could not be read — it may be incomplete or damaged.")


def W(where, kind, label, *args, key=None, **kw):
    """Create an input widget (text_input, number_input, checkbox, selectbox, radio, date_input),
    remember its key for saving, and pre-fill it from a loaded project."""
    if key is not None and not kw.get("disabled"):
        st.session_state["_reg"][key] = kind
        loaded = st.session_state["_loaded"]
        if key in loaded:
            v = loaded[key]
            if kind in ("text_input", "number_input", "checkbox"):
                kw["value"] = v
            elif kind == "date_input":
                kw["value"] = datetime.date.fromisoformat(v)
            elif kind in ("selectbox", "radio"):
                opts = list(kw.get("options", args[0] if args else []))
                if v in opts:
                    kw["index"] = opts.index(v)
    return getattr(where, kind)(label, *args, key=key, **kw)


def collect_values(tab=None):
    out = {}
    for k in st.session_state["_reg"]:
        if k in st.session_state:
            v = st.session_state[k]
            out[k] = v.isoformat() if isinstance(v, datetime.date) else v
    out["_v"] = VERSION
    if tab:
        out["_tab"] = tab
    return out


def detect_base_url():
    try:
        u = st.context.url
        if u:
            return str(u).split("?")[0].rstrip("/")
    except Exception:
        pass
    try:
        host = st.context.headers.get("Host", "")
        if host:
            return ("http://" if host.startswith(("localhost", "127.")) else "https://") + host
    except Exception:
        pass
    return ""


def project_link_section(stem, tab, base_key, noun="app"):
    """'Save this project' block: one .html link file that reopens the app with all inputs filled in."""
    st.subheader("Save this project")
    st.caption("Download a link file: opening it later reopens this app with all your inputs filled in, "
               "ready to edit.")
    values = collect_values(tab)
    base = st.text_input("Your app's web address (used inside the link)", value=detect_base_url(), key=base_key,
                         placeholder="https://your-app.streamlit.app")
    if base.strip():
        url = f"{base.strip().rstrip('/')}/?p={encode_project_state(values)}"
        st.download_button(
            "Download project link (.html)",
            f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={url}">'
            f'<title>{stem}</title><p><a href="{url}">Open {stem} in the {noun}</a></p>',
            file_name=f"{stem} (open in app).html", mime="text/html", key=base_key + "_dl")
        if len(url) > 6000:
            st.warning("This project is large, so the link may be too long for some browsers.")
    else:
        st.info("Type your app's web address above to create a clickable project link.")
