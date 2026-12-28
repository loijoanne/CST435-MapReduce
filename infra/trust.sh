#!/bin/sh
# Run as student after all active nodes have registered their public keys.
set -eu
cd /home/student/.ssh
umask 077
: > known_hosts
: > authorized_keys
for name in "$@"; do
    printf '%s ' "$name" >> known_hosts
    cat "/public/$name.host" >> known_hosts
    cat "/public/$name.user" >> authorized_keys
done
printf '%s\n' 'Host *' '    BatchMode yes' '    StrictHostKeyChecking yes' '    ConnectTimeout 10' > config
