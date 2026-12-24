# Isolated three-machine exercise

![Topology](../docs/diagrams/network.svg)

Use three fresh Ubuntu 24.04 VMs. Server 2 vCPU/3 GiB, Desktop staff 2/4 and Desktop monitor 2/4. Snapshot each. Check host routes for overlap first. Use a single internal virtual switch, no DHCP, no gateway and no bridge. If 192.168.77.0/24 conflicts, replace the prefix consistently in all files. Server .10, staff .20, monitor .30. Keep the host console for administration. Do not expose SSH.

## Prepare while online, before loading data

Use temporary NAT on clean guests solely for updates and packages. On each run `sudo apt update && sudo apt upgrade`, reboot, enable automatic security updates and check `timedatectl status`. Install Wireshark, tshark, curl, ufw and openssl on the desktops. Permit capture only for the designated lab user through the wireshark group. Log out and back in. Use strong distinct local accounts, no auto-login, separate sudo, disk encryption, no macros, untrusted USB, clipboard or shared folders. Use signed repositories and scan any transferred demonstration material. On each desktop run

```sh
gsettings set org.gnome.desktop.screensaver lock-enabled true
gsettings set org.gnome.desktop.session idle-delay 'uint32 300'
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw enable
sudo ss -lntup
```

Disable unneeded listeners after checking their purpose, e.g. `sudo systemctl disable --now ssh.service ssh.socket` where installed. On server copy the clean source to /opt/securevault, then

```sh
cd /opt/securevault
sudo apt install nginx python3-venv ufw openssl
sudo systemctl stop nginx
sudo useradd --system --home-dir /var/lib/securevault --shell /usr/sbin/nologin sv
sudo chown -R root:root /opt/securevault
sudo chmod -R a+rX /opt/securevault
sudo python3 -m venv /opt/sv-venv
sudo /opt/sv-venv/bin/pip install -r requirements.txt -r deploy/ubuntu.txt
sudo install -d -o sv -g sv -m 700 /var/lib/securevault
sudo install -m 644 lab/server.env /etc/securevault.env
```

Disconnect NAT on all three and reboot. Check clocks against the same trusted reference before each session. With no network time source use synchronized hypervisor clocks. Never widen TOTP tolerance to compensate for drift. For a maintenance window stop the app, snapshot and isolate it from the lab before reconnecting the update adapter and temporarily permitting required package traffic. Restore isolation and firewall before restarting.

## Address and trust

On each VM identify the isolated adapter with `ip -br link`. Substitute its name for enp0s8 and the last octet for 10. These console commands last until reboot. Repeat after restarting.

```sh
sudo ip link set enp0s8 up
sudo ip address replace 192.168.77.10/24 dev enp0s8
ip -br addr
ip route
echo '192.168.77.10 vault.test' | sudo tee -a /etc/hosts
```

Record the server MAC directly from its console. Check local connectivity with `ping -c 2 vault.test` before firewall activation. From a new private folder on the disconnected monitor run `sh /path/to/SecureVault/lab/cert.sh`. Protect the CA passphrase and offline CA key. Transfer only vault.key and vault.crt to the server on encrypted removable media, install with `sudo install -m600 vault.key /etc/ssl/private/vault.key` and `sudo install -m644 vault.crt /etc/ssl/certs/vault.crt`. Remove the transfer copy securely. Install only ca.crt on clients after comparing `openssl x509 -in ca.crt -noout -fingerprint -sha256` against monitor output. Run `sudo install -m644 ca.crt /usr/local/share/ca-certificates/sv.crt && sudo update-ca-certificates`. Import the CA into the dedicated browser profile's Authorities if it has its own trust store. Never click through warnings. Renew before day 90.

## Start the server from its local console

```sh
cd /opt/securevault
svrun() { sudo -u sv env $(cat /etc/securevault.env) /opt/sv-venv/bin/python "$@"; }
svrun -m vault.provision init
svrun manage.py migrate
svrun manage.py seed
svrun manage.py collectstatic --noinput
sudo cp -r /var/lib/securevault/static /srv/sv-static
sudo chown -R root:www-data /srv/sv-static
sudo chmod -R u=rwX,g=rX,o= /srv/sv-static
sudo install -m644 lab/securevault.service /etc/systemd/system/
sudo install -m644 lab/nginx.conf /etc/nginx/sites-available/securevault
sudo unlink /etc/nginx/sites-enabled/default
sudo ln -s /etc/nginx/sites-available/securevault /etc/nginx/sites-enabled/securevault
sudo nginx -t
sudo systemctl daemon-reload
sudo sh lab/firewall.sh
sudo systemctl enable --now securevault nginx
sudo ss -lntup
sudo ufw status numbered
```

Verify UFW has no earlier allows on this fresh VM. Only inbound TCP 80 redirect and 443 application from the two clients, established replies, loopback and default UFW control traffic are expected. Block other unsolicited connections, routing and new server outbound traffic. No network DB or application port. Staff and monitor both run `curl -I http://vault.test/`, `curl -fsS https://vault.test/ -o /dev/null` and `openssl s_client -connect vault.test:443 -servername vault.test -verify_hostname vault.test -verify_return_error </dev/null`. Expect 301, successful HTTPS and verify code 0. Check Secure, HttpOnly session and SameSite in developer tools without recording values. From staff try `nc -vz -w 3 vault.test 22` and port 8000 similarly. Expect no connection. Correlate with `sudo journalctl -k -g 'UFW BLOCK'` on server. Use responsive mode 390 x 844 in a second isolated browser profile as the customer.

## Observe and detect

On staff capture only the test interface with filter `arp or tcp port 443`. Load the landing page, inspect Wireshark display filter `tls && ip.addr == 192.168.77.10`. IPs, timing and lengths remain visible. TLS protects HTTP content up to Nginx. A switched monitor normally sees broadcasts, not all unicast. Capture locally at staff or use authorized lab port mirroring. Move only a sanitized ARP-only capture to the monitor. Never record authentication or participant data.

```sh
tshark -i enp0s8 -f arp -a duration:30 -w normal.pcapng
tshark -r normal.pcapng -Y arp -T fields -E separator=, -e frame.time_epoch -e arp.src.proto_ipv4 -e arp.src.hw_mac > observed.csv
python3 lab/watch.py --mac "$SERVER_MAC" observed.csv
python3 lab/watch.py --mac 02:00:00:00:00:10 lab/normal.csv
python3 lab/watch.py --mac 02:00:00:00:00:10 lab/conflict.csv
```

Set SERVER_MAC from the server console first. During capture visit the landing page to generate normal neighbor resolution. Check `arp.src.proto_ipv4 == 192.168.77.10` and record time and sender MAC. Run the approved conflicting-observation fixture **offline** on the monitor. Two wrong claims in ten seconds trigger an alert. One stray packet is tolerated, sparse attacks can evade this threshold. Save the normal capture result separately from the simulated alert. To tie the simulation to this VM, copy observed.csv and append two synthetic rows using the server IP, an unused locally administered MAC and timestamps one and three seconds after the last observation. Feed only that file into the same reader. Never inject frames. Verify the alert against inventory and investigate legitimate NIC replacement, failover or a restored VM before changing the baseline. Isolate any conflicting guest, clear only the affected neighbor with `sudo ip neigh del 192.168.77.10 dev enp0s8` on staff, verify MAC and trusted HTTPS, and repeat capture. A quiet or empty trace alone proves nothing.

Rollback from the VM console by reverting the clean snapshot after securing evidence and backups. For temporary service failure inspect `sudo journalctl -u securevault`, `sudo nginx -t` and socket permissions. Stop services while restoring prior configs. Remove lab CA trust and the test hosts entry on teardown. No live VM observations are claimed here.
