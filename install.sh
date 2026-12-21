#!/usr/bin/env sh
set -eu

INSTALL_DIR="${HOME}/.local/bin"
TARGET="${INSTALL_DIR}/asperay-geo"
RAW_URL="https://raw.githubusercontent.com/asperay-geo/ai-crawler-robots-check/main/geo_audit.py"

mkdir -p "${INSTALL_DIR}"
echo "Downloading Asperay AI Crawler & GEO Visibility Audit CLI..."
curl -fsSL "${RAW_URL}" -o "${TARGET}"
chmod +x "${TARGET}"

echo "Installed to ${TARGET}"
case ":${PATH}:" in
  *":${INSTALL_DIR}:"*) ;;
  *) echo "Add to PATH: export PATH=\"${INSTALL_DIR}:\$PATH\"" ;;
esac
echo "Run: asperay-geo https://example.com"
