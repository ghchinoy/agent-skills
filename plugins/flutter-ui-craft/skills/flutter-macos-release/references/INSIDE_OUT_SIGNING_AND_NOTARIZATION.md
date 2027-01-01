# Inside-Out Signing, Portable Helpers & Apple Notarization Playbook

Battle-tested patterns for distributing Flutter macOS apps (including apps embedding native Go/Rust/CGO daemons).

---

## 1. Portable Dylib Bundling & `otool -L` Gate

When embedding a native helper (e.g., a Go CGO binary linked against Homebrew `icu4c`) into `Contents/Helpers/`:

```bash
CONTENTS="$APP_PATH/Contents"
HELPERS_DIR="$CONTENTS/Helpers"
FRAMEWORKS_DIR="$CONTENTS/Frameworks"

mkdir -p "$HELPERS_DIR" "$FRAMEWORKS_DIR"
cp -f "$HELPER_BIN" "$HELPERS_DIR/my-helper"
chmod 755 "$HELPERS_DIR/my-helper"

bundle_non_system_dylibs() {
  local binary="$1"
  local loader_prefix="$2"
  local deps
  deps="$(otool -L "$binary" | tail -n +2 | awk '{print $1}' | grep -E '^(/opt/homebrew/|/usr/local/)' || true)"
  for dep in $deps; do
    local base="$(basename "$dep")"
    local dest="$FRAMEWORKS_DIR/$base"
    if [ ! -f "$dest" ]; then
      cp -fL "$dep" "$dest"
      chmod 755 "$dest"
      install_name_tool -id "@loader_path/$base" "$dest"
      bundle_non_system_dylibs "$dest" "@loader_path"
    fi
    install_name_tool -change "$dep" "${loader_prefix}/${base}" "$binary"
  done
}

bundle_non_system_dylibs "$HELPERS_DIR/my-helper" "@executable_path/../Frameworks"

# Mandatory portability gate: reject any /opt/homebrew, /usr/local, or /Users links
for bin in "$HELPERS_DIR"/* "$FRAMEWORKS_DIR"/*.dylib; do
  [ -f "$bin" ] || continue
  if otool -L "$bin" | tail -n +2 | grep -E '(/opt/homebrew/|/usr/local/|/Users/)'; then
    echo "ERROR: Non-portable dylib link in $bin" >&2
    exit 1
  fi
done
```

---

## 2. Five-Stage Inside-Out Signing (Never `--deep`)

```bash
xattr -cr "$APP_PATH" || true

sign_item() {
  local item="$1"
  local ent="${2:-}"
  if [ "$SIGN_ID" = "-" ]; then
    codesign --force --sign - ${ent:+--entitlements "$ent"} "$item"
  else
    codesign --force --options runtime --timestamp ${ent:+--entitlements "$ent"} --sign "$SIGN_ID" "$item"
  fi
}

# 1. Loose dylibs
for dylib in "$FRAMEWORKS_DIR"/*.dylib; do [ -f "$dylib" ] && sign_item "$dylib"; done

# 2. Nested frameworks (inner dylibs first, then framework bundle)
for fw in "$FRAMEWORKS_DIR"/*.framework; do
  [ -d "$fw" ] || continue
  while IFS= read -r nested; do sign_item "$nested"; done < <(find "$fw" -type f -name "*.dylib")
  sign_item "$fw"
done

# 3. Helpers (with helper.entitlements)
for helper in "$HELPERS_DIR"/*; do [ -x "$helper" ] && sign_item "$helper" "$HELPER_ENTITLEMENTS"; done

# 4. PlugIns (if present)
if [ -d "$CONTENTS/PlugIns" ]; then
  for plugin in "$CONTENTS/PlugIns"/*; do [ -e "$plugin" ] && sign_item "$plugin"; done
fi

# 5. Outer .app bundle LAST (with Release.entitlements)
sign_item "$APP_PATH" "$APP_ENTITLEMENTS"

# Strict verification (here --deep IS appropriate)
codesign --verify --deep --strict --verbose=2 "$APP_PATH"
```

---

## 3. Notarization, Stapling & DMG Packaging

```bash
# Notarize .app (using App Store Connect API key in CI, or --keychain-profile locally)
TMP_ZIP="$(mktemp -u /tmp/notary-app.XXXXXX).zip"
ditto -c -k --keepParent "$APP_PATH" "$TMP_ZIP"
xcrun notarytool submit "$TMP_ZIP" --key "$APPLE_API_KEY_PATH" --key-id "$APPLE_API_KEY_ID" --issuer "$APPLE_API_ISSUER_ID" --wait
xcrun stapler staple "$APP_PATH"
xcrun stapler validate "$APP_PATH"
spctl --assess --type execute --verbose=4 "$APP_PATH"
rm -f "$TMP_ZIP"

# Create, sign, notarize & staple drag-and-drop DMG
STAGING="$(mktemp -d /tmp/dmg-stage.XXXXXX)"
cp -R "$APP_PATH" "$STAGING/$(basename "$APP_PATH")"
ln -s /Applications "$STAGING/Applications"
hdiutil create -volname "${APP_NAME} ${APP_VERSION}" -srcfolder "$STAGING" -ov -format UDZO "$DMG_PATH"
rm -rf "$STAGING"

codesign --force --timestamp --sign "$SIGN_ID" "$DMG_PATH"
xcrun notarytool submit "$DMG_PATH" --key "$APPLE_API_KEY_PATH" --key-id "$APPLE_API_KEY_ID" --issuer "$APPLE_API_ISSUER_ID" --wait
xcrun stapler staple "$DMG_PATH"
xcrun stapler validate "$DMG_PATH"
spctl --assess --type open --context context:primary-signature --verbose=4 "$DMG_PATH"
```

---

## 4. Ephemeral CI Keychain (GitHub Actions `macos-latest`)

```bash
KEYCHAIN_PATH="$RUNNER_TEMP/app-signing.keychain-db"
KEYCHAIN_PASS="$(openssl rand -base64 24)"
CERT_PATH="$RUNNER_TEMP/dev-id.p12"

echo "$APPLE_CERTIFICATE_P12_BASE64" | base64 --decode > "$CERT_PATH"
security create-keychain -p "$KEYCHAIN_PASS" "$KEYCHAIN_PATH"
security set-keychain-settings -lut 21600 "$KEYCHAIN_PATH"
security unlock-keychain -p "$KEYCHAIN_PASS" "$KEYCHAIN_PATH"
security import "$CERT_PATH" -P "$APPLE_CERTIFICATE_PASSWORD" -A -t cert -f pkcs12 -k "$KEYCHAIN_PATH"
security list-keychain -d user -s "$KEYCHAIN_PATH"
security set-key-partition-list -S apple-tool:,apple: -k "$KEYCHAIN_PASS" "$KEYCHAIN_PATH"
rm -f "$CERT_PATH"
```

---

## 5. Local Dev Install & Disk Space Hygiene

- **AMFI Symlink Workaround:** For local ad-hoc builds with App Sandbox disabled, do **not** `cp -R MyApp.app /Applications/` (macOS attaches `com.apple.provenance` and AMFI kills the process on launch). Use:
  ```bash
  rm -rf /Applications/MyApp.app
  ln -s "$PWD/build/macos/Build/Products/Release/MyApp.app" /Applications/MyApp.app
  ```
- **Surgical Prune Instead of `flutter clean`:** Delete `build/macos/Build/Intermediates.noindex`, `build/macos/ModuleCache.noindex`, and `FlutterMacOS.framework.dSYM` to reclaim ~2GB without breaking `/Applications/MyApp.app`.

---

## 6. Release Please for Flutter (`release-please-config.json`)

```json
{
  "packages": {
    ".": {
      "release-type": "dart",
      "package-name": "my_flutter_app"
    }
  }
}
```
Use Conventional Commits (`feat:`, `fix:`, `chore:`, `feat!:`) and let `googleapis/release-please-action@v4` bump `pubspec.yaml` and `CHANGELOG.md` automatically.
