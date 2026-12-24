#!/bin/sh
# Only on the fresh isolated server console. No remote management port.
set -eu
ufw default deny incoming
ufw default deny routed
ufw default deny outgoing
for host in 192.168.77.20 192.168.77.30; do
    ufw allow in proto tcp from "$host" to 192.168.77.10 port 80,443
done
ufw logging low
ufw enable
ufw status verbose
