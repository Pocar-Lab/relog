#!/usr/bin/env python3

import os
from flup.server.fcgi import WSGIServer
from logbook import app, init_db

class ScriptNameStripper(object):
    def __init__(self, app):
        self.app = app
    def __call__(self, environ, start_response):
        environ['SCRIPT_NAME'] = ''
        return self.app(environ, start_response)

app = ScriptNameStripper(app)
if __name__ == '__main__':
    app.secret_key = os.environ["SECRET_KEY"]
    init_db()
    WSGIServer(app).run()
