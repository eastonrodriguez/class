# CYBER HW 14 — Acme Widgets Co. Container Security Audit

## 1. Dockerfile Audit

I counted lines starting at `FROM` in the Acme Widgets Dockerfile. I listed MITRE ATT&CK IDs where a finding matches an attack technique. Acme Widgets Dockerfile (`https://byu-cyber-444.github.io/homework/description-files/cyber-hw-14-dockerfile.html`)

### 1. Unpinned base image tag

Line 1. `python:latest` can change across builds and pull an unreviewed or tampered image.

I pinned to `FROM python:3.13-slim-bookworm` (and a digest for locked builds).

MITRE ATT&CK — T1195.002 — Compromise Software Supply Chain

### 2. Database password in build arg and `ENV`

Line 5–6. The default password appears in the Dockerfile, and the environment value stays in the image configuration.

I removed both lines and pass the password at runtime instead.

MITRE ATT&CK — T1552.001 — Credentials In Files

### 3. API key hardcoded in `ENV`

Line 7. Every copy of the image keeps the same API key in its config.

I removed `ENV API_KEY` and supply a rotated key at runtime.

MITRE ATT&CK — T1552.001 — Credentials In Files

### 4. Extra OS tools installed

Line 10–18. Editors, network tools, compilers, and `sudo` add attack surface. Tools like `curl` can help download payloads after a breach.

I removed the package install block and used Python's standard library for health checks.

MITRE ATT&CK — T1105 — Ingress Tool Transfer

### 5. Implicit recommended packages

Line 10. `apt-get` can pull extra packages by default, adding more software to patch.

I removed the block, or use `--no-install-recommends` and clean apt caches in the same layer if packages are needed.

MITRE ATT&CK — No direct mapping

### 6. Broad `COPY .`

Line 23. Copying the whole build context can pull in extra files, local configs, or secrets.

I copied only needed files (`requirements.txt` and `app.py`) with `0644` permissions.

MITRE ATT&CK — T1552.001 — Credentials In Files

### 7. Overly broad write permissions

Line 25. Wide write access under `/app` lets an attacker change code or startup files.

I removed broad recursive permissions, kept code root-owned, and allowed writes only to `/app/data` for UID `10001`.

MITRE ATT&CK — T1222.002 — Linux and Mac File and Directory Permissions Modification

### 8. Secret file copied into image

Line 29–30. Secret files baked into image layers stay in history even if removed or tightened later.

I removed both lines and mount secrets at runtime instead.

MITRE ATT&CK — T1552.001 — Credentials In Files

### 9. Extra `EXPOSE` ports

Line 32–36. Listing unused ports (`22`, `80`, `443`, `5432`) adds confusion and risk if ports are auto-published.

I kept only `EXPOSE 8000`.

MITRE ATT&CK — No direct mapping

### 10. Running as `root`

Line 38. Running the app as `root` gives an attacker high privileges inside the container, made worse by `privileged: true`.

I added `USER 10001:10001` before `CMD`.

MITRE ATT&CK — T1611 — Escape to Host

### 11. No `HEALTHCHECK`

Line 38. The app process can stay alive while failing to serve traffic.

I added a short TCP check to `127.0.0.1:8000`.

MITRE ATT&CK — No direct mapping

### 12. Unpinned/unverified dependencies

Line 27. I could not check the dependency pins or hashes because the sample did not include the requirements file.

I kept the dependency install tied to the project manifest and would verify its version pins and hashes before deployment.

MITRE ATT&CK — T1195.001 — Compromise Software Dependencies and Development Tools


## 2. Docker Compose Audit

I made 10 hardening changes across the 3-service stack (`web`, `app`, `database`) to match the Acme stack requirements and CIS Docker Benchmark guidance. Acme Widgets Compose stack (`https://byu-cyber-444.github.io/homework/description-files/cyber-hw-14-docker-compose.html`), Docker Bench container runtime checks (`https://github.com/docker/docker-bench-security/blob/master/tests/5_container_runtime.sh`), Docker Compose secrets (`https://docs.docker.com/compose/how-tos/use-secrets/`)

### 1. CIS 5.5 — Do not use privileged containers

`app` has `privileged: true`. Breaks container isolation and exposes host devices and kernel features.

I set `privileged: false`.

Priority P1

### 2. CIS 5.4 — Restrict Linux capabilities

`app` drops no capabilities and runs privileged. Extra kernel privileges let a compromised app do too much on the host.

I added `cap_drop: [ALL]`.

Priority P1

### 3. CIS 5.26 — Block privilege escalation

`app` does not set `no-new-privileges`. Binaries with setuid or file capabilities could gain extra privileges.

I added `security_opt: [no-new-privileges:true]`.

Priority P1

### 4. Docker secrets — Move DB password out of env vars

`app` and `database` share a plaintext password in Compose. Anyone who can read the Compose file or inspect the container sees the password.

I used a `db_password` secret and `POSTGRES_PASSWORD_FILE: /run/secrets/db_password`.

Priority P1

### 5. Docker secrets — Separate app secrets

`app` has a plaintext API key and a weak Django secret key. Exposed keys let attackers abuse external APIs or weaken session/signing security.

I mounted separate, rotated `api_key` and `django_secret_key` secrets only to `app`.

Priority P1

### 6. CIS 5.9 & network split — Limit ports and separate networks

All services share one network and expose `8000` and `5432`. Users can bypass Nginx, and a compromised `web` container can reach the database directly.

I published ports only on `web`, put `web` on `frontend`, `database` on internal `backend`, and connected `app` to both.

Priority P1

### 7. CIS 5.11 — Set memory limits

No memory limits are set. One container can use all memory and crash or slow down the others.

I set memory limits (`128m` for `web`, `512m` for `app`, `768m` for `database`).

Priority P2

### 8. CIS 5.12 — Set CPU limits and shares

No CPU limits or shares are set. One busy container can starve other services of CPU.

I set `cpu_shares` (`256`, `512`, `768`) and `cpus` (`0.5`, `1.0`, `1.0`).

Priority P2

### 9. CIS 5.13 — Read-only root & scoped mounts

Nginx mounts and `/app` allow writes; `/app/data` mounts from host. Attackers can change app code or host files.

I made Nginx mounts `:ro`, set `read_only: true` on `app`, and used `app_data:/app/data` plus a small `/tmp`.

Priority P1

### 10. CIS 4.1 — Run as non-root user

`app` runs as `root` by default. A breach in `app` starts with root access inside the container.

I set `user: "10001:10001"` to match the Dockerfile.

Priority P1


I also removed `DEBUG=true`. Confirm that the application's default is production-safe and that its logs and error pages exclude secrets. I chose starting CPU and memory limits and would adjust them after load testing. PostgreSQL retains writable `pgdata` and its standard startup behavior. The sample initializes `appuser` as the database bootstrap account. A production migration should provision a separate least-privilege application role and rotate the existing PostgreSQL password explicitly, since the image initializes credentials only on a fresh data directory.

## 3. Container Escape Risk and Detection

### How it works

I looked at the cgroup v1 release agent. It lets the Linux kernel start a helper program when a configured cgroup is released. CVE-2022-0492 allowed the kernel to accept release-agent changes without the required initial-user-namespace authorization. An unauthorized change could cause the kernel to invoke a helper in the host context.

### Preconditions

I would check whether the host still uses cgroup v1 and whether the container can reach a writable release-agent interface. Runtime mount restrictions, namespace policy, and Linux security modules affect whether a container can reach that interface. Ubuntu security advisory (`https://ubuntu.com/security/CVE-2022-0492`), Ubuntu kernel patch discussion (`https://lists.ubuntu.com/archives/kernel-team/2022-February/128031.html`)

### How my Compose changes help

I turned off privileged mode for the Python app to restore Docker's usual restrictions. I dropped all Linux capabilities, including `CAP_SYS_ADMIN`. UID 10001 and `no-new-privileges` narrow ordinary in-container elevation paths. `no-new-privileges` limits privilege gains through execution of a new program. I made the app filesystem read-only and removed the host data mount to limit what the app can change. Network segmentation, secret mounts, and resource limits address other risks and do not impose kernel authorization on the release-agent interface.

### Detection and audit rule

On Linux hosts that still use cgroup v1, I would monitor writes or attribute changes to the actual `release_agent` files on the host. For example, if `/sys/fs/cgroup/memory/release_agent` exists on an x86-64 host, add the following to the site's audit rules and repeat for other existing controller paths. Add an equivalent `b32` rule if the host supports 32-bit compatibility binaries.

```text
-a always,exit -F arch=b64 -F path=/sys/fs/cgroup/memory/release_agent -F perm=wa -k cgroup_v1_release_agent
```

I would run `ausearch -k cgroup_v1_release_agent -i` and look for unexpected users, programs, or results. I would compare the process and timestamp with container runtime records, cgroup-related mount activity, and AppArmor or SELinux denials. A path rule on known host mounts has coverage gaps for alternate mounts. The host should also monitor cgroup filesystem mounts attributable to containers. `release_agent` is absent on cgroup v2-only systems.

### Remaining risk

I reduced the app's exposure through Compose. I would also apply the vendor's kernel fix and use cgroup v2 only where the host supports it. I would check the running kernel and active cgroup mode because installing a fixed package alone does not establish that the running kernel contains the fix.

## Hardened configuration files

- Hardened Python Dockerfile (`assets/cyber-hw-14-Dockerfile.hardened`)
- Hardened Docker Compose stack (`assets/cyber-hw-14-docker-compose.hardened.yml`)

## Deployment assumptions and verification

I worked from the course samples. I assumed the application starts with `app.py`, listens on `0.0.0.0:8000`, and accepts the existing `DB_PASSWORD`, `API_KEY`, and `SECRET_KEY` settings. I copied only `app.py` and `requirements.txt` into the image. If the actual project includes modules, templates, or other runtime assets, add explicit copies after inspecting the source. The Compose secret bridge exports values only to the app process at startup. They remain accessible to the app and sufficiently privileged process inspectors. For file-backed secrets, provision the files outside the build context and grant UID 10001 read access through the Linux host's permissions. Ensure PostgreSQL can read its shared password file during startup. Docker Compose secret permissions (`https://docs.docker.com/reference/compose-file/services/#secrets`)

To check the Compose file from the Acme project root, I used `docker compose --project-directory . -f homework/assets/cyber-hw-14-docker-compose.hardened.yml config --quiet`. This assumes the original `app/`, `nginx/conf/`, and `web/static/` directories are in the project root. Nginx's supplied configuration should proxy to `app:8000` and supply the intended TLS configuration. Check the permissions on an existing app volume before reuse. After provisioning the real project files and new secrets, build and start the stack, confirm service health and published ports, and record observed output. Migrate existing application data into the named volume before replacing an existing deployment.

## Observed results

I ran `config --quiet` with Docker Compose v2.39.2-desktop.1 and got exit status 0. When I checked the Docker Engine, I got `Access is denied`. I also lacked the Acme application and Nginx files in this workspace. I verified that Compose could read the file. The image build, container startup, and audit rule still need testing.
