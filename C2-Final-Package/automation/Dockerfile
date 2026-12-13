# syntax=docker/dockerfile:1
FROM debian:bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends openssh-server sudo libpam-google-authenticator && rm -rf /var/lib/apt/lists/* && useradd -m -s /bin/bash labadmin && passwd -d labadmin && echo 'labadmin ALL=(root) /usr/bin/id' >/etc/sudoers.d/labadmin && echo 'Defaults:labadmin timestamp_timeout=0' >>/etc/sudoers.d/labadmin && printf 'auth required pam_google_authenticator.so\naccount required pam_permit.so\nsession required pam_permit.so\n' >/etc/pam.d/sudo && mkdir -p /run/sshd && rm -f /etc/ssh/ssh_host_*
COPY sshd_config /etc/ssh/c2.conf
CMD ["sh","-ec","cp /enroll/totp /home/labadmin/.google_authenticator; chown labadmin:labadmin /home/labadmin/.google_authenticator; chmod 400 /home/labadmin/.google_authenticator; exec /usr/sbin/sshd -D -e -f /etc/ssh/c2.conf"]

