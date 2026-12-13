import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from nexus22.app import app


class HostGuard(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CB_DATA_DIR": directory}))
        self.client = self.enterContext(TestClient(app))

    def test_loopback_and_ip_hosts_allowed(self):
        for host in ("localhost:80", "127.0.0.1:80", "192.168.1.5:80"):
            with self.subTest(host=host):
                self.assertEqual(self.client.get("/alat/cyber-blitz/api/feeds", headers={"Host": host}).status_code, 200)

    def test_dns_hostname_requires_allowlist(self):
        response = self.client.get("/alat/cyber-blitz/", headers={"Host": "evil.example"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json(), {"error": "Host lokal diperlukan."})

    def test_allowlisted_hostname_is_accepted(self):
        self.enterContext(patch.dict(os.environ, {"CB_ALLOWED_HOSTS": "nexus22.example.org"}))
        response = self.client.get("/alat/cyber-blitz/api/feeds", headers={"Host": "nexus22.example.org"})
        self.assertEqual(response.status_code, 200)

    def test_post_rejects_unknown_host(self):
        response = self.client.post(
            "/alat/cyber-blitz/api/validate", json={"markdown": "x"}, headers={"Host": "evil.example"}
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
