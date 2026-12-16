# Lessons learned

## What went well, and why?

Giving Windows and the gateway separate certificates helped me follow a request. Windows used one certificate to reach the gateway. The gateway used another to reach the backend. I tried using the gateway's certificate in place of the Windows one and got `403 Forbidden`. Both certificates came from my lab, but only the Windows one had permission to make that request.

When I replaced the gateway's certificate, I kept sending requests. All ten reached the backend. I opened a new connection and compared the serial number the gateway sent me with the one on the replacement certificate. They matched, so I knew the gateway was using the new certificate.

## What failed or took longer than planned?

My first command failed with `No such file or directory`. I had opened PowerShell in `C:\Windows\System32`, and the command looked there for the lab script. Giving it the full path worked. After that, I used a launcher called `lab.cmd` that finds the lab folder for me. I could run it from the same PowerShell prompt each time I practiced.

One problem was harder to spot. I expected an HTTP 400 when I left out the client certificate. During one certificate change, I got that same error even though I had included a valid certificate. The lab had just updated its list of blocked certificates. With a small difference between clocks, the list could look too new to use. After the start time on the list was moved back one minute, three runs passed in a row. That taught me to write down what I sent along with the error I got back.

## What would I change if I started over?

I would test on Windows Server 2022 first. My Windows 11 test worked when I gave the client a file containing the lab's root certificate. I still need to show that Server 2022 trusts the root after I add it to the Windows certificate store. Next time, I would do that early and save two requests from that server, one that gets through and one that gets refused.

I would also plan ahead for replacing the key that signs the lab's everyday certificates. I discarded the root key after setup. That kept it off the lab host's disk, but it meant I would have to give every client a new trusted root if the signing key needed replacing. Next time, I would keep a protected copy of the root key on a disconnected machine and practice using it to sign a replacement. I have yet to test that recovery step.

## What would I tell next year's student?

Try the same action twice and change just one thing. I asked the SSH server to log me in as `labadmin` with two different certificates. With the first one, the server printed `labadmin`. With the guest certificate, it printed `Permission denied (publickey)`. Putting those results side by side made it easy to explain what the server had checked.

Save the command, the result you expected, the output you got, and the system that ran it. I launched both Linux and Windows tests from PowerShell, so the prompt alone looked the same. Naming the system in my notes helped me write the [verification report](verification.md) and see exactly which Windows test I still needed.
