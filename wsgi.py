"""WSGI entry point for hosts such as PythonAnywhere; reuse the existing API."""
from email.message import Message
from io import BytesIO
from threading import Lock
from urllib.parse import quote
import server

_ready = False
_init_lock = Lock()


class WSGIHandler(server.Handler):
    def log_message(self, *args):
        pass


def application(environ, start_response):
    global _ready
    with _init_lock:
        if not _ready:
            server.init()
            _ready = True
    method = environ.get('REQUEST_METHOD', 'GET')
    if method not in ('GET', 'POST', 'HEAD'):
        start_response('405 Method Not Allowed', [('Content-Type', 'text/plain'), ('Allow', 'GET, HEAD, POST')])
        return [b'Method not allowed']
    try:
        length = int(environ.get('CONTENT_LENGTH') or 0)
        if not 0 <= length <= 1000000:
            raise ValueError()
    except ValueError:
        start_response('413 Payload Too Large', [('Content-Type', 'text/plain')])
        return [b'Request too large']
    handler = WSGIHandler.__new__(WSGIHandler)
    handler.directory = str(server.ROOT / 'static')
    handler.secure_request = environ.get('wsgi.url_scheme') == 'https'
    handler.command = method
    handler.path = quote(environ.get('PATH_INFO', '/'), safe='/:%')
    if environ.get('QUERY_STRING'):
        handler.path += '?' + environ['QUERY_STRING']
    handler.request_version = 'HTTP/1.1'
    handler.requestline = method + ' ' + handler.path + ' HTTP/1.1'
    handler.client_address = (environ.get('REMOTE_ADDR', ''), 0)
    handler.close_connection = True
    handler.headers = Message()
    for key, value in environ.items():
        if key.startswith('HTTP_'):
            handler.headers[key[5:].replace('_', '-')] = value
    handler.headers['Content-Length'] = str(length)
    handler.headers['Content-Type'] = environ.get('CONTENT_TYPE', '')
    handler.rfile = environ['wsgi.input']
    handler.wfile = BytesIO()
    getattr(handler, 'do_' + method)()
    raw_headers, body = handler.wfile.getvalue().split(b'\r\n\r\n', 1)
    lines = raw_headers.decode('iso-8859-1').split('\r\n')
    status = lines[0].split(' ', 1)[1]
    headers = []
    for line in lines[1:]:
        key, value = line.split(':', 1)
        if key.lower() not in ('connection', 'keep-alive', 'transfer-encoding', 'upgrade'):
            headers.append((key, value.strip()))
    start_response(status, headers)
    return [body]
