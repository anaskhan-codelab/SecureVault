# Operator runbook

Only the trusted machine operator runs these commands. An IT login has no access to keys or password issuance. Work from the repository root in the correct activated environment with the selected SV_HOME, SV_MODE and HTTPS hostname. Use `umask 077` on Unix and a restricted external folder on Windows.

## Accounts

For lab and development run `python manage.py staff trainee officer`. This creates an inactive account with no usable password. Have it1 propose activation and it2 independently accept it. After verifying the intended user in person, run `python manage.py issue --reset trainee --identity-verified`. Deliver the result privately. The user opens /reset/ and chooses a new password, then signs in and enrolls. The same 15-minute, single-use procedure resets an existing password and revokes old sessions. It preserves the enrolled device. Keep operator and IT custody separate.

For a lost phone use a saved recovery code after the password. Replace device needs the password and another unused code or fresh TOTP. Verify the new QR before discarding the previous enrollment. Replacement revokes other sessions and replaces all recovery codes. With no remaining factor there is no automated bypass. Suspend the fictional account and investigate under independent supervision.

## Back up before upgrades, at the end of each demonstration and after rotation

1. Stop writes. In Ubuntu use `sudo systemctl stop securevault` and run the commands as the service user with lab settings. In development stop runserver. In hosted mode reserve a quiet maintenance window. Confirm free space for the temporary snapshot, encrypted output and validation. The command assembles archives in memory.
2. Prepare independent owner-only backup locations outside code. The following example uses existing mounted directories /mnt/data-safe and /mnt/key-safe. Replace these paths and the dated basename on each run. Use **different** long random passphrases stored separately. Minimum length is 16 characters. Never pass them on a command line.
3. Run the commands below. Copy the checkpoint to independently controlled write-protected monitor storage before proceeding. Label it with UTC, environment and the snapshot name. Keep older copies. The operator can bring back a read-only copy for comparison.

```sh
python manage.py integrity --checkpoint
python manage.py backup save
python manage.py backup verify
cp "$SV_HOME/backup.bin" /mnt/data-safe/demo-01.bin
python manage.py backup verify --file /mnt/data-safe/demo-01.bin
python manage.py backup keys --file /mnt/key-safe/keys-01.bin
```

The default backup.bin is replaced atomically. Explicit output paths must be fresh. The IT dashboard displays file time only. The SQLite backup API snapshots a consistent database, strips sessions and reset/invitation tickets, checks integrity and selects the immutable documents referenced by the snapshot. The key kit contains all versions plus the mode, audit and Django secrets. Scrypt with a fresh 16-byte salt, N=32768, r=8 and p=1 derives each AES-256-GCM archive key. Separate authenticated labels prevent kit substitution. The write path tests authenticated extraction. A full restore drill is essential.

## Isolated recovery

Use the same code version as the snapshot. Keep the failed installation offline. With a working operator installation, run the first two commands below. In a total loss, first set SV_HOME to a **separate empty bootstrap directory**, retain the original mode and host, and run `python -m vault.provision init` there only. This supplies Django startup settings, independent of both the lost installation and recovery target. Use a new destination outside both code and bootstrap home. The destination’s parent must exist and be private.

```sh
python manage.py backup restore --file /mnt/data-safe/demo-01.bin --dest "$HOME/sv-recovered-01"
python manage.py backup recover --file /mnt/key-safe/keys-01.bin --dest "$HOME/sv-recovered-01"
export SV_HOME="$HOME/sv-recovered-01"
python manage.py check
python manage.py integrity --against /mnt/monitor/anchor-01
python tools/restore_check.py
python manage.py crypto_demo
python manage.py collectstatic --noinput
```

Substitute the monitor’s actual snapshot-era checkpoint for /mnt/monitor/anchor-01. Expect verified event links, readable profiles, signatures, schedules, receipts, devices and files. The marker search checks only several seed values. Compare counts and last event with the monitor. A newer external anchor can reveal lost work since the snapshot. Preserve discrepancies and reconcile before reopening.

Test an old statement in an isolated browser, require a new login and inspect an old supporting image. A restored snapshot can revive codes or privileges used or revoked after it was made. Reconcile accounts and changes, replace affected devices and reset credentials under verified custody. For a cutover update both management and service paths, restore ownership and restrictions, republish only static content, then start and recheck the service. Keep the failed copy quarantined.

## Rotation and retention

Back up first, stop all workers and run `python -m vault.provision rotate` against the actual installation. Restart and run `python tools/restore_check.py` then `python manage.py crypto_demo`. The current pointer changes after new AES, wrapping and signing material is written. New writes use the new ID. Old rows still need old unwrap keys and public verification keys. Preserve all versions and make a new encrypted kit. This operation does not rewrite old rows, roll the HMAC secret or change the Django secret. If those are compromised, isolate the machine and rebuild trust from an independently checked archive. Preserve the compromised chain separately.

Lost wrapping material can make records irretrievable. Lost signing keys block further signing with that version. Lost audit keys prevent trusted verification. Never regenerate files in place on startup. Keep at least a last known good set and its predecessor through grading, subject to the instructor’s rules. Remove verified redundant copies only under operator control. Store no archives in Git.
