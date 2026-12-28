import sqlite3, qrcode, io, base64, socket, os, json
from qrcode.constants import ERROR_CORRECT_M
from datetime import datetime
from flask import Flask, request, redirect, url_for, abort, render_template, Response, session

app = Flask(__name__)
app.secret_key = "access_education_secret_key_2026"
DB = "receipts.db"
ADMIN_PASS = "admin123"
ALLOWED_IPS = ["127.0.0.1", "192.168.1.21"]

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

LOCAL_IP = get_local_ip()

def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS receipts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, eng_date TEXT, student_name TEXT, phone TEXT, email TEXT,
        total_amount REAL, payment_method TEXT, paid_by TEXT,
        received_by TEXT, receipt_no TEXT UNIQUE, created_at TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        date TEXT,
        status TEXT,
        remark TEXT,
        FOREIGN KEY(student_id) REFERENCES receipts(id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS holidays (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bs_date TEXT UNIQUE,
        title TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS login_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ip TEXT, device TEXT, login_time TEXT, status TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS blocked_ips (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ip TEXT UNIQUE, blocked_at TEXT)""")
    conn.commit(); conn.close()

init_db()

def get_db():
    conn = sqlite3.connect(DB); conn.row_factory = sqlite3.Row; return conn

def make_qr(url):
    qr = qrcode.QRCode(version=1, error_correction=ERROR_CORRECT_M, box_size=10, border=2)
    qr.add_data(url); qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO(); img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()

def gen_receipt_no(conn):
    year = datetime.now().strftime("%Y")
    cnt = conn.execute("SELECT COUNT(*) FROM receipts WHERE receipt_no LIKE ?", (f"IELTS-{year}-%",)).fetchone()[0] + 1
    return f"IELTS-{year}-{cnt:03d}"

def login_required(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    blocked_mode = False
    if request.method == "POST":
        ip = request.remote_addr
        device = request.headers.get("User-Agent", "Unknown")
        conn = get_db()
        blocked = conn.execute("SELECT * FROM blocked_ips WHERE ip=?", (ip,)).fetchone()
        if blocked:
            conn.close()
            blocked_mode = True
            error = f"🚫 Yo IP ({ip}) BLOCKED chha! Access denied. Page close garidai chha..."
            # session clear
            session.clear()
        elif request.form.get("password") == ADMIN_PASS:
            session["admin"] = True
            session["device"] = device
            session["ip"] = ip
            session["login_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn.execute("INSERT INTO login_logs (ip, device, login_time, status) VALUES (?,?,?,?)",
                (ip, device, session["login_time"], "SUCCESS"))
            conn.commit(); conn.close()
            return redirect(url_for("index"))
        else:
            conn.execute("INSERT INTO login_logs (ip, device, login_time, status) VALUES (?,?,?,?)",
                (ip, device, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "FAILED"))
            conn.commit(); conn.close()
            error = "Galat password! Feri try gara."
        if blocked:
            conn.close()

    err_html = f'<div class="err">{error}</div>' if error else ''
    close_script = "<script>setTimeout(function(){ window.close(); }, 3000);</script>" if blocked_mode else ""
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Admin Login — Access Education Network</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="icon" type="image/png" href="/static/logo.png">
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
      font-family: 'Segoe UI', Arial, sans-serif;
      min-height: 100vh;
      display: flex; align-items: center; justify-content: center;
      background: linear-gradient(135deg, #0f172a, #1e3a8a, #7f1d3a);
      background-size: 400% 400%;
      animation: bgMove 15s ease infinite;
      overflow: hidden;
      position: relative;
    }}
    @keyframes bgMove {{
      0% {{ background-position: 0% 50%; }}
      50% {{ background-position: 100% 50%; }}
      100% {{ background-position: 0% 50%; }}
    }}

    /* ===== CUTE CARTOON CHARACTERS (2 ota) ===== */
    .cartoon {{
      position: fixed;
      width: 170px; height: 170px;
      cursor: grab;
      z-index: 3;
      filter: drop-shadow(0 12px 24px rgba(0,0,0,0.5));
    }}
    .cartoon:active {{ cursor: grabbing; }}
    .cartoon svg {{ width: 100%; height: 100%; }}
    .cartoon1 {{ top: 18%; left: 14%; }}
    .cartoon2 {{ top: 58%; right: 14%; width: 190px; height: 190px; }}

    .login-card {{
      background: rgba(255,255,255,0.96);
      padding: 40px 36px;
      border-radius: 20px;
      box-shadow: 0 25px 60px rgba(0,0,0,0.45);
      width: 100%; max-width: 380px;
      animation: slideUp 0.7s cubic-bezier(0.16, 1, 0.3, 1);
      backdrop-filter: blur(10px);
      z-index: 5; position: relative;
    }}
    @keyframes slideUp {{
      from {{ opacity: 0; transform: translateY(40px) scale(0.95); }}
      to {{ opacity: 1; transform: translateY(0) scale(1); }}
    }}
    .logo-area {{ text-align: center; margin-bottom: 22px; }}
    .logo-area img {{ height: 60px; animation: float 3s ease-in-out infinite; }}
    @keyframes float {{
      0%, 100% {{ transform: translateY(0); }}
      50% {{ transform: translateY(-6px); }}
    }}
    h2 {{ text-align: center; color: #1e293b; margin-bottom: 6px; font-size: 22px; }}
    .sub {{ text-align: center; color: #64748b; font-size: 13px; margin-bottom: 22px; }}
    .input-group {{ position: relative; margin-bottom: 18px; }}
    .input-group input {{
      width: 100%; padding: 14px 44px 14px 14px;
      border: 2px solid #e2e8f0; border-radius: 10px;
      font-size: 15px; transition: all 0.3s; outline: none; background: #f8fafc;
    }}
    .input-group input:focus {{
      border-color: #2563eb; background: #fff;
      box-shadow: 0 0 0 4px rgba(37,99,235,0.15);
    }}
    .toggle-eye {{
      position: absolute; right: 14px; top: 50%;
      transform: translateY(-50%); cursor: pointer; font-size: 18px; user-select: none;
    }}
    button {{
      width: 100%; padding: 14px;
      background: linear-gradient(135deg, #2563eb, #7f1d3a);
      color: #fff; border: 0; border-radius: 10px;
      font-size: 15px; font-weight: bold; cursor: pointer;
      transition: all 0.3s;
    }}
    button:hover {{ transform: translateY(-2px); box-shadow: 0 10px 25px rgba(37,99,235,0.4); }}
    .err {{
      color: #dc2626; font-size: 13px; text-align: center;
      margin-bottom: 14px; padding: 10px; background: #fef2f2;
      border-radius: 8px; font-weight: bold;
      animation: shake 0.4s;
    }}
    @keyframes shake {{
      0%, 100% {{ transform: translateX(0); }}
      25% {{ transform: translateX(-6px); }}
      75% {{ transform: translateX(6px); }}
    }}
  </style>
</head>
<body>

  <div class="cartoon cartoon1" id="cartoon1">
    <svg viewBox="0 0 100 100">
      <!-- Body -->
      <ellipse cx="50" cy="95" rx="22" ry="18" fill="#2563eb"/>
      <!-- Head -->
      <circle cx="50" cy="50" r="32" fill="#fde68a" stroke="#1e293b" stroke-width="3"/>
      <!-- Hair tuft -->
      <path d="M32 28 Q42 12 55 24 Q48 20 40 30 Z" fill="#7c3aed"/>
      <!-- Eyes (closed default) -->
      <g id="eyeGroup1">
        <circle cx="38" cy="48" r="7" fill="#fff" stroke="#1e293b" stroke-width="2"/>
        <circle cx="62" cy="48" r="7" fill="#fff" stroke="#1e293b" stroke-width="2"/>
        <circle id="pupilL1" cx="38" cy="48" r="3.5" fill="#1e293b"/>
        <circle id="pupilR1" cx="62" cy="48" r="3.5" fill="#1e293b"/>
        <circle cx="36" cy="46" r="1.2" fill="#fff"/>
        <circle cx="60" cy="46" r="1.2" fill="#fff"/>
      </g>
      <!-- Closed eyes (hidden initially) -->
      <g id="closedEye1" style="display:none">
        <path d="M31 48 Q38 54 45 48" stroke="#1e293b" stroke-width="3" fill="none" stroke-linecap="round"/>
        <path d="M55 48 Q62 54 69 48" stroke="#1e293b" stroke-width="3" fill="none" stroke-linecap="round"/>
      </g>
      <!-- Blush -->
      <circle cx="28" cy="58" r="4" fill="#fca5a5" opacity="0.7"/>
      <circle cx="72" cy="58" r="4" fill="#fca5a5" opacity="0.7"/>
      <!-- Smile -->
      <path d="M40 64 Q50 73 60 64" stroke="#1e293b" stroke-width="3" fill="none" stroke-linecap="round"/>
    </svg>
  </div>

  <div class="cartoon cartoon2" id="cartoon2">
    <svg viewBox="0 0 100 100">
      <ellipse cx="50" cy="95" rx="22" ry="18" fill="#16a34a"/>
      <circle cx="50" cy="50" r="32" fill="#bfdbfe" stroke="#1e293b" stroke-width="3"/>
      <path d="M30 30 Q45 10 60 28 Q50 20 40 32 Z" fill="#f59e0b"/>
      <g id="eyeGroup2">
        <circle cx="38" cy="48" r="7" fill="#fff" stroke="#1e293b" stroke-width="2"/>
        <circle cx="62" cy="48" r="7" fill="#fff" stroke="#1e293b" stroke-width="2"/>
        <circle id="pupilL2" cx="38" cy="48" r="3.5" fill="#1e293b"/>
        <circle id="pupilR2" cx="62" cy="48" r="3.5" fill="#1e293b"/>
        <circle cx="36" cy="46" r="1.2" fill="#fff"/>
        <circle cx="60" cy="46" r="1.2" fill="#fff"/>
      </g>
      <g id="closedEye2" style="display:none">
        <path d="M31 48 Q38 54 45 48" stroke="#1e293b" stroke-width="3" fill="none" stroke-linecap="round"/>
        <path d="M55 48 Q62 54 69 48" stroke="#1e293b" stroke-width="3" fill="none" stroke-linecap="round"/>
      </g>
      <circle cx="28" cy="58" r="4" fill="#fca5a5" opacity="0.7"/>
      <circle cx="72" cy="58" r="4" fill="#fca5a5" opacity="0.7"/>
      <path d="M40 64 Q50 73 60 64" stroke="#1e293b" stroke-width="3" fill="none" stroke-linecap="round"/>
    </svg>
  </div>

  <div class="login-card">
    <div class="logo-area"><img src="/static/logo.png" alt="Logo"></div>
    <h2>Admin Login</h2>
    <div class="sub">Access Education Network — IELTS Payment</div>
    {err_html}
    <form method="POST">
      <div class="input-group">
        <input type="password" id="pw" name="password" placeholder="Password" required autofocus onfocus="openEyes()" onblur="closeEyes()">
        <span class="toggle-eye" id="toggleEye" onclick="togglePw()">🙈</span>
      </div>
      <button type="submit">Login</button>
    </form>
  </div>

  {close_script}

  <script>
    let pwVisible = false;
    function togglePw() {{
      const pw = document.getElementById('pw');
      pwVisible = !pwVisible;
      pw.type = pwVisible ? 'text' : 'password';
      const eye = document.getElementById('toggleEye');
      eye.textContent = pwVisible ? '👁️' : '🙈';
      if (pwVisible) openEyes(); else closeEyes();
    }}
    function openEyes() {{
      document.getElementById('eyeGroup1').style.display = 'inline';
      document.getElementById('closedEye1').style.display = 'none';
      document.getElementById('eyeGroup2').style.display = 'inline';
      document.getElementById('closedEye2').style.display = 'none';
    }}
    function closeEyes() {{
      if (pwVisible) return;
      document.getElementById('eyeGroup1').style.display = 'none';
      document.getElementById('closedEye1').style.display = 'inline';
      document.getElementById('eyeGroup2').style.display = 'none';
      document.getElementById('closedEye2').style.display = 'inline';
    }}
    // Initial eyes closed
    closeEyes();

    function setupCartoon(id, eyeGroup, closedEye, pupilL, pupilR) {{
      const el = document.getElementById(id);
      let dragging = false, offsetX = 0, offsetY = 0;
      el.addEventListener('mousedown', (e) => {{
        dragging = true;
        const rect = el.getBoundingClientRect();
        offsetX = e.clientX - (rect.left + rect.width/2);
        offsetY = e.clientY - (rect.top + rect.height/2);
      }});
      document.addEventListener('mousemove', (e) => {{
        if (dragging) {{
          const x = e.clientX - offsetX;
          const y = e.clientY - offsetY;
          el.style.left = x + 'px';
          el.style.top = y + 'px';
          el.style.right = 'auto';
          el.style.bottom = 'auto';
          el.style.transform = 'translate(-50%, -50%) scale(1.08)';
        }}
        if (eyeGroup.style.display !== 'none') {{
          const rect = el.getBoundingClientRect();
          const cx = rect.left + rect.width/2;
          const cy = rect.top + rect.height/2;
          const angle = Math.atan2(e.clientY - cy, e.clientX - cx);
          const dx = Math.cos(angle) * 4;
          const dy = Math.sin(angle) * 4;
          pupilL.setAttribute('cx', 38 + dx);
          pupilL.setAttribute('cy', 48 + dy);
          pupilR.setAttribute('cx', 62 + dx);
          pupilR.setAttribute('cy', 48 + dy);
        }}
      }});
      document.addEventListener('mouseup', () => {{
        if (dragging) {{
          dragging = false;
          el.style.transform = 'translate(-50%, -50%) scale(1)';
        }}
      }});
    }}

    setupCartoon('cartoon1', document.getElementById('eyeGroup1'), document.getElementById('closedEye1'),
                 document.getElementById('pupilL1'), document.getElementById('pupilR1'));
    setupCartoon('cartoon2', document.getElementById('eyeGroup2'), document.getElementById('closedEye2'),
                 document.getElementById('pupilL2'), document.getElementById('pupilR2'));
  </script>
</body>
</html>"""

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def index():
    conn = get_db()
    q = request.args.get("q", "").strip()
    if q:
        receipts = conn.execute("SELECT * FROM receipts WHERE student_name LIKE ? OR phone LIKE ? OR receipt_no LIKE ? ORDER BY id DESC", (f"%{q}%", f"%{q}%", f"%{q}%")).fetchall()
    else:
        receipts = conn.execute("SELECT * FROM receipts ORDER BY id DESC").fetchall()

    total_all = conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM receipts").fetchone()[0]
    today = datetime.now().strftime("%Y-%m-%d")
    total_today = conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM receipts WHERE date=?", (today,)).fetchone()[0]
    count_all = conn.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]

    total_att = conn.execute("SELECT COUNT(*) FROM attendance").fetchone()[0]
    present = conn.execute("SELECT COUNT(*) FROM attendance WHERE status='Present'").fetchone()[0]
    absent = conn.execute("SELECT COUNT(*) FROM attendance WHERE status='Absent'").fetchone()[0]
    late = conn.execute("SELECT COUNT(*) FROM attendance WHERE status='Late'").fetchone()[0]

    holidays = conn.execute("SELECT * FROM holidays ORDER BY bs_date").fetchall()
    holidays_json = json.dumps({h["bs_date"]: h["title"] for h in holidays})

    logs = conn.execute("SELECT * FROM login_logs ORDER BY id DESC LIMIT 30").fetchall()
    blocked_ips = conn.execute("SELECT * FROM blocked_ips ORDER BY id DESC").fetchall()

    view_id = request.args.get("view")
    active = conn.execute("SELECT * FROM receipts WHERE id=?", (view_id,)).fetchone() if view_id else (receipts[0] if receipts else None)
    qr_student = None
    if active:
        host = request.host
        scheme = "https" if "onrender.com" in host else "http"
        student_url = f"{scheme}://{host}/student/{active['id']}"
        qr_student = make_qr(student_url)
    conn.close()

    device = session.get("device", "Unknown")
    ip = session.get("ip", "Unknown")
    login_time = session.get("login_time", "Unknown")
    return render_template("dashboard.html", receipts=receipts, active=active, qr_student=qr_student,
                           today=today, q=q, total_all=total_all, total_today=total_today, count_all=count_all,
                           total_att=total_att, present=present, absent=absent, late=late,
                           device=device, ip=ip, login_time=login_time,
                           holidays=holidays, holidays_json=holidays_json, logs=logs, blocked_ips=blocked_ips)

@app.route("/holidays", methods=["POST"])
@login_required
def add_holiday():
    bs_date = request.form.get("bs_date", "").strip()
    title = request.form.get("title", "Bida").strip()
    if bs_date:
        conn = get_db()
        conn.execute("INSERT OR REPLACE INTO holidays (bs_date, title) VALUES (?, ?)", (bs_date, title))
        conn.commit(); conn.close()
    return redirect(url_for("index"))

@app.route("/holidays/delete/<int:hid>")
@login_required
def delete_holiday(hid):
    conn = get_db()
    conn.execute("DELETE FROM holidays WHERE id=?", (hid,))
    conn.commit(); conn.close()
    return redirect(url_for("index"))

@app.route("/logs/delete/<int:lid>")
@login_required
def delete_log(lid):
    conn = get_db()
    conn.execute("DELETE FROM login_logs WHERE id=?", (lid,))
    conn.commit(); conn.close()
    return redirect(request.referrer or url_for("index"))

@app.route("/logs/clear")
@login_required
def clear_logs():
    conn = get_db()
    conn.execute("DELETE FROM login_logs")
    conn.commit(); conn.close()
    return redirect(request.referrer or url_for("index"))

@app.route("/block_ip/<ip>")
@login_required
def block_ip(ip):
    conn = get_db()
    conn.execute("INSERT OR REPLACE INTO blocked_ips (ip, blocked_at) VALUES (?, ?)",
        (ip, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit(); conn.close()
    return redirect(request.referrer or url_for("index"))

@app.route("/unblock_ip/<int:bid>")
@login_required
def unblock_ip(bid):
    conn = get_db()
    conn.execute("DELETE FROM blocked_ips WHERE id=?", (bid,))
    conn.commit(); conn.close()
    return redirect(request.referrer or url_for("index"))

@app.route("/save", methods=["POST"])
@login_required
def save():
    f = request.form
    conn = get_db()
    rno = gen_receipt_no(conn)
    conn.execute("INSERT INTO receipts (date,eng_date,student_name,phone,email,total_amount,payment_method,paid_by,received_by,receipt_no,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (f.get("date"),f.get("eng_date"),f.get("student_name"),f.get("phone"),f.get("email"),f.get("total_amount"),f.get("payment_method"),f.get("paid_by"),f.get("received_by"),rno,datetime.now().isoformat()))
    conn.commit(); sid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]; conn.close()
    return redirect(url_for("index", view=sid))

@app.route("/edit/<int:rid>", methods=["GET", "POST"])
@login_required
def edit(rid):
    conn = get_db()
    r = conn.execute("SELECT * FROM receipts WHERE id=?", (rid,)).fetchone()
    if not r: conn.close(); abort(404)
    if request.method == "POST":
        f = request.form
        conn.execute("UPDATE receipts SET date=?, eng_date=?, student_name=?, phone=?, email=?, total_amount=?, payment_method=?, paid_by=?, received_by=? WHERE id=?",
            (f.get("date"),f.get("eng_date"),f.get("student_name"),f.get("phone"),f.get("email"),f.get("total_amount"),f.get("payment_method"),f.get("paid_by"),f.get("received_by"),rid))
        conn.commit(); conn.close()
        return redirect(url_for("index", view=rid))
    conn.close()
    return render_template("edit.html", r=r)

@app.route("/delete/<int:rid>")
@login_required
def delete(rid):
    conn = get_db()
    conn.execute("DELETE FROM receipts WHERE id=?", (rid,))
    conn.commit(); conn.close()
    return redirect(url_for("index"))

@app.route("/export")
@login_required
def export_csv():
    conn = get_db()
    rows = conn.execute("SELECT * FROM receipts ORDER BY id DESC").fetchall()
    conn.close()
    def generate():
        yield "Receipt No,Date (BS),English Date,Student Name,Phone,Email,Amount,Payment Method,Paid By,Received By\n"
        for r in rows:
            yield f"{r['receipt_no']},{r['date']},{r['eng_date']},{r['student_name']},{r['phone']},{r['email']},{r['total_amount']},{r['payment_method']},{r['paid_by']},{r['received_by']}\n"
    return Response(generate(), mimetype="text/csv", headers={"Content-Disposition": "attachment;filename=receipts.csv"})

@app.route("/student/<int:sid>")
def student_view(sid):
    conn = get_db()
    student = conn.execute("SELECT * FROM receipts WHERE id=?", (sid,)).fetchone()
    att = conn.execute("SELECT * FROM attendance WHERE student_id=? ORDER BY date DESC", (sid,)).fetchall()
    conn.close()
    if not student: abort(404)
    att_rows = ""
    for a in att:
        color = "#16a34a" if a["status"] == "Present" else ("#dc2626" if a["status"] == "Absent" else "#f59e0b")
        att_rows += f"<tr><td>{a['date']}</td><td style='color:{color};font-weight:bold'>{a['status']}</td><td>{a['remark'] or '-'}</td></tr>"
    if not att_rows:
        att_rows = "<tr><td colspan='3' style='text-align:center;color:#64748b'>No attendance records yet.</td></tr>"
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" type="image/png" href="/static/logo.png">
<title>Student Dashboard — {student['student_name']}</title>
<style>
  body{{font-family:'Segoe UI',Arial;margin:0;background:#eef2f7}}
  .top{{background:linear-gradient(135deg,#1e293b,#7f1d3a);color:#fff;padding:20px;text-align:center;font-weight:bold;font-size:16px}}
  .container{{max-width:700px;margin:20px auto;padding:0 16px}}
  .card{{background:#fff;padding:24px;border-radius:14px;box-shadow:0 4px 18px rgba(0,0,0,.08);margin-bottom:18px}}
  .info{{font-size:15px;line-height:1.8}}
  table{{width:100%;border-collapse:collapse;margin-top:14px;font-size:14px}}
  th,td{{border:1px solid #e2e8f0;padding:10px;text-align:left}}
  th{{background:#1e88e5;color:#fff}}
</style></head><body>
<div class="top">Access Education Network, Maharajgunj — Student Dashboard</div>
<div class="container">
  <div class="card">
    <h2>Student Info</h2>
    <div class="info">
      <b>Name:</b> {student['student_name']}<br>
      <b>Phone:</b> {student['phone']}<br>
      <b>Email:</b> {student['email']}<br>
      <b>Receipt No:</b> {student['receipt_no']}
    </div>
  </div>
  <div class="card">
    <h2>Attendance Sheet</h2>
    <table><tr><th>Date (BS)</th><th>Status</th><th>Remark</th></tr>{att_rows}</table>
  </div>
</div></body></html>"""

@app.route("/payment/<int:sid>")
def payment_view(sid):
    return student_view(sid)

@app.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance_all():
    conn = get_db()
    if request.method == "POST":
        f = request.form
        conn.execute("INSERT INTO attendance (student_id,date,status,remark) VALUES (?,?,?,?)",
            (f.get("student_id"), f.get("date"), f.get("status"), f.get("remark")))
        conn.commit(); conn.close()
        return redirect(url_for("attendance_all"))
    students = conn.execute("SELECT * FROM receipts ORDER BY student_name").fetchall()
    records = conn.execute("""SELECT a.*, r.student_name FROM attendance a
        JOIN receipts r ON a.student_id = r.id ORDER BY a.date DESC, r.student_name""").fetchall()
    holidays = conn.execute("SELECT * FROM holidays ORDER BY bs_date").fetchall()
    holidays_json = json.dumps({h["bs_date"]: h["title"] for h in holidays})
    logs = conn.execute("SELECT * FROM login_logs ORDER BY id DESC LIMIT 30").fetchall()
    blocked_ips = conn.execute("SELECT * FROM blocked_ips ORDER BY id DESC").fetchall()
    conn.close()
    student_opts = "".join([f"<option value='{s['id']}'>{s['student_name']} ({s['receipt_no']})</option>" for s in students])
    rows = ""
    for r in records:
        color = "#16a34a" if r["status"] == "Present" else ("#dc2626" if r["status"] == "Absent" else "#f59e0b")
        rows += f"<tr><td>{r['student_name']}</td><td>{r['date']}</td><td style='color:{color};font-weight:bold'>{r['status']}</td><td>{r['remark'] or '-'}</td><td><a href='/attendance/delete/{r['id']}' onclick=\"return confirm('Delete?')\" style='color:#dc2626'>Delete</a></td></tr>"
    if not rows:
        rows = "<tr><td colspan='5' style='text-align:center;color:#64748b'>No attendance records yet.</td></tr>"
    logs_html = ""
    for log in logs:
        cls = 'log-success' if 'SUCCESS' in log['status'] else ('log-blocked' if 'BLOCKED' in log['status'] else 'log-fail')
        block_link = f"<a href='/block_ip/{log['ip']}' style='color:#f59e0b;' onclick=\"return confirm('Yo IP block?')\">🚫 Block</a>" if 'SUCCESS' not in log['status'] else ''
        logs_html += f"<div class='log-row'><b>{log['login_time']}</b><br>IP: <b>{log['ip']}</b><br>Device: {log['device'][:30]}<br><span class='{cls}'>{log['status']}</span> <a href='/logs/delete/{log['id']}' style='color:#dc2626;' onclick=\"return confirm('Delete log?')\">✕ Delete</a> {block_link}</div>"
    if not logs_html:
        logs_html = "<div class='device-info'>No logs.</div>"
    blocked_html = ""
    for b in blocked_ips:
        blocked_html += f"<div class='log-row'><b>{b['ip']}</b> — {b['blocked_at']} <a href='/unblock_ip/{b['id']}' style='color:#16a34a;'>✔ Unblock</a></div>"
    if not blocked_html:
        blocked_html = "<div class='device-info'>No blocked IPs.</div>"
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" type="image/png" href="/static/logo.png">
<title>Attendance Sheet — Admin</title>
<style>
  body{{font-family:'Segoe UI',Arial;margin:0;background:#eef2f7}}
  .navbar{{background:#1e293b;color:#fff;padding:12px 24px;display:flex;justify-content:space-between}}
  .navbar a{{color:#cbd5e1;text-decoration:none;font-weight:bold;margin-left:16px}}
  .layout{{display:flex;gap:20px;max-width:1400px;margin:24px auto;padding:0 16px}}
  .main{{flex:1}}
  .rightbar{{width:280px;flex-shrink:0}}
  .card{{background:#fff;padding:24px;border-radius:14px;box-shadow:0 4px 18px rgba(0,0,0,.08);margin-bottom:18px}}
  h2{{margin-top:0}}
  table{{width:100%;border-collapse:collapse;margin-top:14px;font-size:14px}}
  th,td{{border:1px solid #e2e8f0;padding:10px;text-align:left}}
  th{{background:#1e293b;color:#fff}}
  form{{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;padding:16px;background:#f8fafc;border-radius:10px}}
  input,select{{padding:8px;border:1px solid #cbd5e1;border-radius:6px}}
  button{{padding:10px 18px;background:#2563eb;color:#fff;border:0;border-radius:6px;cursor:pointer;font-weight:bold}}
  .np-popup{{display:none;position:absolute;z-index:1000;background:#fff;border:2px solid #1e88e5;border-radius:10px;box-shadow:0 10px 40px rgba(0,0,0,.25);width:290px;padding:10px;margin-top:4px}}
  .np-popup.show{{display:block}}
  .np-header{{display:flex;justify-content:space-between;align-items:center;background:#1e88e5;color:#fff;padding:6px 10px;border-radius:6px;margin-bottom:6px;font-weight:bold;font-size:13px}}
  .np-header button{{background:rgba(255,255,255,.25);color:#fff;border:0;width:24px;height:24px;border-radius:50%;cursor:pointer;font-size:14px}}
  .np-grid{{display:grid;grid-template-columns:repeat(7,1fr);gap:2px}}
  .np-day-name{{text-align:center;font-size:10px;font-weight:bold;color:#1e88e5;padding:4px 0;background:#e3f2fd;border-radius:4px}}
  .np-cell{{text-align:center;padding:4px 2px;border-radius:4px;cursor:pointer;font-size:12px;font-weight:bold;min-height:36px;display:flex;flex-direction:column;align-items:center;justify-content:center}}
  .np-cell.today{{background:#1e88e5;color:#fff}}
  .np-cell.holiday{{background:#fee2e2;color:#dc2626}}
  .np-cell .tithi{{font-size:8px;font-weight:normal;color:#dc2626}}
  .np-cell .bida{{font-size:7px;color:#dc2626;font-weight:bold}}
  .log-row{{font-size:11px;padding:6px 0;border-bottom:1px solid #e2e8f0}}
  .log-success{{color:#16a34a;font-weight:bold}}
  .log-fail{{color:#dc2626;font-weight:bold}}
  .log-blocked{{color:#f59e0b;font-weight:bold}}
  .device-info{{font-size:12px;color:#64748b}}
</style></head><body>
<div class="navbar">
  <b>Access Education Network — Attendance Sheet</b>
  <div><a href="/">Dashboard</a></div>
</div>
<div class="layout">
  <div class="main">
    <div class="card">
      <h2>Add Attendance (Nepali BS date)</h2>
      <form method="POST">
        <select name="student_id" required>{student_opts}</select>
        <div style="position:relative;">
          <input type="text" name="date" id="attDate" placeholder="YYYY-MM-DD (BS)" readonly required>
          <div id="attPopup" class="np-popup"></div>
        </div>
        <select name="status"><option>Present</option><option>Absent</option><option>Late</option></select>
        <input type="text" name="remark" placeholder="Remark">
        <button type="submit">Add</button>
      </form>
    </div>
    <div class="card">
      <h2>Attendance Records</h2>
      <table>
        <tr><th>Student</th><th>Date (BS)</th><th>Status</th><th>Remark</th><th>Action</th></tr>
        {rows}
      </table>
    </div>
  </div>
  <div class="rightbar">
    <div class="card">
      <h3>🔐 Login History</h3>
      {logs_html}
      <a href="/logs/clear" style="color:#dc2626;font-size:12px;" onclick="return confirm('Clear all logs?')">Clear All Logs</a>
    </div>
    <div class="card">
      <h3>🚫 Blocked IPs</h3>
      {blocked_html}
    </div>
  </div>
</div>
<script>
  const bsDays = {{2080:[31,32,31,32,31,30,30,30,29,30,29,31],2081:[31,32,31,32,31,30,30,30,29,30,29,31],2082:[31,32,31,32,31,30,30,30,29,30,29,31],2083:[31,32,31,32,31,30,30,30,29,30,29,31],2084:[31,32,31,32,31,30,30,30,29,30,29,31],2085:[31,32,31,32,31,30,30,30,29,30,29,31]}};
  const bsMonths = ["Baishakh","Jestha","Ashadh","Shrawan","Bhadra","Ashwin","Kartik","Mangsir","Poush","Magh","Falgun","Chaitra"];
  const bsDayNames = ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"];
  const holidays = {holidays_json};
  const refBs = [2083,1,1], refEng = new Date(2026,3,14);
  function bsToEng(y,m,d){{let diff=0;if(y>=refBs[0]){{for(let yy=refBs[0];yy<y;yy++)diff+=bsDays[yy].reduce((a,b)=>a+b,0);}}else{{for(let yy=y;yy<refBs[0];yy++)diff-=bsDays[yy].reduce((a,b)=>a+b,0);}}for(let mm=1;mm<m;mm++)diff+=bsDays[y][mm-1];diff+=(d-1);const e=new Date(refEng);e.setDate(e.getDate()+diff);return e;}}
  function engToBs(e){{let diff=Math.floor((e-refEng)/86400000);let y=refBs[0],m=refBs[1],d=refBs[2];while(diff>0){{d++;if(d>bsDays[y][m-1]){{d=1;m++;if(m>12){{m=1;y++;}}}}diff--;}}while(diff<0){{d--;if(d<1){{m--;if(m<1){{m=12;y--;}}d=bsDays[y][m-1];}}diff++;}}return{{y,m,d}};}}
  const todayEng=new Date(); let curBs=engToBs(todayEng);
  const inp=document.getElementById('attDate'), pop=document.getElementById('attPopup');
  let selectedBsDate = '';
  function renderCal(){{let h=`<div class="np-header"><button type="button" onclick="prevM()">‹</button><span>${{bsMonths[curBs.m-1]}} ${{curBs.y}}</span><button type="button" onclick="nextM()">›</button></div><div class="np-grid">`;bsDayNames.forEach(d=>h+=`<div class="np-day-name">${{d}}</div>`);const first=bsToEng(curBs.y,curBs.m,1).getDay();for(let i=0;i<first;i++)h+=`<div class="np-cell" style="visibility:hidden"></div>`;for(let d=1;d<=bsDays[curBs.y][curBs.m-1];d++){{const eng=bsToEng(curBs.y,curBs.m,d);const ds=`${{curBs.y}}-${{String(curBs.m).padStart(2,'0')}}-${{String(d).padStart(2,'0')}}`;const holTitle=holidays[ds];h+=`<div class="np-cell ${{holTitle?'holiday':''}}" onclick="pick(${{curBs.y}},${{curBs.m}},${{d}})"><span>${{d}}</span><span class="tithi">${{eng.getDate()}}</span>${{holTitle?'<span class="bida">Bida</span>':''}}</div>`;}}h+=`</div>`;pop.innerHTML=h;}}
  function prevM(){{curBs.m--;if(curBs.m<1){{curBs.m=12;curBs.y--;}}renderCal();}}
  function nextM(){{curBs.m++;if(curBs.m>12){{curBs.m=1;curBs.y++;}}renderCal();}}
  function pick(y,m,d){{const val=`${{y}}-${{String(m).padStart(2,'0')}}-${{String(d).padStart(2,'0')}}`;inp.value=val;selectedBsDate=val;pop.classList.remove('show');}}
  inp.addEventListener('click',()=>{{renderCal();pop.classList.toggle('show');}});
  document.addEventListener('click',e=>{{if(!inp.contains(e.target)&&!pop.contains(e.target))pop.classList.remove('show');}});
  renderCal();
</script>
</body></html>"""

@app.route("/attendance/delete/<int:aid>")
@login_required
def attendance_delete(aid):
    conn = get_db()
    conn.execute("DELETE FROM attendance WHERE id=?", (aid,))
    conn.commit(); conn.close()
    return redirect(url_for("attendance_all"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)