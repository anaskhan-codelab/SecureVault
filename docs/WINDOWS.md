# Windows 11 and VS Code

Install 64-bit Python 3.12 with the Python launcher, Git for Windows, VS Code and its Python extension. GitHub CLI is optional. Use your own non-administrator account and a private drive. Open PowerShell in the directory containing SecureVault.zip and choose a fresh destination.

```powershell
Expand-Archive .\SecureVault.zip -DestinationPath .\CSC232
Set-Location .\CSC232\SecureVault
py -3.12 --version
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python -m pip check
$env:SV_MODE = "dev"
$env:SV_HOME = Join-Path $HOME ".securevault-dev"
New-Item -ItemType Directory -Path $env:SV_HOME -ErrorAction Stop
$account = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
icacls $env:SV_HOME /inheritance:r /grant:r "$($account):(OI)(CI)F"
& $python -m vault.provision init
& $python manage.py migrate
& $python manage.py check
& $python manage.py seed
& $python manage.py runserver 127.0.0.1:8000 --insecure
```

Stop after any error. The directory must be new and accessible only to the owner. Keep it outside source, public folders and synced storage. Expect Python 3.12.x, successful dependency checks, migrations ending in OK and zero system issues. Seed prints distinct credentials once. Save these privately, then open http://127.0.0.1:8000/ and follow [first login](../README.md). Use an authenticator with automatic time. Leave sensitive screens out of recordings. Press Ctrl+C to stop.

Run `code .` and use **Python → Select Interpreter** to choose the executable above. Explicitly calling the venv Python avoids changing script execution policy. In a new terminal inside the same project run

```powershell
$env:SV_MODE = "dev"
$env:SV_HOME = Join-Path $HOME ".securevault-dev"
$python = ".\.venv\Scripts\python.exe"
& $python manage.py test -v 2
& $python manage.py runserver 127.0.0.1:8000 --insecure
```

## Source control and private publication

Use **one** source route. The ZIP lacks Git history. If you have the separate bundle, start in its parent directory and use `git clone SecureVault.bundle SecureVault` then `Set-Location SecureVault` and `git remote remove origin`. This drops the local bundle reference. With an existing GitHub repository use `gh repo clone anaskhan-codelab/SecureVault` instead and keep its origin. Start setup above at the Python version check.

For a ZIP checkout only, run the following from inside the project. Verify your own Git identity and inspect the staged list before committing. The checker is an additional guard and cannot replace review.

```powershell
git init -b main
git add .
git diff --cached --stat
py -3.12 tools/check_package.py
git commit -m "Add SecureVault course project"
```

Use `gh auth status` and `gh api user --jq .login` to verify the intended owner. Use `gh auth login` locally if needed. Never paste a token into messages. For a new repository without an origin, run

```powershell
gh repo create anaskhan-codelab/SecureVault --private --source=. --remote=origin --push
```

For an already-created **empty** repository without an origin, use `git remote add origin https://github.com/anaskhan-codelab/SecureVault.git` then `git push -u origin main`. Never overwrite existing history. Verify `git rev-parse HEAD` matches `git ls-remote origin refs/heads/main`. For updates use a clean working tree, `git pull --ff-only`, stage reviewed files explicitly, run the checker and tests, commit, then `git push`. From a reviewed commit, create a clean ZIP with `git archive --format=zip --prefix=SecureVault/ -o ../SecureVault.zip HEAD`. Never zip a working directory containing runtime data.
