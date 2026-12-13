# What happened when I ran the lab

I ran the launcher from PowerShell. It tests the services twice, first with curl and SSH inside Ubuntu, then with Python running directly on Windows 11. Both HTTPS clients use the same enrolled identity. To repeat the rehearsal from the package folder, run `.\automation\lab.cmd`.

## Testing four identities and trust conditions on both operating systems

I repeated the same four checks from two clients on the lab host, Ubuntu 22.04.5 LTS in WSL and native Python on Microsoft Windows 11 Home. Each check opened a fresh connection to the live gateway at localhost:18443. The [test script](automation/check-mtls.py) reads the lab credentials in place and exits with an error if the response differs from the expectation. These tests use the lab root explicitly.

**Enrolled client.** I expected HTTP 200 and the backend's response text. Checking the body matters because a response from the gateway alone would not show that the request reached the backend.

**Missing certificate.** I kept the URL and trusted root the same and omitted the client credential. I expected nginx to return HTTP 400. This checks whether an anonymous caller can use the service.

**Valid certificate for the wrong role.** I presented the gateway-client credential, issued by the same trusted CA, at the gateway's inbound endpoint. That identity belongs on the gateway-to-backend connection. I expected HTTP 403 because this endpoint admits windows-client. This check uses the co-located rehearsal operator's access to the lab state.

**Wrong server name.** I connected to the same local port and asked the client to verify the server as other.invalid. I expected certificate verification to fail before an HTTP request was sent. This tests whether the client itself checks the identity of the server.

### Ubuntu commands and actual output

From the package root in Ubuntu:

    cd automation
    python3 check-mtls.py ~/.local/share/c2-identity-lab

    Linux | Python 3.10.12 | OpenSSL 3.0.2 15 Mar 2022
    Enrolled client: HTTP 200 OK
    Authenticated gateway reached backend
    No client certificate: HTTP 400 Bad Request
    Trusted gateway-client at the Windows endpoint: HTTP 403 Forbidden
    Wrong server name: Hostname mismatch, certificate is not valid for 'other.invalid'.

### Windows commands and actual output

From the package root in PowerShell, the first command locates the credential directory. The second runs the test using Windows Python.

    $state = (wsl -d Ubuntu -- bash -c 'wslpath -w ~/.local/share/c2-identity-lab').Trim()
    python .\automation\check-mtls.py $state

    Windows | Python 3.12.6 | OpenSSL 3.0.15 3 Sep 2024
    Enrolled client: HTTP 200 OK
    Authenticated gateway reached backend
    No client certificate: HTTP 400 Bad Request
    Trusted gateway-client at the Windows endpoint: HTTP 403 Forbidden
    Wrong server name: Hostname mismatch, certificate is not valid for 'other.invalid'.

All four checks produced the expected result on both operating systems. The HTTP 403 shows that even a credential signed by the lab CA can be refused for the wrong role. The hostname error came from the client during TLS verification.

## Logging in with SSH

The launcher asked the remote server to run `id -un`. My SSH client checked the server against its trusted host CA. With the operator certificate, I expected to see the remote account name, and the server returned `labadmin`. I then requested the same login with the guest certificate. This time the output was `labadmin@localhost: Permission denied (publickey).` The user CA had signed both certificates, but only one named the principal permitted for that account. The exact invocations are in [verify.sh](automation/verify.sh).

## Rotating a certificate while requests were running

I ran `.\automation\lab.cmd rotate` and watched for two things. I wanted each sampled request to succeed, and I wanted the gateway to present the newly issued certificate. The [rotation script](automation/rotation-demo.sh) reported:

    10 successful requests across rotation; old serial=1EBDCA9FA90624FDDBB0B97DE75E4CCDC76F1B0A; served serial=8BB788CFD608AD08B92D054D76964A6C3EC4FE

All ten sampled requests reached the backend. Reading the serial back from the live gateway confirmed it had switched certificates.

## Revocation and privileged access

During setup, `bash revocation-demo.sh` was run from the automation folder in Ubuntu. The expected result was a refusal for the revoked client and success for its replacement. The script printed `Revoked client: HTTP 400`. After replacement, the response was `Authenticated gateway reached backend`.

The privileged-access check used the SSH and sudo command under “Test privileged access” in the [operator guide](automation/README.md). An incorrect one-time code was expected to fail and returned exit status 1. A current code returned exit status 0 and printed the privileged user ID, `0`.

## What I still need to verify

The Windows results above came from Windows 11 with an explicitly trusted root. I still need to enroll a Windows Server 2022 machine in its certificate store and repeat the accepted and refused requests there.

