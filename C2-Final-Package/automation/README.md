# C2 identity lab

## Quick start on this PC

Open Docker Desktop and double-click **lab.cmd** in this folder, or run it from PowerShell to keep the output visible. It initializes credentials on first use, starts the services, renews the SSH demo certificates, and tests Linux and native Windows access. From any PowerShell directory:

    $lab = "$HOME\OneDrive\Documents\New project\c2-lab\lab.cmd"
    & $lab

Use `& $lab rotate` for the rotation demo and `& $lab stop` to stop the lab. The default launcher targets the Ubuntu WSL distro and its default credential directory. Server 2022 enrollment is described below.

## Linux prerequisites

Run commands from this folder in Ubuntu WSL. Docker Desktop must have integration enabled for that distro. Dependencies are Docker Compose v2, bash, flock, OpenSSH client, curl, OpenSSL, and Python 3 with cryptography. The verified deployment uses three containers on one machine. Docker publishes only loopback ports.

## Start and test

On a fresh checkout, run:

    bash lab.sh init
    bash lab.sh up
    bash verify.sh
    bash rotation-demo.sh
    bash revocation-demo.sh

On an existing installation skip init. Use bash lab.sh down to stop services. Credentials survive under ~/.local/share/c2-identity-lab in the WSL filesystem. Set STATE to a new private Linux directory for a fresh enrollment. Keep scripts LF-terminated.

## Trust paths

    Windows client -> localhost:18443 nginx gateway -> backend:443 nginx API
    SSH client -> localhost:22444 sshd -> labadmin -> TOTP-protected sudo id
    X.509 root -> issuing CA -> gateway/server, backend/server, gateway/client, windows/client
    SSH host CA -> localhost host certificate
    SSH user CA -> labadmin or guest certificate

Both HTTPS hops authenticate both parties. The gateway accepts the windows-client identity. The backend accepts gateway-client. The SSH client pins its host CA and the server trusts the user CA. The guest principal is deliberately unauthorized for labadmin.

## CA handling and renewal

The operator running lab.sh approves issuance. P-256 root validity is 10 years, issuing CA one year, and leaves seven days. By default the root private key exists only in memory during bootstrap and is discarded. For a recoverable lab root, on a fresh deployment set OFFLINE_ROOT to an unused file on removable encrypted storage before init. Enter the encryption passphrase and disconnect the medium after initialization. This bootstrap generates both CAs on the WSL host. A physically isolated root ceremony requires generating the issuing key and CSR online and signing the CSR on a disconnected machine.

The WSL user owns the issuing keys. Each service mounts only its own directory read-only. The provisioning account also controls client identities in this single-host lab. Issuance records are in ca/issued.jsonl and ca/ssh-issued.log. Review with:

    d="$HOME/.local/share/c2-identity-lab"
    tail "$d/ca/issued.jsonl" "$d/ca/ssh-issued.log"
    ssh-keygen -Lf "$d/ssh-client/operator-cert.pub"

Use bash lab.sh rotate NAME for localhost, backend, gateway-client, or windows-client. Each command stages a new identity and gracefully reloads nginx. Re-enroll a remote Windows client after rotating its key. Run bash lab.sh refresh before the seven-day issuing CRL expires. The root CRL lasts one year. bash lab.sh revoke DECIMAL_SERIAL adds a certificate to the issuing CRL and reloads both services. revocation-demo.sh revokes and replaces the Windows credential.

The Ed25519 host certificate lasts seven days and the user certificate eight hours. Use bash lab.sh renew-ssh before expiry. bash lab.sh revoke-ssh guest denies the guest public key and its certificates. Replace a compromised key before re-enrollment. Renewal here is script-triggered. The rotation demo triggers renewal while repeatedly making authenticated requests and compares the served serial with the new certificate.

## Test privileged access

Enroll the first line of the private ssh-server/totp file in your authenticator as a time-based six-digit token. Keep the seed out of recordings. From WSL:

    d="$HOME/.local/share/c2-identity-lab"
    ssh -F /dev/null -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$d/ssh-client/known_hosts" -i "$d/ssh-client/operator" -p 22444 -t labadmin@localhost 'sudo /usr/bin/id -u'

A current code returns 0. An incorrect code fails. The labadmin sudo rule permits only /usr/bin/id. The container copies the enrollment seed at startup. Use an independent authenticator for a live demonstration.

## Windows client

Windows 11 can run the two mTLS requests with native Python 3. In PowerShell on the development machine:

    $d = '\\wsl.localhost\Ubuntu\home\byuwhy1\.local\share\c2-identity-lab'
    python .\windows-client.py "$d\windows" --root "$d\ca\root.pem"

For the graded Server 2022 run, install Python 3 on the VM. Transfer ca/root.pem, ca/issuer.pem, windows/client.pem and windows/client.key over an authenticated private channel into one directory readable only by the intended Windows account. Verify the root SHA-256 fingerprint against the CA host. Copy Enroll-Windows.ps1 and windows-client.py together. To keep the localhost certificate and loopback binding, forward Server 2022 port 18443 to the Docker host loopback across an existing authorized SSH connection:

    ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:18443:127.0.0.1:18443 user@docker-host

The forwarding login is an existing account on the Docker host, distinct from the lab SSH container. Alternatively deploy the Linux services inside a Linux VM with a private gateway IP, change the gateway SAN and client URL to its private DNS name, and bind that interface. From the intended Windows user session run:

    .\Enroll-Windows.ps1 -Bundle C:\C2Enrollment

The script installs the root and intermediate in CurrentUser certificate stores and tests both a successful Windows request and anonymous refusal. Record its certificate thumbprints for cleanup through certmgr.msc. The development Windows 11 test uses explicitly scoped trust.

## Observed results on the development machine

| Check | Actual result |
|---|---|
| Linux authenticated request across both hops | Authenticated gateway reached backend |
| Windows 11 Python client | 200 Authenticated gateway reached backend |
| Linux and Windows 11 without client certificate | HTTP 400 |
| SSH correct principal with CA-pinned host | labadmin |
| SSH wrong principal | Permission denied (publickey) |
| SSH session, invalid then valid sudo TOTP | Exit 1, then exit 0 with UID 0 |
| Gateway rotation | 10 successful requests during rotation; new serial served |
| Revoked client | HTTP 400; replacement credential passed verify.sh |

Server 2022 trust-store enrollment, its mTLS demo, and a physically separate CA host have not been verified.
