#!/bin/bash
# Stage 40 (in container): release build of the launcher → out/launcher/studiowine.
set -euo pipefail
cd /src/launcher
cargo build --release --locked
mkdir -p /src/out/launcher
cp "${CARGO_TARGET_DIR:-target}/release/studiowine" /src/out/launcher/studiowine
# Licences of the crates compiled into it (MIT/Apache ask for them to travel with the binary).
rm -rf /src/out/launcher/licenses
python3 -I /src/build/tools/crate_licenses.py /src/out/launcher/licenses
echo "launcher built: /src/out/launcher/studiowine"
