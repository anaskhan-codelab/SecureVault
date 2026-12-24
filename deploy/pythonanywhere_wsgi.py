import os, sys

sys.path.insert(0, "/home/svdemo/SecureVault")
os.environ.update(
    SV_MODE="hosted",
    SV_HOST="svdemo.pythonanywhere.com",
    SV_HOME="/home/svdemo/sv-private",
)
from vault.wsgi import application
