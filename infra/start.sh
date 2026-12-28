#!/bin/sh
# The isolated Compose network has no host port mappings. Only public keys are shared.
set -eu
name=$(hostname)
install -d -m 0755 /run/sshd
install -d -m 0700 -o student -g student /home/student/.ssh
if [ ! -f /run/lab_host ]; then
    ssh-keygen -q -t ed25519 -N '' -f /run/lab_host
fi
if [ ! -f /home/student/.ssh/id_ed25519 ]; then
    runuser -u student -- ssh-keygen -q -t ed25519 -N '' -f /home/student/.ssh/id_ed25519
fi
cp /run/lab_host.pub "/public/$name.host"
cp /home/student/.ssh/id_ed25519.pub "/public/$name.user"
exec /usr/sbin/sshd -D -e -f /dev/null -h /run/lab_host \
     -o AllowUsers=student -o AuthenticationMethods=publickey -o PasswordAuthentication=no \
     -o PermitRootLogin=no -o DisableForwarding=yes -o UsePAM=no
