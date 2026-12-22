"""A small client for the Bank of Anthos web frontend.

The seeder and the steady-state measurement use the same pages a real person
would (sign up, log in, deposit, pay), so they exercise the whole bank.

Only the Python standard library is used.
"""

import base64
import contextlib
import http.client
import json
import subprocess
import time
import uuid
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlencode, urlparse

NAMESPACE = "chaosbank"
PORT = 18081
PASSWORD = "chaosbank-demo"  # fake users in a local lab only

# An outside bank for deposits. Any routing number except the local one works.
EXTERNAL_ACCOUNT = "9099791699"
EXTERNAL_ROUTING = "808889588"


def usernames(count):
    return [f"seed_user{n:02d}" for n in range(1, count + 1)]


@contextlib.contextmanager
def tunnel():
    """Open a port-forward to the frontend and close it afterwards."""
    proc = subprocess.Popen(
        ["kubectl", "-n", NAMESPACE, "port-forward", "svc/frontend", f"{PORT}:80"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(40):
            if proc.poll() is not None:
                raise SystemExit("port-forward failed. Is the cluster up? Try: make status")
            try:
                request("GET", "/login")
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise SystemExit("the frontend did not answer within 20 seconds")
        yield
    finally:
        proc.terminate()
        proc.wait()


def request(method, path, form=None, token=None):
    """Send one request without following redirects. Returns (status, headers, body)."""
    headers = {}
    body = None
    if form is not None:
        body = urlencode(form)
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if token:
        headers["Cookie"] = f"token={token}"
    conn = http.client.HTTPConnection("localhost", PORT, timeout=30)
    try:
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        return response.status, response.headers, response.read().decode("utf-8", "replace")
    finally:
        conn.close()


def _token_from(headers):
    for value in headers.get_all("Set-Cookie") or []:
        cookie = SimpleCookie(value)
        if "token" in cookie and cookie["token"].value:
            return cookie["token"].value
    return None


def login(username):
    """Return a session token, or None if the login failed."""
    _, headers, _ = request("POST", "/login", {"username": username, "password": PASSWORD})
    return _token_from(headers)


def signup(username):
    """Create a fake user and return a session token."""
    _, headers, _ = request("POST", "/signup", {
        "username": username, "password": PASSWORD, "password-repeat": PASSWORD,
        "firstname": "Seed", "lastname": "User", "birthday": "1990-01-01",
        "timezone": "-5", "address": "1 Test Street", "state": "NY",
        "zip": "10001", "ssn": "000-00-0000",
    })
    token = _token_from(headers)
    if not token:
        raise SystemExit(f"could not create user {username}")
    return token


def account_id(token):
    """The account number is inside the login token (a JWT). We only read it."""
    payload = token.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    return json.loads(base64.urlsafe_b64decode(payload))["acct"]


def home_page(token):
    status, _, body = request("GET", "/home", token=token)
    loaded = (status == 200 and 'id="current-balance"' in body
              and "$---" not in body and "Could Not Load" not in body)
    return loaded, body


def _succeeded(status, headers):
    """The frontend reports the result in the redirect, as ?msg=..."""
    query = parse_qs(urlparse(headers.get("Location", "")).query)
    return status == 303 and query.get("msg", [""])[0].endswith("successful")


def deposit(token, dollars):
    status, headers, _ = request("POST", "/deposit", {
        "account": "add",
        "external_account_num": EXTERNAL_ACCOUNT,
        "external_routing_num": EXTERNAL_ROUTING,
        "amount": f"{dollars:.2f}",
        "uuid": str(uuid.uuid4()),
    }, token=token)
    return _succeeded(status, headers)


def pay(token, recipient_account, cents):
    status, headers, _ = request("POST", "/payment", {
        "account_num": recipient_account,
        "amount": f"{cents // 100}.{cents % 100:02d}",
        "uuid": str(uuid.uuid4()),
    }, token=token)
    return _succeeded(status, headers)
