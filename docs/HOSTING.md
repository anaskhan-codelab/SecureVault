# Restricted PythonAnywhere demonstration

**Status** Prepared and smoke-tested locally. No live site or account access is claimed. The Ubuntu lab remains the assessed network.

## Platform and budget

The official [free account features](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) list 100 CPU seconds, 512 MiB of disk, one app with one worker and a one-month expiry. The [Python versions](https://help.pythonanywhere.com/pages/PythonVersions/) page lists Python 3.12 for current compatible system images. [Database guidance](https://help.pythonanywhere.com/pages/KindsOfDatabases/) includes SQLite. Follow the [existing project](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/) and [Force HTTPS](https://help.pythonanywhere.com/pages/ForcingHTTPS/) instructions. These pages were consulted during preparation. Recheck your account, image, region and expiry date before setup. Free outbound access is restricted. This demo needs no scheduled tasks or outbound API calls.

**Substitutions** Replace `svdemo` throughout with your account name, including the two files under deploy and the paths below. Use the exact hostname printed by the Web tab in place of `svdemo.pythonanywhere.com` in both files, including any regional suffix. Paths and capitalization must agree. This is an example hostname only.

## First deployment

Upload the clean ZIP through Files into /home/svdemo. Upload no database, developer home, virtualenv or credentials. Open a Bash console.

```sh
cd /home/svdemo
umask 077
unzip SecureVault.zip
cd /home/svdemo/SecureVault
python3.12 -m venv /home/svdemo/sv-env
source /home/svdemo/sv-env/bin/activate
python -V
python -m pip install --no-cache-dir -r requirements.txt
python -m pip check
```

Edit deploy/hosted.env and deploy/pythonanywhere_wsgi.py with the substitutions. Keep the environment file limited to these three paths and settings. It contains no credentials. Persist your adjusted copy separately from updates.

```sh
cp deploy/hosted.env /home/svdemo/sv-hosted.env
chmod 600 /home/svdemo/sv-hosted.env
source /home/svdemo/sv-hosted.env
python -m vault.provision init
python manage.py migrate --noinput
python manage.py seed
python manage.py check --deploy
python manage.py collectstatic --noinput
python manage.py integrity --checkpoint
python tools/restore_check.py
du -sh ~/sv-env ~/SecureVault ~/sv-private ~/sv-private/* ~/.cache
du -sh ~
```

Use an empty private home on first install. The program creates separate keys, database and files. Save seed output directly to a password manager. Expect seven accounts, twelve cases and fourteen static files for the original build. HSTS preload warning W021 is intentional. Resolve other warnings before exposure.

In **Web → Add a new web app** select the free hostname, Manual configuration and Python 3.12. Set the following options.

|Setting|Value|
|---|---|
|Source code and working directory|/home/svdemo/SecureVault|
|Virtualenv|/home/svdemo/sv-env|
|WSGI file|Open the file linked on Web, replace its contents with the adjusted [template](../deploy/pythonanywhere_wsgi.py), save|
|Static URL|/static/|
|Static directory|/home/svdemo/sv-private/static/|
|Force HTTPS|On|

Map **only** that collected static subdirectory. Keep everything else private. If the provider cannot read a private parent, copy the collected assets alone into a dedicated public directory and change that mapping. Never open permissions on keys. The WSGI template sets the same three values as the shell environment. Reload from Web. No runserver, root commands or separately installed web servers are needed here.

## Confirm and maintain

1. Check HTTP redirects to a trusted HTTPS site. Verify CSS, logos, local fonts, dashboard chart and Secure cookies. Confirm DEBUG stays off. Test an invalid host only in local tests. Enroll every seeded account privately before sharing access.
2. Try registration with no invite. Expect refusal. Run `python manage.py issue` in the protected console for a one-use 15-minute customer invitation. Deliver privately. Keep staff seed passwords separate. Hosted mode blocks the staff creation and reset_dev commands.
3. Use the two roles to submit and decide a fictional case, then verify the decision in the auditor screen. Reload the app. Check the same statement and verify integrity again. Inspect Web error and server logs without copying secrets. Record the evidence in [PENDING.md](PENDING.md).
4. The clean Linux runtime venv here measured 114 MiB. Collected assets used 936 KiB, initial migrated SQLite about 340 KiB, and keys about 44 KiB. Provider figures vary. Budget 150 MiB for the environment, 25 for code/ZIP/assets, 48 for encrypted documents, 40 for DB and logs, 180 for temporary copies and backups and 69 for headroom. A growing snapshot may need more. Check **Files → quota** as well as `du -sh ~`. Filesystem free space can overstate account quota. The app limits individual PNGs to 1 MiB, checks for 16 MiB filesystem space and caps the hosted document directory at 48 MiB. Stop intake early. Download verified encrypted backups and key kits to separate protected locations. Keep only required versions after testing recovery. Run `python manage.py clearsessions` manually. Review log growth and provider retention.
5. Set a personal reminder before expiry. Extend the app in Web each month as permitted. Monitor CPU allowance. Do not benchmark, generate presentations or run a large seed here.

## Updates and rollback

For every new Bash console run `cd /home/svdemo/SecureVault`, `source ~/sv-env/bin/activate` and `source ~/sv-hosted.env`. Pause intake, arrange a quiet maintenance window, take and verify both [backup sets](RECOVERY.md), and keep the prior source, dependency pins and migration state offline. Check quota before staging. Unpack the new clean source under a separate release directory. Inspect `python manage.py migrate --plan`, install its runtime requirements, run migrations, collect static files, run deployment checks and the restore checker with the same private home. Point WSGI and Web paths to the new checkout and reload. Recheck an old decision, file and audit chain before resuming.

If the schema is compatible, restore the old paths and dependencies and reload. Otherwise isolate the failed environment, recover the matching snapshot and keys into a fresh home, update both settings sources and the static mapping, then reload and reconcile any intervening writes. Never initialize over a failed installation. See [troubleshooting](TROUBLESHOOTING.md).
