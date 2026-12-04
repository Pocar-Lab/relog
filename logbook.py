"""
Simple logbook for recording daily lab notes
Install: pip install -r requirements.txt
Run:     python logbook.py
"""

from flask import Flask, request, jsonify, render_template, send_from_directory, redirect, abort, flash
from flask_cors import CORS
import datetime as dt
from dateutil.parser import parse
import sqlite3
import markdown
import os
import calendar
from flask_login import LoginManager, login_required, current_user

from src.cal import cal
from src.auth import auth, User, role_required, Role
from src.log import log
from src.people import people


app = Flask(__name__, static_folder='static', template_folder="pub")

app.secret_key = os.environ["SECRET_KEY"]

login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.init_app(app)

app.register_blueprint(log)
app.register_blueprint(auth)
app.register_blueprint(cal)
app.register_blueprint(people)

DB_PATH = "logbook.db"

UPLOAD_FOLDER = 'static/upload'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

SECTIONS = {
    #'borexino': 'Borexino',
    'darkside': 'Darkside',
    'exo': 'EXO Analysis',
    'lxe': 'LXe System',
    'kumar': 'Kumar Lab',
    'hfe': 'HFE',
    'misc': 'Misc',
}

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row # Support row access by column name
    return conn

def init_db():
    with get_db() as conn:
        for sec in SECTIONS:
            conn.execute(f"""
                CREATE TABLE IF NOT EXISTS log_{sec} (
                    num       INTEGER PRIMARY KEY AUTOINCREMENT,
                    user      TEXT       NOT NULL,
                    authors   TEXT       NOT NULL,
                    date      INT        DEFAULT (unixepoch('now')),
                    inked     INT        DEFAULT (unixepoch('now')),
                    note      TEXT       NOT NULL,
                    files     TEXT       DEFAULT NULL,
                    crossout  tinyint(1) NOT NULL DEFAULT '0'
                )
            """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS people (
                user     TEXT NOT NULL PRIMARY KEY,
                name     TEXT NOT NULL,
                email    TEXT NOT NULL,
                password TEXT NOT NULL,
                joined   INT  DEFAULT (unixepoch('now')),
                role     INT  NOT NULL DEFAULT '0'
            )
        """)

@login_manager.user_loader
def load_user(id):
    with get_db() as conn:
        user = conn.execute("SELECT * FROM people WHERE user = (?)", [id]).fetchone()
    if user is None:
        return None
    return User(user['name'], user['user'], user['email'], user['role'])


IMG_EXTS = {'png', 'apng', 'avif', 'jpg', 'jpeg', 'jfif',
            'pjpeg', 'pjp', 'jxl', 'gif', 'svg', 'webp'}

def is_file_img(filename):
    ext = filename.split('.')[-1].lower()
    return ext in IMG_EXTS
app.jinja_env.globals.update(is_file_img=is_file_img)

@app.template_filter('ts')
def fmt_ts(ts, fmt="%Y-%m-%d"):
    return dt.datetime.fromtimestamp(ts).strftime(fmt)
@app.template_filter('role_str')
def role_str(role_num):
    return Role(role_num).name

# Static files
# TODO protect file uploads with @login_required
@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)

# Global template constants
@app.context_processor
def inject_globals():
    return dict(sections=SECTIONS, Role=Role)

# TODO markdown to html files in wiki/

@app.errorhandler(403)
def permission_denied(e):
    return render_template('403.html'), 403
# TODO additional errors

# Home page
@app.route('/')
def home():
    return render_template('home.html', title='Pocar Lab Log Book')

# Run locally for testing and development
# DO NOT USE WHEN DEPLOYED!
if __name__ == "__main__":
    CORS(app)  # Allow requests from the HTML file opened locally
    app.secret_key = 'xenon-forever'
    init_db()
    app.run(debug=True, port=5000)
