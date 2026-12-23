import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

VERSION = os.environ.get('APP_VERSION', 'local')


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/health':
            healthy = os.environ.get('SHUTTLE_HEALTH', 'ok') == 'ok'
            status = 200 if healthy else 503
            body = {'status': 'ok' if healthy else 'unavailable', 'version': VERSION}
        elif path == '/arrivals':
            status = 200
            body = {'route': 'Library Loop', 'minutes': 4, 'version': VERSION}
        else:
            status = 404
            body = {'status': 'not found'}
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *_):
        pass


if __name__ == '__main__':
    if VERSION == '2.0':
        time.sleep(4)
    host = os.environ.get('SHUTTLE_HOST', '0.0.0.0')
    port = int(os.environ.get('SHUTTLE_PORT', '8080'))
    with ThreadingHTTPServer((host, port), Handler) as server:
        print(f'LISTENING {server.server_port}', flush=True)
        server.serve_forever()
