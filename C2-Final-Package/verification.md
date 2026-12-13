# Verification report

The first table records the operator's PowerShell rehearsal. Commands below assume PowerShell is open at the package root. The launcher invokes verify.sh inside Ubuntu, followed by windows-client.py in native Windows Python. Both client environments use the same enrolled lab client identity.

| Check | Command or operation | Expected | Actual output |
|---|---|---|---|
| Linux client through gateway and backend | .\automation\lab.cmd, verify.sh authenticated curl | Backend response | Authenticated gateway reached backend |
| Linux client without certificate | Same command, anonymous curl | HTTP refusal | No client certificate: HTTP 400 |
| SSH user and host certificates | Same command, SSH with operator identity and pinned host CA | Remote account name | labadmin |
| Wrong SSH principal | Same command, SSH with guest identity for labadmin | Public-key authentication refused | labadmin@localhost: Permission denied (publickey). |
| Windows 11 authenticated client | Same command, native windows-client.py | HTTP 200 from backend | 200 Authenticated gateway reached backend |
| Windows 11 anonymous client | Same command, second native request | HTTP refusal | Anonymous client refused: HTTP 400 |
| Rotation during authenticated requests | .\automation\lab.cmd rotate | All sampled requests succeed and served serial changes | 10 successful requests across rotation; old serial=1EBDCA9FA90624FDDBB0B97DE75E4CCDC76F1B0A; served serial=8BB788CFD608AD08B92D054D76964A6C3EC4FE |

## Additional development checks

| Check | Reproduce from Ubuntu in automation/ | Expected | Observed during setup |
|---|---|---|---|
| Revoked TLS client | bash revocation-demo.sh | Existing credential refused, replacement accepted | Revoked client: HTTP 400; replacement produced Authenticated gateway reached backend |
| Privileged operation | Follow the SSH and sudo command in the operator guide under Test privileged access. Test an incorrect code and then a current code. | Denial followed by UID 0 | Incorrect code exited 1; valid code exited 0 and printed 0 |

The rotation result measures ten sampled requests. The package includes the [test commands](automation/verify.sh) and [serial comparison](automation/rotation-demo.sh). Tests still needed for the target deployment are Windows Server 2022 trust-store enrollment and positive and negative native requests from that server.
