# Lessons learned

## What went well, and why?

Giving the Windows client and the gateway their own certificates made the two connections easier to understand. When Windows called the gateway, the gateway expected a client named `windows-client`. When the gateway called the backend, it used its other identity, `gateway-client`. One of the most useful tests was bringing that second certificate to the first connection. The gateway returned `403 Forbidden` even though my own lab had issued the certificate. Changing just the identity showed me that the gateway was checking who was allowed through.

The rotation demo also worked well because it answered two different questions. Could requests still reach the backend while the certificate changed? And which certificate would the next client actually see? All ten sampled requests got through, and the serial number read back from the running gateway changed. If I had only looked at the new certificate file, I could have missed a service that was still using the old one. I would keep both checks in a future build.

## What failed or took longer than planned?

My first rehearsal stopped at the PowerShell prompt before it even reached the lab. I was in `C:\Windows\System32`, and WSL reported `bash: c2-lab/verify.sh: No such file or directory`. The script existed, but the command assumed I had started in the project folder. Giving WSL the full path fixed that run. Putting the same setup into `lab.cmd` made the fix repeatable. I could open PowerShell in the same place, run the launcher, and reach both the Linux and Windows tests.

The rotation failure was harder to interpret. An HTTP 400 was exactly what I wanted when a request had no client certificate. The same response during rotation meant a request carrying a valid credential had failed. The lab was reissuing its list of revoked certificates during rotation, and small clock differences could make the new list appear to start in the future. After the list's start time was moved back one minute, three consecutive rotation runs passed. What helped me interpret the result was recording which credential the failing request carried. The status code alone left that out.

## What would I do differently if I started over?

I would start with one request from the required Windows Server 2022 machine. I would install the lab's public root and issuing certificates in the intended Windows account, show the OS on screen, and save two results from that machine: a request with the enrolled certificate and one without it. My Windows 11 run showed that native Windows Python could reach the backend using a root file. It left two separate questions open: whether enrollment worked in the Windows certificate store and whether the full connection worked on Server 2022. Getting that first round trip working early would give the rest of the project a clearer starting point.

I would also plan for the day the issuing authority needs replacing. In this build, the root key existed in memory during setup and was then discarded. That kept a reusable root key off the lab host's disk, but it also meant I could not use the same root to sign a replacement issuing authority. A rebuild would require distributing a new trusted root to the clients and services. Next time I would perform the root signing on a disconnected machine, protect a recoverable copy of the key, and practice signing a replacement before depending on it. Those are changes I would make in a second build; I did not test that recovery here.

## What would I recommend to next year's student?

Write down one permitted action and one closely matched action that should fail before recording each demo. For SSH, try logging in as `labadmin` twice. Keep the server, account, and command the same, and change only the user certificate. In my rehearsal the authorized certificate returned `labadmin`; the guest certificate returned `Permission denied (publickey)`. Seeing those two lines together made it easy to explain why a refusal counted as a successful test.

Rehearse from the terminal and account you plan to show. Save the exact command, the expected result, the actual output, and which system ran the client. In this lab, I could launch both Ubuntu and native Windows tests from the same PowerShell window. A screenshot of the prompt alone would have made those runs look alike. Recording the client environment alongside the output made the [verification report](verification.md) easier to write and made the remaining Server 2022 work easier to identify.
