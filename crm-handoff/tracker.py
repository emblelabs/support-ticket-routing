"""Local Gitea fixture shared with Emble Labs’ issue recovery replay."""
from contextlib import contextmanager
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import time

VERSION = "28.5.0"
HOST = "127.0.0.1"
USER = "emble-test"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def setup(binary, root):
    with socket.socket() as s:
        s.bind((HOST, 0))
        port = s.getsockname()[1]
    cfg = root / "app.ini"
    cfg.write_text(f"""RUN_MODE = prod
[database]
DB_TYPE = sqlite3
PATH = {root}/test.db
[repository]
ROOT = {root}/repos
[server]
DOMAIN = {HOST}
HTTP_ADDR = {HOST}
HTTP_PORT = {port}
ROOT_URL = http://{HOST}:{port}/
APP_DATA_PATH = {root}/data
DISABLE_SSH = true
OFFLINE_MODE = true
LFS_START_SERVER = false
[security]
INSTALL_LOCK = true
SECRET_KEY = {secrets.token_hex(32)}
INTERNAL_TOKEN = {secrets.token_hex(32)}
[service]
DISABLE_REGISTRATION = true
REQUIRE_SIGNIN_VIEW = true
ENABLE_NOTIFY_MAIL = false
[mailer]
ENABLED = false
[actions]
ENABLED = false
[cron]
ENABLED = false
[federation]
ENABLED = false
[log]
MODE = console
LEVEL = Error
""", encoding="utf-8")
    command = [str(binary), "--work-path", str(root), "--config", str(cfg)]
    env = {k: os.environ[k] for k in ["PATH", "LANG", "SystemRoot"] if k in os.environ}
    env.update(HOME=str(root), USERPROFILE=str(root), XDG_CONFIG_HOME=str(root / "user"),
               GIT_CONFIG_NOSYSTEM="1", TMPDIR=str(root))
    opts = dict(cwd=root, env=env, stdin=subprocess.DEVNULL)
    subprocess.run(command + ["migrate"], **opts, capture_output=True, check=True, timeout=60)
    created = subprocess.run(command + ["admin", "user", "create", "--username", USER,
        "--email", "test@example.invalid", "--random-password", "--must-change-password=false",
        "--access-token", "--access-token-scopes", "write:repository,write:issue,write:user"],
        **opts, capture_output=True, check=True, timeout=35, text=True)
    token = re.search(r"(?i)access token[^\n]*?([0-9a-f]{40})\b", created.stdout)
    require(token, "No disposable local token returned")
    return command, opts, port, token.group(1)


class Client:
    def __init__(self, port, token):
        self.port = port
        self.auth = {"Authorization": "token " + token, "Content-Type": "application/json"}

    def request(self, method, path, payload=None, expected=200):
        # No redirects or proxy support. The only permitted target is the temporary local process.
        connection = http.client.HTTPConnection(HOST, self.port, timeout=10)
        try:
            data = json.dumps(payload) if payload is not None else None
            connection.request(method, "/api/v1" + path, data, self.auth)
            response = connection.getresponse()
            require(response.status == expected, f"{method} {path} returned {response.status}")
            return None if response.status == 204 else json.load(response)
        finally:
            connection.close()


@contextmanager
def server(command, opts, port, token):
    process = subprocess.Popen(command + ["web"], **opts,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        client = Client(port, token)
        for attempt in range(150):
            require(process.poll() is None, "Local Gitea exited during startup")
            try:
                version = client.request("GET", "/version")["version"]
                require(version == VERSION, f"Expected Gitea {VERSION}")
                break
            except (OSError, http.client.HTTPException):
                time.sleep(0.1)
        else:
            raise TimeoutError("Local Gitea did not become ready")
        yield client
    finally:
        process.terminate()
        try:
            process.wait(15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
