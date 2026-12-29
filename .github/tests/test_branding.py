import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
BRANDING_SCRIPT = REPO / ".github" / "scripts" / "patch_branding.py"
PATCH_CUSTOM_SCRIPT = REPO / ".github" / "scripts" / "patch_custom_server.py"


class BrandingPatchTests(unittest.TestCase):
    def _copy_targets(self, dst: Path):
        rels = [
            "libs/hbb_common/src/config.rs",
            "src/common.rs",
            "src/lib.rs",
            "src/server.rs",
            "res/rustdesk.desktop",
            "flutter/android/app/src/main/AndroidManifest.xml",
            "flutter/android/app/src/main/res/values/ic_launcher_background.xml",
            "flutter/android/app/src/main/res/values/colors.xml",
            "flutter/windows/runner/Runner.rc",
            "res/msi/Package/Language/Package.en-us.wxl",
            "flutter/lib/common.dart",
            "flutter/lib/desktop/pages/desktop_home_page.dart",
            "flutter/lib/mobile/pages/home_page.dart",
            "flutter/lib/desktop/pages/desktop_setting_page.dart",
        ]
        # Include all icon targets
        brand_files = REPO / ".github" / "custom" / "branding" / "files"
        for src in brand_files.rglob("*"):
            if src.is_file():
                rels.append(str(src.relative_to(brand_files)))
        for rel in rels:
            sp = REPO / rel
            if not sp.exists() and rel.startswith("res/msi/Package/Resources/"):
                continue
            dp = dst / rel
            dp.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, dp)

    def test_patch_custom_server_and_branding_twice_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            self._copy_targets(work)
            snapshots = []
            for run_idx in (1, 2):
                proc = subprocess.run(
                    [sys.executable, str(PATCH_CUSTOM_SCRIPT)],
                    cwd=work,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"run {run_idx} failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
                )
                snapshots.append({
                    str(p.relative_to(work)): p.read_bytes()
                    for p in sorted(work.rglob("*"))
                    if p.is_file()
                })
            self.assertEqual(snapshots[0], snapshots[1], "second run modified files (not idempotent)")
            for rel in (
                "flutter/lib/desktop/pages/desktop_home_page.dart",
                "flutter/lib/mobile/pages/home_page.dart",
                "flutter/lib/desktop/pages/desktop_setting_page.dart",
            ):
                txt = (work / rel).read_text(encoding="utf-8")
                self.assertEqual(txt.count("karbono_banner.dart"), 1, f"duplicate import in {rel}")

            # Banner installed
            self.assertTrue((work / "flutter/lib/common/widgets/karbono_banner.dart").is_file())
            # Visible labels changed while internal names stay rustdesk
            desktop = (work / "res/rustdesk.desktop").read_text(encoding="utf-8")
            self.assertIn("Name=RustDesk", desktop)
            self.assertIn("Exec=rustdesk %u", desktop)
            self.assertIn("Icon=rustdesk", desktop)
            self.assertIn("StartupWMClass=rustdesk", desktop)

            rc_txt = (work / "flutter/windows/runner/Runner.rc").read_text(encoding="utf-8")
            self.assertIn('"ProductName", "RustDesk"', rc_txt)
            self.assertIn('"InternalName", "rustdesk"', rc_txt)
            self.assertIn('"OriginalFilename", "rustdesk.exe"', rc_txt)

            manifest = (work / "flutter/android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
            self.assertIn('android:label="RustDesk"', manifest)

            ic_bg = (work / "flutter/android/app/src/main/res/values/ic_launcher_background.xml").read_text(encoding="utf-8")
            self.assertIn("#0F172A", ic_bg)
            self.assertNotIn("#ffffff", ic_bg.lower())

            colors_xml = (work / "flutter/android/app/src/main/res/values/colors.xml").read_text(encoding="utf-8")
            self.assertIn("#FF1D4ED8", colors_xml)

            common = (work / "flutter/lib/common.dart").read_text(encoding="utf-8")
            self.assertIn("Color(0xFF1D4ED8)", common)
            self.assertIn("Color(0xFF0F172A)", common)
            self.assertIn("Color(0xFF86EED1)", common)

            # Internal APP_NAME in Rust stays untouched
            cfg_rs = (work / "libs/hbb_common/src/config.rs").read_text(encoding="utf-8")
            self.assertIn('RwLock::new("RustDesk".to_owned())', cfg_rs)

            # Icons replaced with Karbono branding files
            self.assertEqual(
                (work / "flutter/assets/icon.svg").read_bytes(),
                (REPO / ".github/custom/branding/files/flutter/assets/icon.svg").read_bytes(),
            )
            for bmp in ("WixUIDialogBmp.bmp", "WixUIBannerBmp.bmp"):
                self.assertEqual(
                    (work / "res/msi/Package/Resources" / bmp).read_bytes(),
                    (REPO / ".github/custom/branding/files/res/msi/Package/Resources" / bmp).read_bytes(),
                )


if __name__ == "__main__":
    unittest.main()
