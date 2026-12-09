from __future__ import annotations

import base64
import hashlib
import re
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from fastapi.testclient import TestClient

from code_intelligence_mcp import cloud, oauth


class OAuthServerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = {
            "APP_PASSWORD": "correct horse battery staple 123",
            "APP_SECRET": "s" * 48,
            "PUBLIC_ORIGIN": "https://cis.example.test",
            "CODE_INTELLIGENCE_DATA_DIR": self.temp.name,
            "CODE_INTELLIGENCE_OAUTH_DB": self.temp.name + "/oauth.sqlite3",
            "ONEDRIVE_CLIENT_ID": "test-client-id",
            "ONEDRIVE_BOOTSTRAP_REFRESH_TOKEN": "test-bootstrap-refresh-token",
            "CODE_INTELLIGENCE_OAUTH_STATE_PERSISTENT": "true",
        }
        self.client = TestClient(cloud.app)

    def tearDown(self):
        self.temp.cleanup()

    def test_dcr_pkce_token_refresh_rotation_and_replay(self):
        verifier = "v" * 43
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        redirect_uri = "https://chatgpt.com/connector_platform_oauth_redirect"
        with patch.dict("os.environ", self.env, clear=False):
            registration = self.client.post("/oauth2/register", json={
                "client_name": "ChatGPT", "redirect_uris": [redirect_uri],
                "grant_types": ["authorization_code", "refresh_token"],
                "response_types": ["code"], "token_endpoint_auth_method": "none",
            })
            self.assertEqual(registration.status_code, 201)
            client_id = registration.json()["client_id"]
            authorize = self.client.get("/oauth2/authorize", params={
                "response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri,
                "scope": "cis:tools offline_access", "state": "state-123", "resource": self.env["PUBLIC_ORIGIN"],
                "code_challenge": challenge, "code_challenge_method": "S256",
            })
            self.assertEqual(authorize.status_code, 200)
            request_id = re.search(r'name="request_id" value="([^"]+)"', authorize.text).group(1)
            csrf = re.search(r'name="csrf" value="([^"]+)"', authorize.text).group(1)
            approved = self.client.post("/oauth2/authorize", data={
                "request_id": request_id, "csrf": csrf,
                "password": self.env["APP_PASSWORD"], "approve": "yes",
            }, follow_redirects=False)
            self.assertEqual(approved.status_code, 302)
            callback = parse_qs(urlsplit(approved.headers["location"]).query)
            self.assertEqual(callback["state"], ["state-123"])
            self.assertEqual(callback["iss"], [self.env["PUBLIC_ORIGIN"]])
            code = callback["code"][0]
            exchange = self.client.post("/oauth2/token", data={
                "grant_type": "authorization_code", "client_id": client_id, "code": code,
                "redirect_uri": redirect_uri, "code_verifier": verifier, "resource": self.env["PUBLIC_ORIGIN"],
            })
            self.assertEqual(exchange.status_code, 200, exchange.text)
            tokens = exchange.json()
            claims = oauth.verify_access_token(tokens["access_token"])
            self.assertEqual(claims["aud"], self.env["PUBLIC_ORIGIN"])
            self.assertEqual(claims["sub"], "owner")
            self.assertEqual(tokens["scope"], "cis:tools offline_access")
            replay = self.client.post("/oauth2/token", data={
                "grant_type": "authorization_code", "client_id": client_id, "code": code,
                "redirect_uri": redirect_uri, "code_verifier": verifier, "resource": self.env["PUBLIC_ORIGIN"],
            })
            self.assertEqual(replay.json()["error"], "invalid_grant")
            rotated = self.client.post("/oauth2/token", data={
                "grant_type": "refresh_token", "client_id": client_id,
                "refresh_token": tokens["refresh_token"], "resource": self.env["PUBLIC_ORIGIN"],
            })
            self.assertEqual(rotated.status_code, 200)
            self.assertNotEqual(rotated.json()["refresh_token"], tokens["refresh_token"])
            reuse = self.client.post("/oauth2/token", data={
                "grant_type": "refresh_token", "client_id": client_id,
                "refresh_token": tokens["refresh_token"], "resource": self.env["PUBLIC_ORIGIN"],
            })
            self.assertEqual(reuse.json()["error"], "invalid_grant")

    def test_cimd_client_metadata_is_validated_and_accepted(self):
        client_id = "https://chatgpt.com/oauth/client.json"
        document = {
            "client_id": client_id,
            "client_name": "ChatGPT",
            "redirect_uris": ["https://chatgpt.com/connector_platform_oauth_redirect"],
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "token_endpoint_auth_methods_supported": ["none", "private_key_jwt"],
        }
        import httpx
        response = httpx.Response(200, json=document, request=httpx.Request("GET", client_id))
        with patch.object(oauth.httpx, "get", return_value=response):
            client = oauth._client(client_id)
        self.assertEqual(client["client_id"], client_id)
        self.assertIn("connector_platform_oauth_redirect", client["redirect_uris"])

    def test_cimd_rejects_untrusted_metadata_url(self):
        with self.assertRaises(Exception):
            oauth._client("https://attacker.example/client.json")

    def test_authorization_error_redirect_includes_issuer_and_state(self):
        with patch.dict("os.environ", self.env, clear=False):
            registration = self.client.post("/oauth2/register", json={
                "client_name": "ChatGPT", "redirect_uris": ["https://chatgpt.com/connector_platform_oauth_redirect"],
                "grant_types": ["authorization_code", "refresh_token"],
                "response_types": ["code"], "token_endpoint_auth_method": "none",
            })
            client_id = registration.json()["client_id"]
            response = self.client.get("/oauth2/authorize", params={
                "response_type": "token", "client_id": client_id,
                "redirect_uri": "https://chatgpt.com/connector_platform_oauth_redirect",
                "scope": "cis:tools offline_access", "state": "error-state",
                "resource": self.env["PUBLIC_ORIGIN"], "code_challenge": "v" * 43,
                "code_challenge_method": "S256",
            }, follow_redirects=False)
            self.assertEqual(response.status_code, 302)
            error = parse_qs(urlsplit(response.headers["location"]).query)
            self.assertEqual(error["error"], ["invalid_request"])
            self.assertEqual(error["state"], ["error-state"])
            self.assertEqual(error["iss"], [self.env["PUBLIC_ORIGIN"]])

    def test_rejects_unapproved_redirect(self):
        with patch.dict("os.environ", self.env, clear=False):
            bad = self.client.post("/oauth2/register", json={
                "redirect_uris": ["https://attacker.example/callback"],
                "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
            })
            self.assertEqual(bad.status_code, 400)
            self.assertEqual(bad.json()["error"], "invalid_redirect_uri")

    def test_metadata_and_tool_security_schemes(self):
        with patch.dict("os.environ", self.env, clear=False):
            protected = self.client.get("/.well-known/oauth-protected-resource")
            metadata = self.client.get("/.well-known/oauth-authorization-server")
            self.assertEqual(protected.json()["authorization_servers"], [self.env["PUBLIC_ORIGIN"]])
            self.assertTrue(metadata.json()["authorization_response_iss_parameter_supported"])
            self.assertTrue(metadata.json()["client_id_metadata_document_supported"])
            self.assertIn("offline_access", metadata.json()["scopes_supported"])
            self.assertIn("S256", metadata.json()["code_challenge_methods_supported"])
            self.assertEqual(metadata.json()["token_endpoint_auth_methods_supported"], ["none"])
            tools = cloud._remote_tool_definitions()
            self.assertGreaterEqual(len(tools), 100)
            self.assertTrue(all(tool["_meta"]["securitySchemes"][0]["type"] == "oauth2" for tool in tools))

    def test_mcp_discovery_is_public_and_tool_call_triggers_oauth(self):
        headers = {"Accept": "application/json, text/event-stream"}
        with patch.dict("os.environ", self.env, clear=False), patch.object(cloud.oauth_server, "is_ready", return_value=True):
            initialized = self.client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, headers=headers)
            self.assertEqual(initialized.status_code, 200)
            listed = self.client.post("/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, headers=headers)
            self.assertEqual(listed.status_code, 200)
            self.assertEqual(listed.json()["result"]["tools"][0]["_meta"]["securitySchemes"][0]["type"], "oauth2")
            response = self.client.post("/mcp", json={"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                                       "params": {"name": "memory_stats", "arguments": {}}}, headers=headers)
            self.assertEqual(response.status_code, 200)
            result = response.json()["result"]
            self.assertTrue(result["isError"])
            challenge = result["_meta"]["mcp/www_authenticate"][0]
            self.assertIn("oauth-protected-resource", challenge)
            self.assertIn('error="invalid_token"', challenge)
            self.assertNotIn("MCP_ACCESS_TOKEN", cloud._config())

    def test_mcp_fails_closed_without_persistent_state_confirmation(self):
        env = dict(self.env)
        env["CODE_INTELLIGENCE_OAUTH_STATE_PERSISTENT"] = "false"
        with patch.dict("os.environ", env, clear=False):
            response = self.client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                       "params": {"name": "memory_stats", "arguments": {}}},
                                        headers={"Accept": "application/json, text/event-stream"})
            self.assertEqual(response.status_code, 503)
            self.assertIn("durable OAuth state", response.text)


if __name__ == "__main__":
    unittest.main()
