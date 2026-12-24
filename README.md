# SecureVault Micro-Finance

**CSC232 · Information Security · Fall 2026 · COMSATS University Islamabad**

A customer submits a fictional loan request, an assigned officer signs a decision through the service, and an auditor can trace who opened the case. IT maintains access without a financial dashboard. All money is simulated. Use fictional data, disposable accounts and generated test documents only.

![SecureVault landing screen](docs/evidence/home.png)

## Start on your computer

Windows 11 users can copy the [PowerShell instructions](docs/WINDOWS.md). On Linux with Python 3.12, start in the extracted SecureVault directory. Use a private terminal and a fresh data directory.

```sh
umask 077
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export SV_MODE=dev SV_HOME="$HOME/.securevault-dev"
python -m vault.provision init
python manage.py migrate
python manage.py seed
python manage.py runserver 127.0.0.1:8000 --insecure
```

Visit http://127.0.0.1:8000/ in a local browser. The final flag serves static assets from the developer server while DEBUG stays off. Use this only on loopback. Return visits need the same environment and just the server command. Never repeat initialization on an existing installation.

Store the seven generated passwords privately when seed displays them once. First login requires scanning the locally generated QR code with a standard authenticator, entering a current code and securing six recovery codes. Never project those screens. Enroll accounts privately before inviting anyone into a demo.

|Accounts|Where to begin|
|---|---|
|customer1, customer2|Open Loans and inspect schedules, statements and overdue entries. Each owns a separate portfolio.|
|officer1, officer2|Start review in your pending queue. Try the other officer’s case to see a logged denial.|
|auditor|Inspect decision signatures, search access history, verify the chain and export filtered activity.|
|it1, it2|Open Operations. Propose and review an account change in separate sessions.|

See the [guided demo](docs/DEMO.md) for sample records, a failure case, a safe reset and screenshots. The [three-machine lab](lab/README.md) is the assessed setting. The [PythonAnywhere guide](docs/HOSTING.md) uses independent keys and requires invitations.

## Check the build

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test -v 2
python manage.py crypto_demo
python manage.py integrity
python manage.py benchmark --trials 15
```

The Django tests provision a temporary home. Run benchmarks on an untouched, seeded developer or isolated lab copy. The optional 500-profile run uses `python manage.py seed --customers 500` **instead of** the normal seed in a fresh installation. Only the first two customers get interactive accounts and cases. See [results and limitations](TEST_RESULTS.md).

## Documentation

|Purpose|Files|
|---|---|
|Course submission|[Three-page PDF](docs/SecureVault-design.pdf) · [editable note](docs/design.html) · [PowerPoint with notes](docs/SecureVault-defense.pptx) · [viva guide](docs/VIVA.md)|
|Assessment|[Requirements](REQUIREMENTS.md) · [traceability](docs/TRACEABILITY.md) · [decisions](DECISIONS.md) · [three threats](docs/THREATS.md)|
|Engineering|[Architecture and diagrams](ARCHITECTURE.md) · [security](SECURITY.md) · [permissions](docs/PERMISSIONS.md) · [file map](docs/TREE.md)|
|Operations|[Backups and key recovery](docs/RECOVERY.md) · [troubleshooting](docs/TROUBLESHOOTING.md) · [build record](PROJECT_STATUS.md)|
|Exercise and evidence|[Consent](docs/training/consent.md) · [prepared report](docs/training/report.md) · [debrief](docs/training/debrief.md) · [external checks](docs/PENDING.md)|

## Dependencies and reuse

Django 5.2, its SQLite backend, the standard authentication API and database sessions serve all three environments. The runtime pins include Argon2 and bindings, cryptography, PyOTP, QR generation, Pillow for image decoding and ReportLab for private PDFs. Other packages support these libraries. Gunicorn lives in `deploy/ubuntu.txt`. Playwright in `tools/test.txt` is optional for local browser checks and PDF regeneration. Run `python -m playwright install chromium` if system Chromium is unavailable. From the root run `python tools/print_note.py` to print the editable HTML. Edit the graph definitions in `tools/diagrams.py` and run that script with Graphviz installed to regenerate all DOT and SVG pairs. The slides are editable in PowerPoint.

Assets in [static/vendor](static/vendor) include Bootstrap CSS 5.3.8, Chart.js 4.5.1, Lucide 0.544.0 and Fontsource Latin variable releases of Manrope and Inter. Their license files are included alongside them. The shield and landing artwork are local SVGs. The running site needs no CDN, outbound API, payment provider or scheduled worker.

This is a teaching system. Read [the remaining checks](docs/PENDING.md) before claiming lab, human or hosting results. Avoid real identities, regulated financial records and external traffic tests.
