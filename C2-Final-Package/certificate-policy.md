# Certificate policy and operating practice

I approve enrollment by signing in to the WSL provisioning account and running the lab scripts. Only the named lab identities are enrolled. Anyone who controls that account can issue credentials, which is why its role matters.

## What each authority signs

For HTTPS, I used two ECDSA P-256 authorities. C2 Lab Root lasts 3,650 days and signs the intermediate certificate and the root revocation list. C2 Lab Issuing lasts 365 days and handles everyday enrollment. Each certificate it issues lasts seven days and is restricted to either server or client authentication.

For SSH, I used separate Ed25519 authorities for hosts and users. The host CA signs a seven-day certificate for localhost so my SSH client can verify the server. The user CA signs eight-hour certificates. I used the labadmin principal for the accepted login and guest to test whether the server would refuse a valid certificate issued for the wrong account.

## Enrollment and authorization

The provisioning script generates distinct TLS keys for the localhost gateway server, backend server, windows-client and gateway-client. The gateway accepts windows-client. The backend accepts gateway-client. Both servers check the presented chain and revocation list before granting access. The gateway also validates the backend's server name. SSH clients trust the host CA through known_hosts. The server trusts the user CA and permits the labadmin account. PAM requires a current TOTP for sudo /usr/bin/id.

## Key custody and audit

Bootstrap creates the root key in process memory and discards it after issuing the intermediate and initial CRL. This run used the online WSL host. An optional encrypted root export exists for removable media; the tested run did not exercise recovery or disconnected signing. Losing the default root prevents signing a new intermediate under that identity. Rebuilding the hierarchy then requires redistributing trust.

The scripts use a restrictive file-creation mask and private Linux state directories. Each container receives a read-only mount of its own credentials. The WSL operator can read issuer and endpoint keys, an important limitation of this rehearsal topology. X.509 issuance records in ca/issued.jsonl identify time, subject and serial. SSH issuance records in ca/ssh-issued.log contain time, CA type, certificate identifier and principal.

## Renewal and incident handling

Run commands from the automation directory in Ubuntu. Use bash lab.sh rotate NAME to issue a replacement key and leaf for localhost, backend, gateway-client or windows-client. nginx checks its configuration and gracefully reloads. Transfer replacement client credentials to enrolled remote clients. Use bash lab.sh revoke DECIMAL_SERIAL to publish a revoked leaf in the CRL. Refresh the issuing CRL with bash lab.sh refresh before its seven-day expiry. The initial root CRL lasts one year. Recovery from issuer compromise in the tested root-discarding setup requires replacing the hierarchy and redistributing trust.

Use bash lab.sh renew-ssh to renew the operator and host certificates. For a compromised enrolled user key, bash lab.sh revoke-ssh operator (or guest) appends the public key to the server denial list. Enroll a fresh key before restoring access. For host-key compromise, replace the host key and certificate and distribute the old key to clients' revocation configuration; automated host-key revocation has not been demonstrated. Renewals are script-triggered.
