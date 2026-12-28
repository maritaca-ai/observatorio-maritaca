# Bind only to this test container's loopback. Both protocols must address the same httpbin service.
import ssl, socket, os
from werkzeug.serving import ThreadedWSGIServer
from httpbin import app

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain("/tmp/localhost.crt", "/tmp/localhost.key")
os.unlink("/tmp/localhost.key")


class Loopback(ThreadedWSGIServer):
    def process_request_thread(self, request, client_address):
        try:
            request.settimeout(30)
            if request.recv(1, socket.MSG_PEEK) == b"\x16":
                request = ctx.wrap_socket(request, server_side=True)
            super().process_request_thread(request, client_address)
        except OSError:
            request.close()


Loopback("127.0.0.1", 18735, app).serve_forever()
