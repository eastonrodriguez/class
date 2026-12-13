"""Run with Windows Python 3. Use --root for a one-run trust anchor."""
import argparse
import ssl
import urllib.error
import urllib.request
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("directory", type=Path, help="Folder with client.pem and client.key")
p.add_argument("--root", help="Root PEM; omit to use OS trust")
args = p.parse_args()
for authenticated in [True, False]:
    ctx = ssl.create_default_context(cafile=args.root)
    if authenticated:
        ctx.load_cert_chain(args.directory/"client.pem", args.directory/"client.key")
    try:
        with urllib.request.urlopen("https://localhost:18443/", context=ctx, timeout=5) as response:
            if not authenticated:
                raise RuntimeError("Anonymous client unexpectedly reached backend")
            print(response.status, response.read().decode().strip())
    except urllib.error.HTTPError as err:
        if authenticated or err.code not in (400, 403):
            raise
        print(f"Anonymous client refused: HTTP {err.code}")
