# My C2 identity and PKI lab

I built this lab to answer a practical question. When a request reaches my backend, how does the backend know who sent it? My Windows client identifies itself to a gateway, and the gateway uses its own certificate to reach the backend. For administration, I use a short-lived SSH certificate to log in and a one-time code to run a privileged command. I used my Windows 11 Home computer as the lab host. I ran the lab with Ubuntu WSL and Docker Desktop.

## A guide to the project

Start with the [architecture diagram](architecture.svg) to follow a request across the two services. The [certificate policy](certificate-policy.md) explains who can issue each identity and what I do when a certificate expires or needs to be revoked.

The [verification report](verification.md) walks through the commands I ran and the responses I saw. To try the same checks yourself, use the [Windows launcher](automation/lab.cmd) and [operator guide](automation/README.md). I collected the changes I would make on a second build in [lessons learned](lessons-learned.md).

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
