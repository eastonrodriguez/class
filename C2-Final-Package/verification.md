# What happened when I ran the lab

I ran the launcher from PowerShell. It tests the services twice, first with curl and SSH inside Ubuntu, then with Python running directly on Windows 11. Both HTTPS clients use the same enrolled identity. To repeat the rehearsal from the package folder, run `.\automation\lab.cmd`.

## Following a request to the backend

With a valid certificate, I expected the gateway to forward the request and the backend to answer. Ubuntu printed `Authenticated gateway reached backend`. Windows printed `200 Authenticated gateway reached backend`. I then tried the same URL without presenting a certificate. Ubuntu reported `No client certificate: HTTP 400`, and Windows reported `Anonymous client refused: HTTP 400`. Both clients saw the refusal I expected.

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

