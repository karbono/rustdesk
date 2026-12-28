#!/usr/bin/env python3
"""Bake the homelab server into the client. Fails the build if upstream changed the
strings, instead of silently shipping a client that points at the public servers."""
import json
import os
import sys

server = os.environ.get("RENDEZVOUS_SERVER") or "rd.karbono.es"
key = os.environ.get("RS_PUB_KEY") or "ksulzKNoqGUqVDSrdFrZg9x7vyA9CWdYe0QttmYPtbQ="
api = os.environ.get("API_SERVER") or "https://rd.karbono.es"

# Settings baked into the client. OVERWRITE_SETTINGS wins over the user's own config and the UI
# shows them read-only (is_option_fixed), so nobody can point the client at the public servers.
# Only the permanent password of each device lets anyone in: no temporary password, no click-to-accept.
LOCKED = {
    "custom-rendezvous-server": server,
    "key": key,
    "api-server": api,
    "relay-server": server,
    "approve-mode": "password",
    "verification-method": "use-permanent-password",
}
# BUILTIN_SETTINGS: switches the Flutter UI reads (mainGetBuildinOption) to hide whole sections.
BUILTIN = {
    "hide-server-settings": "Y",
    "hide-network-settings": "Y",
    "disable-change-permanent-password": "Y",
}
# OVERWRITE_DISPLAY_SETTINGS: what a new remote session starts with (scale to the window, muted).
DISPLAY = {
    "view_style": "adaptive",
    "disable_audio": "Y",
}

# No password goes into the binary: the release is public, and a salted hash is already enough to log in
# (verify_h1 only checks sha256(h1 + challenge)). Each device generates its own on first start and sends
# it, encrypted to this key, to the homelab: see .github/custom/homelab_enroll.rs.
SEAL_PK = "E9ONcV4oy4k1EnxApeqKa6Ksx/rqSw4k1GIFI8PFvgU="
ENROLL_URL = "https://app.karbono.es/hl-enroll"
MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "custom", "homelab_enroll.rs")


def empty_map(name):
    return f"pub static ref {name}: RwLock<HashMap<String, String>> = Default::default();"


def rust_map(name, entries):
    pairs = ", ".join(f"({json.dumps(k)}.to_owned(), {json.dumps(v)}.to_owned())" for k, v in entries.items())
    return f"pub static ref {name}: RwLock<HashMap<String, String>> = RwLock::new(HashMap::from([{pairs}]));"


PATCHES = [
    ("libs/hbb_common/src/config.rs", '"rs-ny.rustdesk.com"', f'"{server}"'),
    ("libs/hbb_common/src/config.rs", '"OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw="', f'"{key}"'),
    ("src/common.rs", '"https://admin.rustdesk.com".to_owned()', f'"{api}".to_owned()'),
    ("libs/hbb_common/src/config.rs", empty_map("OVERWRITE_SETTINGS"), rust_map("OVERWRITE_SETTINGS", LOCKED)),
    ("libs/hbb_common/src/config.rs", empty_map("BUILTIN_SETTINGS"), rust_map("BUILTIN_SETTINGS", BUILTIN)),
    ("libs/hbb_common/src/config.rs", empty_map("OVERWRITE_DISPLAY_SETTINGS"), rust_map("OVERWRITE_DISPLAY_SETTINGS", DISPLAY)),
    ("src/lib.rs", "mod client;\nmod lan;", "mod client;\n#[cfg(not(target_os = \"ios\"))]\nmod homelab_enroll;\nmod lan;"),
    # Right after the configuration is loaded and synced, before the host goes online (mobile, then desktop).
    ("src/server.rs",
     "    allow_err!(crate::trusted_devices::initialize());\n    crate::RendezvousMediator::start_all().await;",
     "    allow_err!(crate::trusted_devices::initialize());\n    crate::homelab_enroll::start();\n    crate::RendezvousMediator::start_all().await;"),
    ("src/server.rs",
     "        allow_err!(crate::trusted_devices::initialize());\n        #[cfg(target_os = \"windows\")]",
     "        allow_err!(crate::trusted_devices::initialize());\n        crate::homelab_enroll::start();\n        #[cfg(target_os = \"windows\")]"),
]
with open(MODULE, encoding="utf-8") as f:
    module = f.read()
for mark, value in (("@SEAL_PK@", SEAL_PK), ("@ENROLL_URL@", ENROLL_URL)):
    if module.count(mark) != 1:
        sys.exit(f"ERROR: {mark} must appear once in homelab_enroll.rs")
    module = module.replace(mark, value)
with open("src/homelab_enroll.rs", "w", encoding="utf-8") as f:
    f.write(module)
for path, old, new in PATCHES:
    with open(path, encoding="utf-8") as f:
        s = f.read()
    if old in s:
        s = s.replace(old, new)
        with open(path, "w", encoding="utf-8") as f:
            f.write(s)
        print(f"patched {path}: {old[:60]}")
    elif new in s:
        print(f"already patched {path}")
    else:
        sys.exit(f"ERROR: {old} not found in {path}: upstream changed, update patch_custom_server.py")

# Apply Karbono Remoto visual branding (icons, palette, banner, visible labels).
import subprocess
branding_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patch_branding.py")
subprocess.run([sys.executable, branding_script], check=True)
