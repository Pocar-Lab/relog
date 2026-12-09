"""
Log posts
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app
from flask_login import current_user
from werkzeug.utils import secure_filename
import datetime as dt
from dateutil.parser import parse
import sqlite3
import markdown
import os

from src.auth import role_required, Role

log = Blueprint('log', __name__)


SECTIONS = {
    #'borexino': 'Borexino',
    'darkside': 'Darkside',
    'exo': 'EXO Analysis',
    'lxe': 'LXe System',
    'kumar': 'Kumar Lab',
    'hfe': 'HFE',
    'misc': 'Misc',
}

# TODO import from logbook.py
def get_db():
    conn = sqlite3.connect('logbook.db')
    conn.row_factory = sqlite3.Row # Support row access by column name
    return conn

def parse_date(date):
    try:
        return parse(date.strip())
    except (ValueError, AttributeError):
        return None

def date_title(before, after, fmt="%Y-%m-%d"):
    if not before and not after:
        return ""
    if not before:
        return f"since {after:{fmt}} "
    if not after:
        return f"until {before:{fmt}} "
    today = dt.datetime.now(before.tzinfo).date()
    if before.date() == today and after.date() == today:
        return "from Today "
    if before.date() == after.date():
        return f"from {before:{fmt}} "
    return f"from {after:{fmt}} to {before:{fmt}} "

# Section logs
@log.route('/<string:sec>/log')
@role_required(Role.Guest)
def logs(sec):
    if sec not in SECTIONS:
        abort(404)
    num = request.args.get('num', '').strip() # TODO strip leading #
    author = request.args.get('author', '').strip()
    before = parse_date(request.args.get('before', ''))
    after = parse_date(request.args.get('after', ''))
    text = request.args.get('q', '').strip()

    today = dt.datetime.now()
    if not request.args:
        before = after = today

    # if before and after and after > before:   # correct for reversed range
    #     before, after = after, before

    # TODO pull out to func
    title = "Logs "
    query = f"SELECT * FROM log_{sec} WHERE "
    params = []
    if num:
        # TODO change to anchor on date
        query += "num = ? AND " # TODO search range if hypen
        title += f"#{num} "
        params.append(num)
    if author:
        query += "authors = ? AND " # TODO any author in authors list
        title += f"by {author} "
        params.append(author)
    if before:
        query += "date < ? AND "
        end = before.replace(hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(1)
        params.append(int(end.timestamp()))
    if after:
        query += "date >= ? AND "
        start = after.replace(hour=0, minute=0, second=0, microsecond=0)
        params.append(int(start.timestamp()))
    if text:
        query += "note LIKE ? AND " # TODO replace with MATCH
        title += f"containing '{text}' "
        params.append(f"%{text}%")
    query += " 1=1 ORDER BY num ASC" # TODO ability to order by date
    # query += " 1=1 ORDER BY date ASC, num ASC"

    title += date_title(before, after)

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()
    prev_date = f"{(after or today) - dt.timedelta(1):%Y-%m-%d}"
    next_date = f"{(before or today) + dt.timedelta(1):%Y-%m-%d}"
    return render_template('log.html', logs=rows, title=f"{SECTIONS[sec]} {title}",
                           sec=sec, sections=SECTIONS,
                           curr_date=f"{today:%Y-%m-%d}", prev_date=prev_date, next_date=next_date)

def upload_files(sec, files):
    # TODO dont override file of same name
    # TODO put in date folder
    # TODO compress image / block files over 2MB
    # TODO error if file name contains :
    # TODO convert HEIC to jpeg
    files_str = []
    for f in files:
        file_name = secure_filename(f.filename)
        if not file_name:
            continue
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], sec, file_name) # TODO date,
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        f.save(file_path)
        files_str.append(file_name)
    return ":".join(files_str)

# Upload new logbook post
@log.post('/<string:sec>/log')
@role_required(Role.Member)
def logs_post(sec):
    if sec not in SECTIONS:
        abort(404)
    # Normalize additional authors list:
    # Remove extra spaces and commas, convert to lowercase, remove duplicate names
    name = ' '.join(dict.fromkeys(request.form['name'].strip().lower().replace(',', ' ').split()))
    authors = f'{current_user.user} {name}' # list of all authors

    msg = request.form['message'].strip()
    # TODO only set to now if datetime empty, otherwise error on parse exception
    # TODO if no time given replace with current time, not midnight
    date = parse_date(request.form['datetime']) or dt.datetime.now()

    with get_db() as conn:
        rows = conn.execute("SELECT user FROM people").fetchall()
        usernames = {row[0] for row in rows}
    for author in name.split(' '):
        if author and author not in usernames:
            abort(500) # TODO return nice error message and preserve log draft
            # flash(f"Author '{author}' not found")
            # return url_for('logs', sec=sec) # TODO return nice error message and preserve log draft

    files = upload_files(sec, request.files.getlist("files"))

    with get_db() as conn:
        cur = conn.execute(
            f"INSERT INTO log_{sec} (date, user, authors, files, note) VALUES (?, ?, ?, ?, ?)",
            (int(date.timestamp()), current_user.user, authors, files, msg),
        )
        date_str = f"{date:%Y-%m-%d}"
        # TODO on failure to upload file etc send warning pop up
        return redirect(f"/{sec}/log?before={date_str}&after={date_str}#{cur.lastrowid}")

# Cross out log post number
@log.post('/<string:sec>/crossout/<int:num>')
@role_required(Role.Member)
def crossout(sec, num):
    "Mark the given log post as crossed out"
    if sec not in SECTIONS:
        abort(404)
    # TODO only cross out if current_user is user of post, or current user is mod/admin
    with get_db() as conn:
        conn.execute(f"UPDATE log_{sec} SET crossout = 1 WHERE num = ?", (num,))
    target = request.referrer or f'/?num={num}'
    return redirect(f"{target}#{num}")
