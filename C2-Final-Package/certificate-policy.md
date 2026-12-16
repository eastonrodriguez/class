# How I use certificates in the lab

A certificate gives a service or user a name that another system can check. When two systems connect, each can check that the other holds the private key paired with its certificate. I also check the name on the certificate. For example, the gateway accepts a client named `windows-client`. If I give it a genuine lab certificate for `gateway-client`, it refuses the request because that name belongs on a different connection.

## Who approves a certificate?

I approve enrollment by running the lab scripts from my Ubuntu WSL account. The scripts create keys for the users and services described below. They run locally, with no separate approval step. Someone with control of that account could issue credentials, which makes it the most important account to protect.

For the rehearsal, Windows and Ubuntu both used the same `windows-client` certificate and key. A successful request shows that the caller had that key. To tell which system made a request during testing, I recorded where I ran each command.

## Who signs the certificates?

For HTTPS, I use two certificate authorities (CAs). A CA signs certificates so other systems can check who issued them. **C2 Lab Root** is the starting point for trust. It signs its own certificate, which lasts 3,650 days. It also signs the certificate for **C2 Lab Issuing** and the root's list of revoked certificates.

C2 Lab Issuing lasts 365 days and handles everyday requests. It can issue certificates for clients and servers. The root allows one level of CA below it, and the issuing CA allows none below itself. Both use ECDSA P-256 keys and SHA-256 signatures.

SSH has its own two authorities. The **host CA** signs the SSH server's key so my client can recognize the server. The **user CA** signs user keys so the server can check who may log in. Both use Ed25519 keys. I install their trusted public keys directly. Those CA keys have no built-in expiry date, but each certificate they sign has one.

## Which names can use HTTPS?

The issuing CA gives each of the following identities its own P-256 key and a certificate with a random serial number. Each certificate can be used for its assigned client or server role and expires seven days after issuance. Its start time is set one minute early to allow for small differences between clocks.

**localhost** is the gateway's server identity. Its certificate covers the name `localhost` and the address `127.0.0.1`. My Windows and Ubuntu clients check that the name they requested appears on the certificate.

**windows-client** is the identity the gateway expects from the caller. Before forwarding a request, the gateway checks who signed the certificate and checks that its subject is exactly `CN=windows-client`.

**backend** is the API's server identity. When the gateway opens a second connection, it looks up `backend` by its Docker name. It checks the API's name, the certificates that link it to the lab CA, and the list of revoked certificates.

**gateway-client** is the identity the gateway presents on that second connection. The API accepts the request only if the certificate passes verification and its subject is exactly `CN=gateway-client`. This is why the gateway has two keys. It acts as a server when Windows calls it and as a client when it calls the API.

## Who can log in over SSH?

My SSH client connects to `localhost` on port `22444`. Its `known_hosts` file identifies the host CA it trusts for that address. The server presents a certificate with the ID `c2-host`, valid for the name `localhost`. That certificate expires seven days after signing.

The server checks the account name listed on the user's certificate. SSH calls this name a *principal*. The operator certificate has ID `c2-admin` and principal `labadmin`. The test certificate has ID `c2-guest` and principal `guest`. Both expire eight hours after signing. As with HTTPS, SSH certificates become valid one minute early. Only the `labadmin` account is allowed to log in. The server also checks its list of blocked keys. Password login, direct root login, and login through individual entries in `authorized_keys` are disabled.

Logging in and running a privileged command are separate steps. Once logged in as `labadmin`, I can use `sudo` to run `/usr/bin/id` as root. For that command, the system asks for a current time-based one-time code (TOTP).

## Where do the private keys stay?

I created the root key inside WSL on the lab host. In the setup I tested, the key existed in memory during setup and was never saved to disk. The script can save an encrypted copy at a location selected with `OFFLINE_ROOT`. Even with that option, the key is created on the lab host. A signing session on a physically disconnected machine and recovery from a saved root key remain untested.

The lab stores its files under `~/.local/share/c2-identity-lab`. The setup uses `umask 077` so newly created private files are accessible only to their owner under normal Linux permissions. The issuing CA's key at `ca/issuer.key` is unencrypted, and the SSH signing keys have no passphrase. Each service container can read its own credentials through a read-only mount. A compromised service could still copy the keys it can read.

In the Windows 11 test, Python loaded the trusted root and the client certificate and key from files. For Server 2022, the enrollment script installs the public root in `CurrentUser\Root` and the public issuing certificate in `CurrentUser\CA`. The client's private key stays in a file. I still need to run and verify that enrollment on Server 2022.

## How do I renew access?

I run the lifecycle commands from the `automation` folder in Ubuntu. Before an HTTPS certificate expires, I run `bash lab.sh rotate NAME`, replacing `NAME` with one of the four HTTPS identities above. The script creates a new key and certificate, checks the nginx settings, and reloads the services. If the client is on another machine, I need to transfer its replacement credential there. The previous certificate remains usable until it expires or I revoke it.

For SSH, `bash lab.sh renew-ssh` signs the existing operator and host keys again and reloads the SSH server. Starting the lab through the launcher also renews the guest test certificate. These steps are triggered by commands. There is no scheduled background renewal.

## What happens if a key is lost or exposed?

**HTTPS client or service key.** I find the certificate's decimal serial number in `ca/issued.jsonl` and run `bash lab.sh revoke DECIMAL_SERIAL`. The script records the number in `ca/revoked.json`, updates the signed certificate revocation list (CRL), and reloads nginx. I then test the old credential on a fresh connection and test its replacement. This checks new connections. It does not establish whether an earlier session has ended. The Windows and Ubuntu Python test clients check the gateway's signature chain and name but do not load a CRL. If the gateway's server key is exposed, I also need to update how those clients check or trust the server.

**Issuing CA.** The issuing CA's revocation list lasts seven days. I run `bash lab.sh refresh` before it expires. The root's list lasts 365 days, and a refresh reuses that original list. Because the tested setup discarded the root key, I cannot use it to renew or revoke the issuing CA or sign a fresh root list. Before that deadline, or if the issuing key is compromised, I would need to rebuild the CA setup and give clients and services new trusted certificates and keys where needed. I have not rehearsed that recovery.

**SSH key.** For an exposed user key, `bash lab.sh revoke-ssh operator` or `bash lab.sh revoke-ssh guest` adds the public key to the server's blocked list. Signing it again leaves it blocked, so the user needs a fresh key. For an exposed host key, I would replace the server key and certificate and configure clients to reject the old key. If an SSH CA key were exposed, I would replace its trusted public key everywhere it is used and reissue the affected certificates. Host-key and CA replacement are manual.

## How can I check what was issued?

For HTTPS, `ca/issued.jsonl` records the UTC time, certificate subject and decimal serial number. For SSH, `ca/ssh-issued.log` records the UTC time, whether the signer was the host or user CA, the certificate ID, and the principal. The operator can edit these local files. They help trace issuance but cannot independently prove who approved it.

I also inspected the saved public certificates. OpenSSL showed that C2 Lab Issuing signed the gateway certificate and that it covers both `localhost` and `127.0.0.1`. It confirmed that the issuing CA cannot have another CA beneath it. OpenSSH showed `c2-admin` as the operator certificate ID and `labadmin` as its principal. The [verification report](verification.md) shows what happened when I used these credentials.

The implementation is in the [CA script](automation/ca.py), [lifecycle commands](automation/lab.sh), [gateway configuration](automation/gateway.conf), [backend configuration](automation/backend.conf), and [SSH configuration](automation/sshd_config).
