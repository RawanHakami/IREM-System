"""IREM System - officer dashboard (FR10, FR11):   python -m streamlit run app.py
Then the dashboard opens in the browser (login: officer / irem-demo).
Look & colors: static/style.css + .streamlit/config.toml
"""
from pathlib import Path

import sqlite3

import altair as alt
import pandas as pd
import streamlit as st

import config
from dashboard import Dashboard
from database import validate_sign_up
from irem_system import IREM_System

BASE_DIR = Path(__file__).resolve().parent
st.set_page_config(page_title="IREM System | Intelligent Road Exit Management System", page_icon="🚦", layout="wide")
st.html(f"<style>{(BASE_DIR / 'static' / 'style.css').read_text(encoding='utf-8')}</style>")


@st.cache_resource
def get_system():
    return IREM_System()          # one shared system: camera + AI + barrier + database


irem = get_system()
dashboard = Dashboard()
ss = st.session_state
for key, value in {"officer": None, "monitoring": False, "manual": False,
                   "page": "Dashboard", "notice": None, "big_camera": False}.items():
    ss.setdefault(key, value)


# ---------------- FR9: officer login with secure credentials ----------------
def login_page():
    with st.container(key="login-page"):
        form_col, logo_col = st.columns(2, gap=None, vertical_alignment="center")
        with form_col:
            with st.container(key="login-form-shell"):
                with st.container(key="login-form-card"):
                    st.markdown("## Welcome Back")
                    sign_in_tab, sign_up_tab = st.tabs(["Sign in", "Create account"])
                    with sign_in_tab:
                        sign_in_form()
                    with sign_up_tab:
                        sign_up_form()
        with logo_col:
            with st.container(key="login-brand-shell"):
                logo = find_logo()
                if logo:
                    st.image(str(logo), width="stretch")
                else:                                  # no image in assets/ -> show the title
                    st.markdown("# IREM System")
                    st.write("Intelligent Road Exit Management System")


def find_logo():
    """Logo image in the assets folder (any name: .png / .jpg / .jpeg)."""
    images = sorted(p for p in (BASE_DIR / "assets").glob("*")
                    if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    return next((p for p in images if p.stem.lower().startswith("irem_logo")), images[0] if images else None)


def sign_in_form():
    """Any registered officer signs in - the account is checked in the database."""
    with st.form("login_form", border=False):
        username = st.text_input("User ID", placeholder="Enter your user ID", icon=":material/person:")
        password = st.text_input("Password", placeholder="Enter your password", type="password", icon=":material/lock:")
        submitted = st.form_submit_button("Sign in", type="primary", width="stretch")
    if submitted:
        try:
            officer = irem.db.checkLogin(username.strip(), password)
        except sqlite3.Error:                          # SPECIFIC: database file locked / damaged
            st.error("Server / database error, please try again later.")
            return
        if officer:
            ss.officer = officer
            irem.db.logAction(officer["officerID"], "LOGIN")
            st.rerun()
        st.error("Incorrect user ID or password.")


def add_officer(username, password, email):
    try:
        return irem.db.addOfficer(username, password, email)
    except sqlite3.Error:                              # SPECIFIC: database file locked / damaged
        st.error("Server / database error, please try again later.")
        return None


def sign_up_form():
    """A new officer creates an account - saved in the TrafficOfficer table (hashed password)."""
    with st.form("signup_form", border=False, clear_on_submit=True):
        username = st.text_input("User ID", placeholder="Choose a user ID", icon=":material/person:")
        email = st.text_input("Email", placeholder="name@example.com", icon=":material/mail:")
        password = st.text_input("Password", placeholder="At least 6 characters", type="password", icon=":material/lock:")
        confirm = st.text_input("Confirm password", placeholder="Repeat the password", type="password", icon=":material/lock:")
        submitted = st.form_submit_button("Create account", type="primary", width="stretch")
    if submitted:
        username, email = username.strip(), email.strip()
        problem = validate_sign_up(username, email, password, confirm)   # invalid input check
        if problem:
            st.error(problem)
        else:
            created = add_officer(username, password, email)     # None = database error (already shown)
            if created:
                st.success("Account created - you can sign in now.")
            elif created is False:
                st.error("This user ID already exists - choose another one or sign in.")


def sign_out():
    irem.stop()
    ss.officer, ss.monitoring = None, False


# ---------------- start / stop monitoring (camera + barrier) ----------------
def on_monitoring_change():
    if ss.monitoring:
        irem.barrier.connect()                     # if missing -> "Arduino not connected" alert
        if not irem.camera.connect():
            ss.monitoring = False
            ss.notice = ("error", "Camera is not connected - check the USB cable and CAMERA_INDEX in config.py.")
    else:
        irem.stop()


# ---------------- FR11: officer opens / closes the barrier manually ----------------
def manual_command(command):
    ss.manual, irem.mode = True, "MANUAL"          # pause the AI decisions
    ok = irem.sendCommand(command, source="OFFICER")
    irem.db.logAction(ss.officer["officerID"], command)
    ss.notice = (("success", f"Barrier {irem.barrier.currentStatus} - confirmed by Arduino") if ok else
                 ("error", f"Barrier (Arduino) is not connected - {irem.barrier.lastConfirmation}"))


def on_manual_change():
    irem.mode = "MANUAL" if ss.manual else "AUTO"   # off = give control back to the AI


# ---------------- FR10: alerts on the dashboard ----------------
def current_alerts():
    return dashboard.showAlerts(irem.camera.status, irem.barrier.isConnected(), irem.barrier.lastConfirmation,
                                irem.currentTrafficLevel, ss.monitoring, irem.lastError)


def show_alerts():
    if ss.notice:
        kind, text = ss.notice
        if kind == "success":
            st.success(text)
        else:
            st.error(text)
        ss.notice = None
    for alert in current_alerts():
        st.warning(alert)


def barrier_status():
    return irem.barrier.currentStatus.title() if irem.barrier.isConnected() else "Not connected"


# ---------------- FR10: view and monitor the traffic status ----------------
def dashboard_page():
    if ss.monitoring:
        irem.run()                                 # one cycle: image -> AI -> decision -> barrier
    show_alerts()

    # top cards: total analyses today, not congested, congested, barrier status, mode
    st.html(dashboard.showStatusCards(irem.db.getStats(), barrier_status(), irem.barrier.barrierID,
                                      "Manual" if ss.manual else "Automatic"))

    if ss.big_camera:                              # enlarged camera: full width on top
        camera_card()
    left, right = st.columns([1, 0.92], gap="medium")
    with left:
        if not ss.big_camera:
            camera_card()
        # latest decisions (FR8)
        st.html(dashboard.showReportTable(irem.db.getReport(5)))

    with right:
        # FR11: barrier control - the officer can open / close the exit manually
        with st.container(border=True, key="barrier-card"):
            st.subheader("Barrier control")
            st.html(dashboard.showBarrierStatus(irem.barrier.barrierID, barrier_status()))
            st.caption("Manual commands switch the system to officer control.")
            st.toggle("Manual override", key="manual", on_change=on_manual_change,
                      help="Off = the AI opens/closes the exit automatically.")
            open_col, close_col = st.columns(2)
            open_col.button("Open exit", type="primary", width="stretch", on_click=manual_command, args=("OPEN",))
            close_col.button("Close exit", width="stretch", on_click=manual_command, args=("CLOSE",))
            st.caption(f"Last command: {irem.lastCommand or '-'}")

        # vehicle count chart with the congestion threshold line
        with st.container(border=True, key="chart-card"):
            st.html('<h3 class="teal-title">Vehicle Count <small>· last 20 readings</small></h3>'
                    '<div class="legend"><span class="box"></span>Vehicles<span class="dash"></span>Threshold</div>')
            history = irem.db.retrieveData(20)
            if history:
                st.altair_chart(vehicle_chart(history[::-1]))
            else:
                st.caption("Traffic history will appear after monitoring starts.")


def camera_card():
    """Live camera image + camera information. The button enlarges / shrinks the camera."""
    with st.container(border=True, key="camera-card"):
        st.html(dashboard.showLiveStatus(irem.image, irem.camera, irem.vehicleCount, big=ss.big_camera))
        st.button(":material/close_fullscreen: Minimize camera" if ss.big_camera else ":material/open_in_full: Enlarge camera",
                  key="enlarge", type="tertiary", on_click=lambda: ss.update(big_camera=not ss.big_camera))


def vehicle_chart(rows):
    data = pd.DataFrame(rows)
    data["Time"] = data["timestamp"].str[-8:]
    line = alt.Chart(data).mark_line(color="#1f6f5c", point=alt.OverlayMarkDef(color="#1f6f5c", size=40)).encode(
        x=alt.X("Time:N", sort=None, title=None, axis=alt.Axis(labelAngle=-45)),
        y=alt.Y("vehicleCount:Q", title=None, scale=alt.Scale(domainMin=0)))
    threshold = alt.Chart(pd.DataFrame({"y": [irem.congestionThreshold]})).mark_rule(
        color="#b0362b", strokeDash=[6, 4]).encode(y="y:Q")
    return (line + threshold).properties(height=260)


# ---------------- FR8: stored traffic data -> reports ----------------
def history_page():
    st.subheader("Reports & history")
    st.caption("Stored traffic decisions")
    rows = irem.db.getReport(1000)
    if not rows:
        st.info("No records yet. Start monitoring from the dashboard first.")
        return
    table = pd.DataFrame([{"Exit": f"EX-{chr(64 + (r['barrierID'] or 1))}", "Camera ID": config.CAMERA_ID,
                           "Vehicles": r["vehicleCount"], "Status": r["analysisResult"],
                           "Decision": r["decision"].title(),
                           "Source": "Auto (AI)" if r["source"] == "AUTO" else "Officer",
                           "Date & Time": r["timestamp"]} for r in rows])
    if ss.get("search"):                                       # search box in the header
        match = table.astype(str).apply(lambda col: col.str.contains(ss.search, case=False, regex=False))
        table = table[match.any(axis=1)]
    st.dataframe(table, hide_index=True, width="stretch")
    st.download_button("Download CSV", table.to_csv(index=False).encode("utf-8-sig"),
                       file_name="irem_traffic_history.csv", mime="text/csv")


# ---------------- page layout ----------------
def main():
    if ss.officer is None:
        login_page()
        return

    with st.sidebar:
        st.html('<div class="brand"><h1>IREM</h1><p>Intelligent Road Exit Management System</p></div>')
        for page in ("Dashboard", "Reports & History"):
            if st.button(page, key=f"nav_{page}", width="stretch",
                         type="primary" if ss.page == page else "secondary"):
                ss.page = page
                st.rerun()

    header, search, bell, user_badge = st.columns([2.6, 1.1, 0.25, 0.3], vertical_alignment="center")
    with header:
        st.title("IREM System")
        if ss.page == "Dashboard":
            st.toggle("Start monitoring", key="monitoring", on_change=on_monitoring_change,
                      help=f"Capture and analyze a camera image every {config.ANALYSIS_INTERVAL} seconds.")
    with search:
        st.text_input("Search", key="search", placeholder="Search exit or camera ID...",
                      label_visibility="collapsed", on_change=lambda: ss.update(page="Reports & History"))
    with bell:
        alerts = current_alerts()
        with st.popover(":material/notifications:", key="bell"):
            for alert in alerts or ["No alerts - everything is working."]:
                st.write(alert)
    with user_badge:
        with st.popover(ss.officer["username"][:2].upper(), key="officer_account"):
            with st.container(key="profile_menu_panel", gap=None):
                st.markdown(f"### {ss.officer['username']}")
                st.divider()
                st.button("Sign Out", icon=":material/logout:", type="tertiary", width="stretch",
                          key="profile_logout", on_click=sign_out)

    if ss.page == "Dashboard":
        # refresh the dashboard every ANALYSIS_INTERVAL seconds while monitoring
        st.fragment(dashboard_page, run_every=config.ANALYSIS_INTERVAL if ss.monitoring else None)()
    else:
        history_page()


main()
