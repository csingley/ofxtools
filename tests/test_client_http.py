"""
Tests for ``OFXClient.post_request()``, which sends a serialized request over
HTTP, through ``requests`` if it's installed and ``urllib`` if not.

The other client tests mock out ``post_request()``; these run it against a
local HTTP server, to check what each library actually sends.
"""

# stdlib imports
import http.server
import threading
import unittest
import urllib.request
from typing import ClassVar
from unittest.mock import patch

# local imports
from ofxtools import Client
from ofxtools.Client import OFXClient

try:
    import requests
except ImportError:
    requests = None


class _Handler(http.server.BaseHTTPRequestHandler):
    """Records each request, and answers with a fixed body"""

    # (method, path, headers as (name, value) pairs in wire order, body)
    received: ClassVar[list[tuple[str, str, list[tuple[str, str]], bytes]]] = []

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.received.append((self.command, self.path, self.headers.items(), body))
        if self.path == "/error":
            self.send_response(500)
            self.end_headers()
            self.wfile.write(b"Internal error page")
            return
        self.send_response(200)
        if self.path == "/setcookie":
            self.send_header("Set-Cookie", "session=abc123; Path=/")
        self.send_header("Content-Type", "application/x-ofx")
        self.end_headers()
        self.wfile.write(b"<OFX>response</OFX>")

    def log_message(self, format, *args):
        pass


class PostRequestTests:
    """Run against each HTTP library; subclasses set ``use_requests``"""

    use_requests: ClassVar[bool]
    useragent = "InetClntApp/3.0"

    @classmethod
    def setUpClass(cls):
        cls.server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
        # Poll often, so shutdown() doesn't wait out the default half second
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
        )
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        _Handler.received.clear()
        patcher = patch.object(Client, "USE_REQUESTS", self.use_requests)
        patcher.start()
        self.addCleanup(patcher.stop)

    def client(self, **kwargs):
        return OFXClient(self.url, useragent=self.useragent, **kwargs)

    def headers(self, n=0):
        """Headers of the ``n``th request received, as a dict"""
        return dict(_Handler.received[n][2])

    def testPost(self):
        response = self.client().post_request(self.url + "/ofx", b"<OFX>rq</OFX>", 5)
        self.assertEqual(response, b"<OFX>response</OFX>")
        self.assertEqual(len(_Handler.received), 1)
        method, path, _, body = _Handler.received[0]
        self.assertEqual((method, path, body), ("POST", "/ofx", b"<OFX>rq</OFX>"))

    def testHeaders(self):
        # Send the client's headers, and not the HTTP library's own User-Agent,
        # which some FIs reject
        client = self.client()
        client.post_request(self.url, b"<OFX/>", 5)
        headers = self.headers()
        for name, value in client.http_headers.items():
            self.assertEqual(headers[name], value)

        # Some FIs (e.g. Amex) also reject the request unless the client's
        # headers come in this order
        names = [name for name, _ in _Handler.received[0][2]]
        ours = [name for name in names if name in client.http_headers]
        self.assertEqual(ours, list(client.http_headers))

    def testPersistCookies(self):
        # A cookie the server sets is sent with the client's next request
        client = self.client()
        client.post_request(self.url + "/setcookie", b"<OFX/>", 5)
        client.post_request(self.url + "/ofx", b"<OFX/>", 5)
        self.assertNotIn("Cookie", self.headers(0))
        self.assertEqual(self.headers(1)["Cookie"], "session=abc123")
        self.assertEqual(len(client.cookiejar), 1)

    def testNoPersistCookies(self):
        client = self.client(persist_cookies=False)
        client.post_request(self.url + "/setcookie", b"<OFX/>", 5)
        client.post_request(self.url + "/ofx", b"<OFX/>", 5)
        self.assertNotIn("Cookie", self.headers(1))
        self.assertEqual(len(client.cookiejar), 0)

    def testHTTPError(self):
        # An HTTP error status raises, rather than passing on the error page
        # as if it were the OFX response.  Both libraries raise an OSError,
        # which is what ofxget catches.
        with self.assertRaises(OSError) as cm:
            self.client().post_request(self.url + "/error", b"<OFX/>", 5)
        self.assertIn("500", str(cm.exception))

    def timeouts(self, timeout):
        """The timeout ``post_request(timeout=timeout)`` sends with"""
        raise NotImplementedError

    def testTimeout(self):
        self.assertEqual(self.timeouts(2.5), 2.5)

    def testTimeoutDefault(self):
        # None and False mean the default timeout, not no timeout
        self.assertEqual(self.timeouts(None), 10.0)
        self.assertEqual(self.timeouts(False), 10.0)


@unittest.skipIf(requests is None, "requests isn't installed")
class RequestsPostRequestTestCase(PostRequestTests, unittest.TestCase):
    use_requests = True

    def timeouts(self, timeout):
        assert requests is not None
        real_request = requests.Session.request
        with patch.object(
            requests.Session, "request", autospec=True, side_effect=real_request
        ) as request:
            self.client().post_request(self.url, b"<OFX/>", timeout)
        return request.call_args.kwargs["timeout"]


class UrllibPostRequestTestCase(PostRequestTests, unittest.TestCase):
    use_requests = False

    def timeouts(self, timeout):
        real_open = urllib.request.OpenerDirector.open
        with patch.object(
            urllib.request.OpenerDirector, "open", autospec=True, side_effect=real_open
        ) as open_:
            self.client().post_request(self.url, b"<OFX/>", timeout)
        return open_.call_args.kwargs["timeout"]


if __name__ == "__main__":
    unittest.main()
