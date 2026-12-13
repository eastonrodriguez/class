#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
d="${STATE:-$HOME/.local/share/c2-identity-lab}"
serial=$(openssl x509 -in "$d/windows/client.pem" -noout -serial | cut -d= -f2)
bash lab.sh revoke "$(python3 -c 'import sys; print(int(sys.argv[1],16))' "$serial")"
sleep 1
code=$(curl -sS -o /dev/null -w '%{http_code}' --cacert "$d/ca/root.pem" --cert "$d/windows/client.pem" --key "$d/windows/client.key" https://localhost:18443/)
echo "Revoked client: HTTP $code"
[[ $code == 400 || $code == 403 ]]
bash lab.sh rotate windows-client
sleep 1
bash verify.sh
