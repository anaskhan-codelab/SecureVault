#!/bin/sh
# Run on the disconnected monitoring machine from a fresh private directory.
set -eu
umask 077
test ! -e ca.key
test ! -e vault.key
openssl req -x509 -newkey rsa:3072 -sha256 -days 365 -keyout ca.key -out ca.crt -subj '/CN=SV Lab CA' -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign'
openssl req -new -newkey rsa:3072 -nodes -keyout vault.key -out vault.csr -subj '/CN=vault.test'
printf '%s\n' 'subjectAltName=DNS:vault.test' 'extendedKeyUsage=serverAuth' 'basicConstraints=CA:FALSE' > leaf.ext
openssl x509 -req -in vault.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out vault.crt -days 90 -sha256 -extfile leaf.ext
openssl verify -CAfile ca.crt -verify_hostname vault.test vault.crt
