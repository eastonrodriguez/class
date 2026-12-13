# Certificate policy and operating practice

The WSL provisioning account acts as the registration authority. Its operator approves enrollment by running the local scripts. Enrollment is limited to the named lab identities. There is no network issuance endpoint or separate approval workflow.

| Authority | Algorithm and validity | What it signs |
|---|---|---|
| C2 Lab Root | ECDSA P-256, 3,650 days | The C2 Lab Issuing intermediate and a root CRL |
| C2 Lab Issuing | ECDSA P-256, 365 days | Seven-day TLS leaves, restricted to server or client authentication |
| SSH host CA | Ed25519 | Seven-day OpenSSH host certificate for localhost |
| SSH user CA | Ed25519 | Eight-hour user certificates for labadmin and the negative-test guest principal |

## Enrollment and authorization

The provisioning script generates distinct TLS keys for the localhost gateway server, backend server, windows-client and gateway-client. The gateway accepts windows-client. The backend accepts gateway-client. Both servers check the presented chain and revocation list before granting access. The gateway also validates the backend's server name. SSH clients trust the host CA through known_hosts. The server trusts the user CA and permits the labadmin account. PAM requires a current TOTP for sudo /usr/bin/id.

## Key custody and audit

Bootstrap creates the root key in process memory and discards it after issuing the intermediate and initial CRL. This run used the online WSL host. An optional encrypted root export exists for removable media; the tested run did not exercise recovery or disconnected signing. Losing the default root prevents signing a new intermediate under that identity. Rebuilding the hierarchy then requires redistributing trust.

The scripts use a restrictive file-creation mask and private Linux state directories. Each container receives a read-only mount of its own credentials. The WSL operator can read issuer and endpoint keys, an important limitation of this rehearsal topology. X.509 issuance records in ca/issued.jsonl identify time, subject and serial. SSH issuance records in ca/ssh-issued.log contain time, CA type, certificate identifier and principal.

## Renewal and incident handling

Run commands from the automation directory in Ubuntu. Use bash lab.sh rotate NAME to issue a replacement key and leaf for localhost, backend, gateway-client or windows-client. nginx checks its configuration and gracefully reloads. Transfer replacement client credentials to enrolled remote clients. Use bash lab.sh revoke DECIMAL_SERIAL to publish a revoked leaf in the CRL. Refresh the issuing CRL with bash lab.sh refresh before its seven-day expiry. The initial root CRL lasts one year. Recovery from issuer compromise in the tested root-discarding setup requires replacing the hierarchy and redistributing trust.

Use bash lab.sh renew-ssh to renew the operator and host certificates. For a compromised enrolled user key, bash lab.sh revoke-ssh operator (or guest) appends the public key to the server denial list. Enroll a fresh key before restoring access. For host-key compromise, replace the host key and certificate and distribute the old key to clients' revocation configuration; automated host-key revocation has not been demonstrated. Renewals are script-triggered.
