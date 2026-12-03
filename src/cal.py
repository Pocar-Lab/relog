"""
Calendar page
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from markupsafe import Markup
from src.auth import role_required, Role
from collections import Counter
import datetime as dt
import sqlite3
import calendar

cal = Blueprint('cal', __name__)

FIRST_WEEKDAY = 6 # Sunday

DAYS_OF_WEEK = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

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

def get_section_counts(conn, year, month, sections):
    """
    Returns {section: {day_of_month: count}} for the given month,
    querying each section's table for entries in that month.
    """
    counts = {}

    for section in sections:
        query = f"""
            SELECT date
            FROM log_{section}
            WHERE date >= ?
            AND   date <= ?
            GROUP BY date
        """
        if month < 12:
            next_month, next_year = (month + 1, year)
        else:
            next_month, next_year = (1, year + 1)
        month_range = (int(dt.datetime(year, month, 1).timestamp()),
                       int(dt.datetime(next_year, next_month, 1).timestamp()))
        logs = conn.execute(query, month_range)
        log_days = [dt.datetime.fromtimestamp(l['date']).day
                    for l in logs]
        counts[section] = dict(Counter(log_days))

    return counts

# TODO insert number of posts per day per sections
def cal_gen(conn, year, month, first_weekday, sections):
    res = '<table>'

    # Header for days of week
    res += '<tr>'
    for i in range(len(DAYS_OF_WEEK)):
        day = DAYS_OF_WEEK[(first_weekday + i) % len(DAYS_OF_WEEK)]
        res += f'<th class="{day.lower()}">{day}</th>'
    res += '</tr>'

    # Fill in days
    calendar.setfirstweekday(first_weekday)
    days = calendar.monthcalendar(year, month)
    counts = get_section_counts(conn, year, month, sections.keys())
    for week in days:
        res += '<tr>'
        for day in week:
            day_disp = "&nbsp;" if day == 0 else day
            date_str = f"{year}-{month:02d}-{day:02d}"
            entries_html = ""
            # TODO sort by number in section
            for sec, sec_name in sections.items():
                num = counts[sec].get(day, 0)
                if num > 0:
                    entries_html += (
                        '<li>'
                            f'<a href="/{sec}/log?before={date_str}&after={date_str}">'
                                f'<relog-cal-sec>{sec_name}: </relog-cal-sec>'
                                f'<relog-cal-sec-num>{num}</relog-cal-sec-num>'
                            '</a>'
                        '</li>'
                    )
            res += (
                '<td class="day">'
                f'<relog-cal-num>{day_disp}</relog-cal-num>'
                f'<ul>{entries_html}</ul>'
                '</td>'
            )

        res += '</tr>'

    res += "</table>"
    return res


@cal.route('/cal')
def cal_page():
    year = request.args.get("year", default=dt.datetime.now().year, type=int)
    month = request.args.get("month", default=dt.datetime.now().month, type=int)

    title = f"Calendar for {calendar.month_name[month]} {year}"

    # day_offset = datetime.date(year, month, 1).weekday() - FIRST_WEEKDAY

    with get_db() as conn:
        cal_html = cal_gen(conn, year, month, FIRST_WEEKDAY, SECTIONS)

    curr = {
        'year': dt.datetime.now().year,
        'month': dt.datetime.now().month
    }
    prev = {
        'year': year - 1 if month == 1 else year,
        'month': month - 1 or 12,
    }
    next = {
        'year': year + 1 if month == 12 else year,
        'month': month + 1 if month < 12 else 1
    }

    return render_template('cal.html',
                           cal=Markup(cal_html),
                           title=title,
                           next=next,
                           prev=prev,
                           curr=curr,
                           )
