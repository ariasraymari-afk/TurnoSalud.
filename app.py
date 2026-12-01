from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import sqlite3, os
from datetime import datetime, date

app = Flask(__name__)
app.secret_key = "turnosalud-demo-change-this"
DB_PATH = os.path.join(os.path.dirname(__file__), "turnosalud.db")

URGENCY = {
    1: ("Emergencia", "Atención inmediata; riesgo vital", "#c62828"),
    2: ("Urgente", "Síntomas graves que requieren valoración prioritaria", "#d9650b"),
    3: ("Moderada", "Requiere valoración durante el día", "#a77b00"),
    4: ("Rutina", "Consulta programada o control", "#2e7d4f"),
}

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            national_id TEXT NOT NULL UNIQUE,
            phone TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            appointment_date TEXT NOT NULL,
            appointment_time TEXT NOT NULL,
            specialty TEXT NOT NULL,
            reason TEXT,
            urgency INTEGER NOT NULL DEFAULT 4,
            status TEXT NOT NULL DEFAULT 'Programada',
            created_at TEXT NOT NULL,
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        );
        """)
        count = con.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
        if count == 0:
            now = datetime.now().isoformat(timespec="seconds")
            samples = [
                ("Marta Pérez","001-0000001-1","809-555-0101","Control general","Control de rutina",4,"En espera"),
                ("Luis Medina","001-0000002-2","809-555-0102","Medicina general","Fiebre desde ayer",3,"En espera"),
                ("Ana Soto","001-0000003-3","809-555-0103","Medicina general","Dificultad respiratoria (caso de demostración)",1,"En espera")
            ]
            for name, nid, phone, specialty, reason, urgency, status in samples:
                cur = con.execute("INSERT OR IGNORE INTO patients(full_name,national_id,phone,created_at) VALUES(?,?,?,?)",
                                  (name,nid,phone,now))
                pid = con.execute("SELECT id FROM patients WHERE national_id=?", (nid,)).fetchone()[0]
                con.execute("""INSERT INTO appointments(patient_id,appointment_date,appointment_time,specialty,reason,urgency,status,created_at)
                                VALUES(?,?,?,?,?,?,?,?)""",
                             (pid, date.today().isoformat(), "09:00", specialty, reason, urgency, status, now))

@app.context_processor
def inject_globals():
    return {"urgency": URGENCY, "today": date.today().isoformat()}

@app.route("/")
def index():
    with db() as con:
        total = con.execute("SELECT COUNT(*) FROM appointments WHERE appointment_date=?", (date.today().isoformat(),)).fetchone()[0]
        waiting = con.execute("SELECT COUNT(*) FROM appointments WHERE appointment_date=? AND status='En espera'", (date.today().isoformat(),)).fetchone()[0]
        urgent = con.execute("SELECT COUNT(*) FROM appointments WHERE appointment_date=? AND status='En espera' AND urgency IN (1,2)", (date.today().isoformat(),)).fetchone()[0]
        current = con.execute("""SELECT a.*,p.full_name FROM appointments a JOIN patients p ON p.id=a.patient_id
                                 WHERE a.status='En consulta' ORDER BY a.id DESC LIMIT 1""").fetchone()
    return render_template("index.html", total=total, waiting=waiting, urgent=urgent, current=current)

@app.route("/pacientes")
def patients():
    with db() as con:
        rows = con.execute("SELECT * FROM patients ORDER BY full_name").fetchall()
    return render_template("patients.html", patients=rows)

@app.route("/citas/nueva", methods=["GET","POST"])
def new_appointment():
    if request.method == "POST":
        name = request.form.get("full_name","").strip()
        nid = request.form.get("national_id","").strip()
        phone = request.form.get("phone","").strip()
        ap_date = request.form.get("appointment_date","")
        ap_time = request.form.get("appointment_time","")
        specialty = request.form.get("specialty","").strip()
        reason = request.form.get("reason","").strip()
        if not name or len(name) < 3 or not nid or not ap_date or not ap_time or not specialty:
            flash("Complete los campos obligatorios antes de guardar.", "error")
            return render_template("new_appointment.html")
        if ap_date < date.today().isoformat():
            flash("La fecha no puede ser anterior a hoy.", "error")
            return render_template("new_appointment.html")
        try:
            with db() as con:
                con.execute("INSERT OR IGNORE INTO patients(full_name,national_id,phone,created_at) VALUES(?,?,?,?)",
                            (name,nid,phone,datetime.now().isoformat(timespec="seconds")))
                pid = con.execute("SELECT id FROM patients WHERE national_id=?", (nid,)).fetchone()[0]
                con.execute("""INSERT INTO appointments(patient_id,appointment_date,appointment_time,specialty,reason,urgency,status,created_at)
                               VALUES(?,?,?,?,?,4,?,?)""",
                            (pid,ap_date,ap_time,specialty,reason,"Programada" if ap_date != date.today().isoformat() else "En espera",
                             datetime.now().isoformat(timespec="seconds")))
            flash("La cita se registró correctamente. Recepción debe validar el nivel de prioridad.", "success")
            return redirect(url_for("queue"))
        except sqlite3.Error:
            flash("No se pudo guardar la cita. Verifique los datos.", "error")
    return render_template("new_appointment.html")

@app.route("/recepcion", methods=["GET","POST"])
def reception():
    if request.method == "POST":
        aid = request.form.get("appointment_id")
        level = request.form.get("urgency", "4")
        try:
            level = int(level)
            if level not in URGENCY: raise ValueError()
            with db() as con:
                con.execute("UPDATE appointments SET urgency=? WHERE id=? AND status IN ('En espera','Programada')", (level,aid))
            flash("Prioridad actualizada por recepción.", "success")
        except (ValueError, TypeError):
            flash("No se pudo actualizar la prioridad.", "error")
        return redirect(url_for("reception"))
    with db() as con:
        rows = con.execute("""SELECT a.*,p.full_name,p.national_id,p.phone FROM appointments a
                              JOIN patients p ON p.id=a.patient_id
                              WHERE a.appointment_date=? AND a.status IN ('En espera','Programada')
                              ORDER BY CASE WHEN a.status='Programada' THEN 1 ELSE 0 END,
                              a.urgency ASC,a.created_at ASC""", (date.today().isoformat(),)).fetchall()
    return render_template("reception.html", appointments=rows)

@app.route("/cola")
def queue():
    with db() as con:
        rows = con.execute("""SELECT a.*,p.full_name,p.phone FROM appointments a JOIN patients p ON p.id=a.patient_id
                              WHERE a.appointment_date=? AND a.status='En espera'
                              ORDER BY a.urgency ASC,a.created_at ASC""", (date.today().isoformat(),)).fetchall()
    return render_template("queue.html", appointments=rows)

@app.route("/medico")
def doctor():
    with db() as con:
        rows = con.execute("""SELECT a.*,p.full_name,p.phone FROM appointments a JOIN patients p ON p.id=a.patient_id
                              WHERE a.appointment_date=? AND a.status='En espera'
                              ORDER BY a.urgency ASC,a.created_at ASC""", (date.today().isoformat(),)).fetchall()
        current = con.execute("""SELECT a.*,p.full_name FROM appointments a JOIN patients p ON p.id=a.patient_id
                                 WHERE a.status='En consulta' ORDER BY a.id DESC LIMIT 1""").fetchone()
    return render_template("doctor.html", appointments=rows, current=current)

@app.post("/medico/llamar")
def call_next():
    with db() as con:
        next_patient = con.execute("""SELECT id FROM appointments WHERE appointment_date=? AND status='En espera'
                                      ORDER BY urgency ASC,created_at ASC LIMIT 1""", (date.today().isoformat(),)).fetchone()
        if next_patient:
            con.execute("UPDATE appointments SET status='En consulta' WHERE id=?", (next_patient["id"],))
            flash("Siguiente paciente llamado.", "success")
        else:
            flash("No hay pacientes en espera.", "error")
    return redirect(url_for("doctor"))

@app.post("/medico/finalizar/<int:appointment_id>")
def finish(appointment_id):
    with db() as con:
        con.execute("UPDATE appointments SET status='Atendida' WHERE id=? AND status='En consulta'", (appointment_id,))
    flash("Consulta marcada como atendida.", "success")
    return redirect(url_for("doctor"))

@app.route("/historial")
def history():
    with db() as con:
        rows = con.execute("""SELECT a.*,p.full_name FROM appointments a JOIN patients p ON p.id=a.patient_id
                              ORDER BY a.created_at DESC LIMIT 100""").fetchall()
    return render_template("history.html", appointments=rows)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
