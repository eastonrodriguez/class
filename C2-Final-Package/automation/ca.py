"""Lab CA. Run from lab.sh under its exclusive lifecycle lock."""
import os, sys, json, ipaddress
from datetime import datetime, timedelta, timezone
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as s
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID as EKU

state = Path(os.environ["STATE"])
ca = state / "ca"
now = datetime.now(timezone.utc)
pem = s.Encoding.PEM

def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)

def key():
    return ec.generate_private_key(ec.SECP256R1())

def private(k):
    return k.private_bytes(pem, s.PrivateFormat.PKCS8, s.NoEncryption())

def issue(name, subject_key, issuer, signing_key, days, depth=None, usage=None, sans=None):
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    builder = (x509.CertificateBuilder().subject_name(subject)
               .issuer_name(issuer.subject if issuer else subject).public_key(subject_key.public_key())
               .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=1))
               .not_valid_after(now+timedelta(days=days))
               .add_extension(x509.BasicConstraints(depth is not None, depth), True)
               .add_extension(x509.KeyUsage(True, False, False, False, False, depth is not None,
                                            depth is not None, False, False), True)
               .add_extension(x509.SubjectKeyIdentifier.from_public_key(subject_key.public_key()), False)
               .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(signing_key.public_key()), False))
    if usage:
        builder = builder.add_extension(x509.ExtendedKeyUsage([usage]), False)
    if sans:
        builder = builder.add_extension(x509.SubjectAlternativeName(sans), False)
    cert = builder.sign(signing_key, hashes.SHA256())
    with (ca / "issued.jsonl").open("a") as log:
        print(json.dumps(dict(time=now.isoformat(), subject=name, serial=str(cert.serial_number))), file=log)
    return cert

def crl(cert, k, serials, days):
    builder = x509.CertificateRevocationListBuilder().issuer_name(cert.subject).last_update(now-timedelta(minutes=1)).next_update(now+timedelta(days=days))
    for n in serials:
        entry = x509.RevokedCertificateBuilder().serial_number(n).revocation_date(now).build()
        builder = builder.add_revoked_certificate(entry)
    return builder.sign(k, hashes.SHA256()).public_bytes(pem)

action = sys.argv[1]
if action == "init":
    ca.mkdir()
    root_key, inter_key = key(), key()
    root = issue("C2 Lab Root", root_key, None, root_key, 3650, 1)
    inter = issue("C2 Lab Issuing", inter_key, root, root_key, 365, 0)
    save(ca/"root.pem", root.public_bytes(pem))
    save(ca/"root.crl", crl(root, root_key, [], 365))
    if os.environ.get("OFFLINE_ROOT"):
        from getpass import getpass
        dest = Path(os.environ["OFFLINE_ROOT"])
        with dest.open("xb") as out:
            out.write(root_key.private_bytes(pem, s.PrivateFormat.PKCS8, s.BestAvailableEncryption(getpass("Offline root passphrase: ").encode())))
    save(ca/"issuer.pem", inter.public_bytes(pem))
    save(ca/"issuer.key", private(inter_key))

inter = x509.load_pem_x509_certificate((ca/"issuer.pem").read_bytes())
ik = s.load_pem_private_key((ca/"issuer.key").read_bytes(), None)
trust = inter.public_bytes(pem) + (ca/"root.pem").read_bytes()
roles = [("gateway","server","localhost",EKU.SERVER_AUTH), ("backend","server","backend",EKU.SERVER_AUTH),
         ("gateway","client","gateway-client",EKU.CLIENT_AUTH), ("windows","client","windows-client",EKU.CLIENT_AUTH)]
for folder, prefix, name, usage in roles:
    d = state/folder
    d.mkdir(exist_ok=True)
    save(d/"trust.pem", trust)
    if action == "init" or (action == "rotate" and name == sys.argv[2]):
        k = key()
        sans = [x509.DNSName(name)] if usage == EKU.SERVER_AUTH else None
        if name == "localhost":
            sans.append(x509.IPAddress(ipaddress.ip_address("127.0.0.1")))
        cert = issue(name, k, inter, ik, 7, usage=usage, sans=sans)
        save(d/(prefix+".key"), private(k))
        save(d/(prefix+".pem"), cert.public_bytes(pem) + inter.public_bytes(pem))
revoked = ca/"revoked.json"
serials = set(json.loads(revoked.read_text()) if revoked.exists() else [])
if action == "revoke":
    serials.add(int(sys.argv[2]))
    save(revoked, json.dumps(sorted(serials)).encode())
bundle = crl(inter, ik, sorted(serials), 7) + (ca/"root.crl").read_bytes()
for folder in ["backend", "gateway"]:
    save(state/folder/"crls.pem", bundle)
