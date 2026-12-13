# Lessons learned

Draft reflections based on the recorded build and rehearsal. The project author should review these observations and personalize them before submission.

## What went well, and why?

Using separate certificates for the Windows client and the gateway made it possible to explain who authenticated on each hop. Checking the serial actually served by nginx gave the rotation test a clear outcome. Ten requests succeeded during the recorded rotation, and the served serial changed.

## What failed or took longer than planned?

The first rehearsal commands failed from the PowerShell System32 prompt because they used a relative Linux path. A launcher that starts in its own directory fixed that problem. Rotation also intermittently returned HTTP 400 during development. After adjusting CRL timing for small clock differences, three consecutive rotation tests passed.

## What would change on a second build?

Start with the required Server 2022 client and a separate offline root ceremony. The Windows 11 rehearsal was useful for testing requests, but it left the required Server 2022 enrollment without evidence. Testing on the target OS earlier would make that gap visible sooner.

## What would help next year's student?

Rehearse from the same terminal and account you will use in the recording. Save the allowed result and the refused result together, with the client OS and exact command. That made the wrong-principal SSH refusal easy to recognize as a passing test.
