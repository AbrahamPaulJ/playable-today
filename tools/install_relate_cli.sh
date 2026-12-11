#!/usr/bin/env bash
# Install the Relate CLI at the same version as the pinned Python package (relate-db in pyproject.toml).
# relatedb.ai/install.sh always takes the latest release, and a CLI newer than the Python package can write a store
# format that package cannot open (1.6.0 CLI vs 1.5.0 package: "unsupported snapshot version 9"). Linux and macOS.
set -euo pipefail
VERSION="${RELATE_VERSION:-1.6.0}"
case "$(uname -s)" in Linux) os=linux ;; Darwin) os=darwin ;; *) echo "unsupported OS $(uname -s)"; exit 1 ;; esac
case "$(uname -m)" in x86_64|amd64) arch=amd64 ;; arm64|aarch64) arch=arm64 ;; *) echo "unsupported arch $(uname -m)"; exit 1 ;; esac
asset="relate-$os-$arch"
base="https://github.com/relatedb/relate/releases/download/v$VERSION"
dest="$HOME/.local/bin"
tmp="$(mktemp -d)"
curl -sSfL "$base/$asset" -o "$tmp/$asset"
curl -sSfL "$base/SHA256SUMS" -o "$tmp/SHA256SUMS"
want="$(awk -v a="$asset" '$2 == a {print $1}' "$tmp/SHA256SUMS")"
if command -v sha256sum >/dev/null; then got="$(sha256sum "$tmp/$asset" | awk '{print $1}')"
else got="$(shasum -a 256 "$tmp/$asset" | awk '{print $1}')"; fi
[ -n "$want" ] && [ "$want" = "$got" ] || { echo "checksum mismatch for $asset: want '$want' got '$got'"; exit 1; }
mkdir -p "$dest"
install -m 0755 "$tmp/$asset" "$dest/relate"
"$dest/relate" --version | head -1
