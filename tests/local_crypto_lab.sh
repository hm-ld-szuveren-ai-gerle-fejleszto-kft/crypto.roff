#!/usr/bin/env bash
# :3 local tests only, and never real secrets.
# Use test-only credentials and local temporary directories.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p build
TMP="$(mktemp -d build/crypto-lab.XXXXXX)"
trap 'rm -rf "$TMP"' EXIT
export GNUPGHOME="$TMP/gnupg"
mkdir -p "$GNUPGHOME"
chmod 700 "$GNUPGHOME"

printf 'abc' | openssl dgst -sha256 | grep -F 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'
printf 'test message\n' > "$TMP/message.txt"
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "$TMP/rsa.pem"
openssl pkey -in "$TMP/rsa.pem" -pubout -out "$TMP/rsa.pub"
openssl dgst -sha256 -sign "$TMP/rsa.pem" -out "$TMP/message.sig" "$TMP/message.txt"
openssl dgst -sha256 -verify "$TMP/rsa.pub" -signature "$TMP/message.sig" "$TMP/message.txt" | grep -F 'Verified OK'

ssh-keygen -q -t ed25519 -N '' -f "$TMP/id_ed25519"
ssh-keygen -y -f "$TMP/id_ed25519" > "$TMP/derived.pub"
awk '{print $1, $2}' "$TMP/id_ed25519.pub" > "$TMP/original.key"
awk '{print $1, $2}' "$TMP/derived.pub" > "$TMP/derived.key"
cmp "$TMP/original.key" "$TMP/derived.key"

printf 'test message\n' > "$TMP/plain.txt"
printf '%s\n' 'test-only-passphrase' | gpg --batch --yes --pinentry-mode loopback --passphrase-fd 0 --symmetric --cipher-algo AES256 --output "$TMP/plain.txt.gpg" "$TMP/plain.txt"
printf '%s\n' 'test-only-passphrase' | gpg --batch --yes --pinentry-mode loopback --passphrase-fd 0 --decrypt --output "$TMP/decrypted.txt" "$TMP/plain.txt.gpg"
cmp "$TMP/plain.txt" "$TMP/decrypted.txt"
printf 'PASS: local crypto labs\n'
