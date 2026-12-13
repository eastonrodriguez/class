#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
d="${STATE:-$HOME/.local/share/c2-identity-lab}"
serial() { openssl x509 -in "$d/gateway/server.pem" -noout -serial; }
before=$(serial)
bash lab.sh rotate localhost > /dev/null &
job=$!
count=0
while kill -0 "$job" 2>/dev/null || (( count < 10 )); do
  curl -fsS --cacert "$d/ca/root.pem" --cert "$d/windows/client.pem" --key "$d/windows/client.key" https://localhost:18443/ >/dev/null
  ((count+=1))
  sleep .1
done
wait "$job"
after=$(serial)
[[ $before != "$after" ]]
served=$(python3 - "$d" <<'PY' | openssl x509 -noout -serial
import socket, ssl, sys
from pathlib import Path
d = Path(sys.argv[1])
ctx = ssl.create_default_context(cafile=d/"ca/root.pem")
ctx.load_cert_chain(d/"windows/client.pem", d/"windows/client.key")
with socket.create_connection(("localhost", 18443), timeout=5) as sock:
    with ctx.wrap_socket(sock, server_hostname="localhost") as tls:
        print(ssl.DER_cert_to_PEM_cert(tls.getpeercert(binary_form=True)))
PY
)
[[ $after == "$served" ]]
echo "$count successful requests across rotation; old $before; served $served"
