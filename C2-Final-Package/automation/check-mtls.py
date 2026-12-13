"""Exercise the lab gateway with independent TLS connections."""
import argparse
import http.client
import platform
import socket
import ssl
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("state", type=Path, help="Lab state directory on the rehearsal host")
state = parser.parse_args().state
print(f"{platform.system()} | Python {platform.python_version()} | {ssl.OPENSSL_VERSION}")


def context(identity=None):
    ctx = ssl.create_default_context(cafile=state / "ca/root.pem")
    if identity:
        ctx.load_cert_chain(state / identity / "client.pem", state / identity / "client.key")
    return ctx


for name, identity, expected in [
    ("Enrolled client", "windows", 200),
    ("No client certificate", None, 400),
    ("Trusted gateway-client at the Windows endpoint", "gateway", 403),
]:
    conn = http.client.HTTPSConnection("localhost", 18443, context=context(identity), timeout=5)
    try:
        conn.request("GET", "/")
        response = conn.getresponse()
        body = response.read().decode().strip()
        print(f"{name}: HTTP {response.status} {response.reason}")
        if response.status == 200:
            print(body)
        if response.status != expected or (expected == 200 and body != "Authenticated gateway reached backend"):
            raise SystemExit("Unexpected gateway response")
    finally:
        conn.close()

# Connect to the same local port while checking an intentionally different DNS name.
with socket.create_connection(("localhost", 18443), timeout=5) as sock:
    try:
        with context("windows").wrap_socket(sock, server_hostname="other.invalid"):
            raise SystemExit("Unexpectedly accepted a mismatched server name")
    except ssl.SSLCertVerificationError as err:
        print(f"Wrong server name: {err.verify_message}")
        if err.verify_code != 62:
            raise
