# C2 | Zero-trust identity and PKI

This lab authenticates clients at two HTTPS services, admits SSH users by certificate principal, and requires TOTP for a privileged command. The verified deployment runs on Cybersteve, a Windows 11 Home computer with Ubuntu WSL and Docker Desktop.

## Contents

| Deliverable | Where to start |
|---|---|
| Architecture | [Network and trust diagram](architecture.svg) |
| Certificate policy | [Issuance, protection, renewal and revocation](certificate-policy.md) |
| Verification | [Commands, expected behavior and observed output](verification.md) |
| Automation | [Launcher](automation/lab.cmd) and [operator guide](automation/README.md) |
| Reflection | [Lessons learned](lessons-learned.md) |

## Rebuild on a clean machine

Install Windows Python 3, Docker Desktop with Compose v2, and an Ubuntu WSL 2 distribution named Ubuntu. Enable Docker Desktop's WSL integration for Ubuntu and start Docker Desktop. In Ubuntu install the client and CA dependencies:

    sudo apt-get update
    sudo apt-get install -y python3-cryptography openssh-client curl openssl util-linux

Extract the package. Open PowerShell in the directory containing this README and run:

    .\automation\lab.cmd
    .\automation\lab.cmd rotate

The first command initializes the CA and enrolls identities on first use, starts three containers and runs the Linux and native Windows checks. The second rotates the gateway certificate under traffic. Allow Docker to pull the nginx and Debian images on the first run. Local ports 18443 and 22444 must be available. Stop the lab with:

    .\automation\lab.cmd stop

The Docker network and containers are disposable. Lab keys persist in the WSL user's ~/.local/share/c2-identity-lab. The archive contains source and documentation only.

## Scope of the evidence

The Windows client results came from Windows 11 using an explicit root certificate. The Server 2022 enrollment script is included; Server 2022 certificate-store installation and mTLS remain unverified. Bootstrap ran under WSL. A physically isolated root signing ceremony remains outstanding.
