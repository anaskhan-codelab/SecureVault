# Troubleshooting

|Symptom|Checks and recovery|
|---|---|
|Missing module or binary wheel|Run `python -V` and `python -m pip check` inside the 3.12 environment. Rebuild the venv with the pinned runtime file. Install optional test tools separately.|
|Missing keys or wrong installation|Check the active SV_MODE and absolute SV_HOME against the mode file without displaying key contents. New installs use init once. Recover damaged installs from [the paired archives](RECOVERY.md).|
|Permission denied|Inspect ownership of the private parent, files, database and socket. Use the service identity. Check Windows ACL inheritance. Keep keys out of public mappings.|
|Unstyled site|Development needs loopback runserver with --insecure. On HTTPS rerun collectstatic, check /static/app.css and the public-only subdirectory, then reload.|
|400, CSRF 403 or redirect loop|Match scheme and hostname in the browser, Web tab, SV_HOST and WSGI. The proxy must replace the protocol header. Check clock and cookies. Reload a form after login. Preserve CSRF checks.|
|403 on a case|Check current user and assignment. If a case was reassigned, the previous officer loses access. Inspect denied.* events using the auditor.|
|Invalid or repeated TOTP|Check automatic time on server and device. Wait for a fresh code. After five failures allow ten minutes from the window start. Re-enter the password after pending expiry. Use a private saved recovery code when needed.|
|409 or untrusted record|Check status, duplicate request token, upload and remaining balance. For integrity alerts, stop acting on that case, save evidence, verify the chain against the monitor and compare a known good backup. Never re-sign the suspect record.|
|Upload failed or 413|Use a fictional single-frame PNG within 1 MiB and two megapixels. Confirm pending status, fewer than three attachments, remaining quota and proxy body limits.|
|503 or locked SQLite|Stop duplicate servers, inspect free space and key availability, wait for the long transaction, then reconcile receipt IDs before retrying. Check the offline copy with SQLite integrity_check. Never delete a live journal.|
|502 or WSGI import failure|Check Web error log, venv interpreter, case-sensitive paths, WSGI variables and migrations. On Ubuntu inspect `sudo systemctl status securevault`, socket group and `sudo nginx -t`. Restart only after correcting the cause.|
|Unknown backup status|The default file is absent. Run and verify a fresh snapshot. A timestamp cannot establish recoverability.|
|Quota or expiry|Pause intake. Check the provider quota, logs, downloads and old releases. Move independently verified archives off-host. Renew the free app from Web before expiry.|
|Lost checkpoint or chain mismatch|Retain the original database and monitor copies. Investigate from a read-only copy. Do not establish a new trusted baseline from suspect data.|
|No network alert|Confirm the monitored adapter, known server MAC, timestamps, ARP filter and actual observations. A switch may hide unicast traffic. Use the documented offline fixture as a separate check.|
|GitHub refuses creation|Verify `gh api user --jq .login`. The identity needs repository creation rights and access to that private repository. Use the bundle locally if an integration has limited permissions. No force push.|
