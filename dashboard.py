"""Dashboard class - builds the dashboard cards (HTML) for the traffic officer (FR10)."""
import base64
from html import escape

import cv2


def exit_name(barrier_id):
    return f"EX-{chr(64 + barrier_id)}"          # 1 -> EX-A, 2 -> EX-B ...


def pill(text, kind):
    return f'<span class="pill {kind}">{escape(str(text))}</span>'


class Dashboard:
    # ---------- top row: 5 status cards ----------
    def showStatusCards(self, stats, barrier_status, barrier_id, mode):
        total = stats["total"] or 0
        percent = lambda n: f"{round(100 * n / total)}% of total" if total else "0% of total"
        barrier_class = "red" if barrier_status == "Closed" else "green" if barrier_status == "Open" else ""
        return f"""
        <div class="cards">
          <div class="card dark"><p>Total Analyses</p><h2>{total}</h2><small>Today</small></div>
          <div class="card"><p>Not Congested</p><h2 class="green">{stats['normal'] or 0}</h2>
               <small>{percent(stats['normal'] or 0)}</small></div>
          <div class="card"><p>Congested</p><h2 class="red">{stats['congested'] or 0}</h2>
               <small>{percent(stats['congested'] or 0)}</small></div>
          <div class="card"><p>Barrier Status</p><h2 class="{barrier_class}">{barrier_status}</h2>
               <small>Exit {exit_name(barrier_id)}</small></div>
          <div class="card"><p>Mode</p><div class="mode-box">{mode}</div></div>
        </div>"""

    # ---------- live camera image + camera information ----------
    def showLiveStatus(self, image, camera, vehicle_count, big=False):
        exit_id = exit_name(camera.cameraID)
        time = (camera.timestamp or "")[-8:]
        if image is not None:
            ok, jpg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 80])
            picture = f'<img src="data:image/jpeg;base64,{base64.b64encode(jpg).decode()}">'
            overlay = (f'<div class="live"><span class="pill live-red">LIVE</span> {time}</div>'
                       f'<div class="cam-label">Camera {camera.cameraID} · Exit {exit_id[-1]} · '
                       f'{vehicle_count} vehicles detected</div>')
        else:
            picture, overlay = '<div class="no-image">Press Start monitoring to show the camera</div>', ""
        online = pill("Online", "teal") if camera.status == "Connected" else pill("Offline", "red-soft")
        return f"""
        <div>
          <h3 class="teal-title">Live Camera</h3>
          <div class="cam-row{' big' if big else ''}">
            <div class="cam-view">{picture}{overlay}</div>
            <div class="cam-info">
              <p>Camera</p><h4>Camera {camera.cameraID} · Exit {exit_id[-1]}</h4>{online}
              <p>Last frame received</p><b>{time or '—'}</b>
              <p>Vehicles detected</p><b>{vehicle_count}</b>
            </div>
          </div>
        </div>"""

    # ---------- barrier ID + status ----------
    def showBarrierStatus(self, barrier_id, barrier_status):
        kind = "danger" if barrier_status == "Closed" else "teal" if barrier_status == "Open" else "grey"
        return f"""
        <div class="exit-box">
          <div><p>Exit ID</p><h2>{exit_name(barrier_id)}</h2></div>
          <div class="exit-status"><span>Barrier status</span>{pill(barrier_status, kind)}</div>
        </div>"""

    # ---------- reports & history table (FR8) ----------
    def showReportTable(self, rows):
        if not rows:
            body = '<tr><td colspan="6" class="empty">Decisions will appear after monitoring starts.</td></tr>'
        else:
            body = "".join(
                f"<tr><td>{exit_name(r['barrierID'] or 1)}</td><td>{r['vehicleCount'] if r['vehicleCount'] is not None else '—'}</td>"
                f"<td>{pill(r['analysisResult'], 'red-soft' if r['analysisResult'] == 'Congested' else 'teal')}</td>"
                f"<td>{r['decision'].title()}</td>"
                f"<td>{pill('Auto (AI)' if r['source'] == 'AUTO' else 'Officer', 'grey')}</td>"
                f"<td>{r['timestamp']}</td></tr>" for r in rows)
        return f"""
        <div class="panel teal-border">
          <h3 class="teal-title">Reports &amp; History</h3>
          <table class="report"><tr><th>Exit</th><th>Vehicles</th><th>Status</th><th>Decision</th>
          <th>Source</th><th>Date &amp; Time</th></tr>{body}</table>
        </div>"""

    # ---------- alerts ----------
    def showAlerts(self, camera_status, barrier_connected, barrier_message, level, monitoring, error=None):
        alerts = [error] if error and monitoring and error != "Camera is not connected." else []
        if monitoring and camera_status != "Connected":
            alerts.append("Camera is not connected.")
        if monitoring and not barrier_connected:
            alerts.append(f"Barrier (Arduino) is not connected - {barrier_message}")
        if level == "Congested":
            alerts.append("Congestion detected - the exit is closing.")
        return alerts
