# Custom build (homelab)

`Actions → Build Custom RustDesk (Windows & Android) → Run workflow` builds Windows x64 and Android with the
homelab server baked in, and publishes them in the `custom` release.

- Server, key and API come from the secrets `RENDEZVOUS_SERVER`, `RS_PUB_KEY`, `API_SERVER`, or the defaults in
  `.github/scripts/patch_custom_server.py`. If upstream renames the strings the script patches, the build fails
  instead of shipping a client that points at the public servers. `verify_custom_server.py` then checks the built
  Windows library, and the fixed-name step checks the APK and the deb.
- The patch and verify steps in `flutter-build.yml` only run with the input `custom-client: true`, which only
  `build-custom.yml` sets; the other callers build the stock client. Release uploads are fatal, so the fixed names
  never point at assets from an older run. `python3 .github/tests/test_custom_workflows.py` checks these rules.
- No password is baked in: the release is public and the salted hash alone is enough to log in. Each device generates
  its own on first start and posts it, encrypted and signed, to the homelab (`.github/custom/homelab_enroll.rs`).
- `test_build` uploads to the draft release `custom-test` instead (create it first: `gh release create custom-test
  --draft --prerelease --notes test`), so a build can be tried before the public links change.
- After the build, `fixed-name-downloads` copies the newest files to names that never change
  (`rustdesk-soporte.exe`, `rustdesk-soporte.msi`, `rustdesk-soporte.apk`) and checks that the
  APK really contains the homelab server. `https://app.karbono.es/win` and `/android` redirect to those.
  Run the workflow with `only_links` ticked to refresh them without building (about a minute).
- Android signing: with the secrets `ANDROID_SIGNING_KEY` (base64 keystore), `ANDROID_ALIAS`,
  `ANDROID_KEY_STORE_PASSWORD` and `ANDROID_KEY_PASSWORD` every build is signed with the same key, so a new APK
  installs over the old one. Without them each build gets a throwaway debug key and Android refuses the update.
- The Windows exe is not code-signed: SmartScreen shows "unknown publisher" (More info → Run anyway).
- Built: Windows x64, Android, and Linux x86_64 (deb, rpm, Arch package, AppImage). The AppImage is the one behind
  `https://app.karbono.es/linux`. macOS is built for Apple silicon only. Everything else (Intel macOS, iOS, ARM Windows/Linux, web) is switched off. The nightly schedule is off.
