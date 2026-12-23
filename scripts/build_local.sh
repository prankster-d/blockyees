#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
xcodebuild -version
xcodegen generate --spec project-local.yml
work=$(mktemp -d "$PWD/build-local.XXXXXXXX")
xcodebuild build -project BlockyeesLocal.xcodeproj -scheme BlockyeesLocal \
  -configuration Release -sdk iphoneos -destination 'generic/platform=iOS' \
  -derivedDataPath "$work" CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO
app="$work/Build/Products/Release-iphoneos/BlockyeesLocal.app"
xcrun lipo "$app/BlockyeesLocal" -verify_arch arm64
xcrun vtool -show-build "$app/BlockyeesLocal" | grep -E 'platform +IOS[[:space:]]*$'
ipa="$work/BlockyeesLocal-unsigned.ipa"
python3 scripts/package_local.py "$app" "$ipa"
(cd "$work" && shasum -a 256 BlockyeesLocal-unsigned.ipa > SHA256.txt)
echo "Unsigned, not installable: $ipa"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
  echo "directory=$work" >> "$GITHUB_OUTPUT"
fi
