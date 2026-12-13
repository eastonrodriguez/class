# Certificate policy and operating practice

I use certificates to answer two questions in this lab. Who is at the other end of a connection, and is that identity allowed to do what it is asking? The first question is answered by a trusted signature and proof that the peer holds the matching private key. The second depends on the service name, client identity, or SSH principal. For example, the gateway refuses a valid gateway-client certificate presented at its Windows-facing endpoint.

## Who can approve and issue credentials

I act as the lab operator through the Ubuntu WSL provisioning account. Running the initialization or signing command is the approval step. The scripts generate the keys locally for a fixed set of identities. There is no public enrollment form, remote signing API, independent approver, or identity check against a directory. Access to this account therefore grants practical control over enrollment. The Windows and Ubuntu rehearsal clients share one windows-client credential, so a successful request identifies the credential holder, not a particular OS or person.

## Which authorities I trust

For HTTPS, C2 Lab Root is a self-signed ECDSA P-256 authority valid for 3,650 days. Its critical basic constraint permits one subordinate CA level. It signs C2 Lab Issuing and the initial root certificate revocation list (CRL). C2 Lab Issuing is valid for 365 days. Its path length is zero, so a valid chain through it cannot contain another intermediate CA. Both CA certificates permit certificate and CRL signing. The CA script signs X.509 certificates and CRLs with ECDSA and SHA-256.

For SSH, I use two independent Ed25519 signing keys. The host CA establishes which server my client may trust. The user CA establishes which principals the server may accept. Their public keys are distributed directly as trust anchors. These CA keys have no built-in expiration date. The host and user certificates they sign do expire.

## What each HTTPS identity can do

The intermediate issues four identities. Each receives its own P-256 key, random certificate serial, critical non-CA basic constraint, and either the server-authentication or client-authentication extended key usage. A leaf expires seven days after issuance. Its validity begins one minute before issuance to allow for small clock differences.

**localhost** identifies the gateway to the Windows and Ubuntu clients. Its server certificate lists both the DNS name localhost and the IP address 127.0.0.1. A client connecting to the same port while verifying a different name must reject it.

**backend** identifies the internal API to the gateway. Its server certificate lists the Docker DNS name backend. The gateway opens a separate HTTPS connection to that name, verifies the server chain and name, and applies its configured CRL bundle.

**windows-client** identifies the caller on the first connection. The gateway requires a trusted client certificate and checks for the exact subject CN=windows-client before forwarding the request.

**gateway-client** identifies the gateway on the second connection. The gateway presents this credential to the API. The API requires successful client verification and the exact subject CN=gateway-client. The gateway's server and client keys are separate, even though both are mounted into the same container.

## What each SSH certificate permits

At enrollment the host CA signs the SSH server's public key with key ID c2-host and principal localhost. The host certificate expires seven days after signing. The client pins the host CA for [localhost]:22444 in its lab known_hosts file and uses strict host checking during verification.

The user CA signs the operator public key with key ID c2-admin and principal labadmin. It also signs the test key with ID c2-guest and principal guest. Both user certificates expire eight hours after signing. SSH validity starts one minute early. The server trusts the user CA, allows only the labadmin account, and checks its denied-key file. A signed guest credential cannot log in as labadmin. Password login, direct root login, and individual authorized_keys entries are disabled.

After login, the separate sudo rule permits labadmin to run /usr/bin/id as root. PAM checks a current TOTP code for that privileged operation. The SSH certificate alone grants no authority to bypass this check.

## Where the keys and trust anchors live

Bootstrap ran on the WSL lab host. By default the root key exists in process memory during initialization and is never written to disk. The optional OFFLINE_ROOT setting exports an encrypted copy to a new operator-selected file. That option still generates the key on the provisioning host. The tested deployment did not perform a physically offline signing ceremony or test root recovery.

The default state directory is ~/.local/share/c2-identity-lab. The scripts use umask 077. The online intermediate key is stored unencrypted in ca/issuer.key, and the SSH signing keys are generated without passphrases. Protection depends on Linux file permissions and the security of the provisioning account. Containers receive read-only mounts of their service directories. Read-only access prevents writes through those mounts but still allows a compromised service to read its own keys.

In the verified Windows 11 run, Python loaded the root explicitly and read its client certificate and key from PEM files. The supplied Windows enrollment script installs the public root in CurrentUser\Root and the public intermediate in CurrentUser\CA. The client private key remains file-based. The Server 2022 trust-store and mTLS run is still pending.

## When to renew or replace a key

From the automation directory in Ubuntu, run bash lab.sh rotate NAME before a TLS leaf expires. NAME is localhost, backend, windows-client, or gateway-client. For that identity the script generates a fresh key and certificate, writes the serving chain, validates the nginx configurations, and gracefully reloads the services. A separately enrolled Windows client needs the replacement credential transferred to it. Rotation alone leaves the old certificate valid until expiry or explicit revocation.

For SSH, bash lab.sh renew-ssh re-signs the existing operator and host public keys and signals sshd to reload. The start action also re-signs the guest test key. Re-signing extends validity while retaining the underlying key. Neither TLS nor SSH renewal runs on a timer in this build. The operator must trigger it before expiry.

## How I withdraw trust

For a compromised TLS leaf, identify the affected subject and serial in ca/issued.jsonl and run bash lab.sh revoke DECIMAL_SERIAL. The CA records the serial in ca/revoked.json, signs an updated issuing CRL, and distributes it with the root CRL to the backend and gateway. The script reloads nginx. Test the old credential on a fresh connection, then issue and test a replacement. A reload does not establish that existing sessions were terminated. The rehearsal Python client checks the gateway's chain and hostname but does not load a CRL, so gateway-server compromise also requires updating the client trust or revocation configuration.

Run bash lab.sh refresh before the issuing CRL's seven-day expiry. It regenerates the issuing CRL and reuses the original root CRL. The root CRL expires after 365 days. In the tested configuration the discarded root key cannot sign a new root CRL, revoke the intermediate, or renew it. Before that deadline, or after compromise of the issuing CA, rebuild the trust hierarchy and redistribute fresh trust anchors and credentials. That recovery path has not been rehearsed.

For a compromised operator or guest SSH key, bash lab.sh revoke-ssh operator or bash lab.sh revoke-ssh guest appends the underlying public key to the file configured by sshd's RevokedKeys directive. Re-signing that same key will not restore access. Recovery requires a new user key. Host-key revocation and SSH CA rollover are manual procedures. A host-key incident requires a replacement host key and certificate plus distribution of the old key to client revocation configurations. A compromised SSH CA requires replacing its trusted public key at every relying client or server and reissuing affected certificates.

## What I can audit and verify

For every X.509 issuance, ca/issued.jsonl records the UTC timestamp, subject and decimal serial. SSH issuance records in ca/ssh-issued.log contain the UTC timestamp, CA type, key ID and principal. The denied-key file and revoked serial list show what is currently blocked. These records live on the provisioning host and are writable by the operator. They do not independently identify who approved each issuance or provide a tamper-resistant history.

I checked the saved public certificates against the scripts. OpenSSL reported the gateway issuer as C2 Lab Issuing, its names as DNS:localhost and IP Address:127.0.0.1, and the intermediate constraint as CA:TRUE, pathlen:0. OpenSSH reported the operator key ID as c2-admin and its principal as labadmin. The [verification report](verification.md) records the live acceptance and refusal tests. The exact implementation is in the [CA script](automation/ca.py), [lifecycle commands](automation/lab.sh), [gateway configuration](automation/gateway.conf), [backend configuration](automation/backend.conf), and [SSH configuration](automation/sshd_config).
