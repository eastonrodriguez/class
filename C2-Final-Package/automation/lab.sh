#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
export STATE="${STATE:-$HOME/.local/share/c2-identity-lab}"
mkdir -p "$STATE"
exec 9>"$STATE/lifecycle.lock"
flock 9
dc() { docker compose -p c2identity "$@"; }
s="$STATE/ssh-server"
u="$STATE/ssh-client"
ca="$STATE/ca"
sign() {
  ssh-keygen -q -s "$ca/$1-ca" -I "$2" -n "$3" -V "$4" "${@:5}"
  printf '%s %s %s %s\n' "$(date -u +%FT%TZ)" "$1" "$2" "$3" >> "$ca/ssh-issued.log"
}
initialize() {
  test ! -e "$ca" || { echo "CA already initialized"; exit 1; }
  python3 ca.py init
  mkdir "$s" "$u"
  for dest in "$ca/user-ca" "$ca/host-ca" "$s/host" "$u/operator" "$u/guest"; do
    ssh-keygen -q -t ed25519 -N '' -f "$dest"
  done
  cp "$ca/user-ca.pub" "$s/"
  touch "$s/revoked"
  sign host c2-host localhost -1m:+7d -h "$s/host.pub"
  sign user c2-admin labadmin -1m:+8h "$u/operator.pub"
  sign user c2-guest guest -1m:+8h "$u/guest.pub"
  echo "@cert-authority [localhost]:22444 $(cat "$ca/host-ca.pub")" > "$u/known_hosts"
  { head -c 20 /dev/urandom | base32; echo '" TOTP_AUTH'; echo '" DISALLOW_REUSE'; } > "$s/totp"
}
case "${1:-}" in
init) initialize ;;
start)
  if [[ ! -e "$ca" ]]; then initialize; fi
  dc up -d --wait
  sign user c2-admin labadmin -1m:+8h "$u/operator.pub"
  sign user c2-guest guest -1m:+8h "$u/guest.pub"
  sign host c2-host localhost -1m:+7d -h "$s/host.pub"
  dc kill -s HUP ssh
  ;;
up) dc up -d --build ;;
down) dc down ;;
rotate|revoke|refresh)
  python3 ca.py "$@"
  for svc in backend gateway; do dc exec -T "$svc" nginx -t; dc exec -T "$svc" nginx -s reload; done ;;
renew-ssh)
  sign user c2-admin labadmin -1m:+8h "$u/operator.pub"
  sign host c2-host localhost -1m:+7d -h "$s/host.pub"
  dc kill -s HUP ssh ;;
revoke-ssh)
  # Revoke the underlying public key, including certificates issued for it.
  cat "$u/${2:?operator or guest}.pub" >> "$s/revoked" ;;
*) echo 'Usage: lab.sh init|up|down|rotate NAME|revoke DECIMAL_SERIAL|refresh|renew-ssh|revoke-ssh NAME'; exit 2 ;;
esac
