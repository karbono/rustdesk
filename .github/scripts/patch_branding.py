#!/usr/bin/env python3
"""Apply Karbono Remoto visual branding (icons, palette, banner, visible labels).

Keeps internal identifiers (`rustdesk` binary, package, service, APP_NAME) untouched
so updates install in-place and Linux wrappers/services keep working.
Fails loudly if any upstream anchor string changes.
"""
import os
import shutil
import sys

ROOT = os.getcwd()
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CUSTOM_DIR = os.path.join(SCRIPT_DIR, "..", "custom")
BRANDING_FILES = os.path.join(CUSTOM_DIR, "branding", "files")
BANNER_SRC = os.path.join(CUSTOM_DIR, "karbono_banner.dart")
BANNER_DST = os.path.join("flutter", "lib", "common", "widgets", "karbono_banner.dart")

TEXT_PATCHES = [
    # Linux desktop launcher (keep Exec/Icon/StartupWMClass as rustdesk)
    (
        "res/rustdesk.desktop",
        "Name=RustDesk\nGenericName=Remote Desktop\nComment=Remote Desktop",
        "Name=Karbono Remoto\nGenericName=Soporte Remoto Karbono\nComment=Cliente oficial de Karbono (rd.karbono.es)",
    ),
    # Android visible labels
    (
        "flutter/android/app/src/main/AndroidManifest.xml",
        'android:label="RustDesk"',
        'android:label="Karbono Remoto"',
    ),
    (
        "flutter/android/app/src/main/AndroidManifest.xml",
        'android:label="RustDesk Input"',
        'android:label="Karbono Remoto Input"',
    ),
    # Windows exe metadata (keep InternalName and OriginalFilename as rustdesk)
    (
        "flutter/windows/runner/Runner.rc",
        'VALUE "CompanyName", "Purslane Tech Pte. Ltd." "\\0"',
        'VALUE "CompanyName", "Karbono" "\\0"',
    ),
    (
        "flutter/windows/runner/Runner.rc",
        'VALUE "FileDescription", "RustDesk Remote Desktop" "\\0"',
        'VALUE "FileDescription", "Karbono Remoto (Soporte Oficial)" "\\0"',
    ),
    (
        "flutter/windows/runner/Runner.rc",
        'VALUE "ProductName", "RustDesk" "\\0"',
        'VALUE "ProductName", "Karbono Remoto" "\\0"',
    ),
    # Windows MSI visible labels (keep Service_DisplayName and binary refs safe)
    (
        "res/msi/Package/Language/Package.en-us.wxl",
        '<String Id="AR_Comment" Value="RustDesk" />',
        '<String Id="AR_Comment" Value="Karbono Remoto (Cliente oficial)" />',
    ),
    (
        "res/msi/Package/Language/Package.en-us.wxl",
        '<String Id="F_App" Value="RustDesk" />',
        '<String Id="F_App" Value="Karbono Remoto" />',
    ),
    (
        "res/msi/Package/Language/Package.en-us.wxl",
        '<String Id="F_App_Desc" Value="RustDesk - Main programs installations." />',
        '<String Id="F_App_Desc" Value="Karbono Remoto - Instalacion principal." />',
    ),
    (
        "res/msi/Package/Language/Package.en-us.wxl",
        '<String Id="SC_Client" Value="RustDesk" />',
        '<String Id="SC_Client" Value="Karbono Remoto" />',
    ),
    (
        "res/msi/Package/Language/Package.en-us.wxl",
        '<String Id="SC_Client_Desc" Value="Start RustDesk." />',
        '<String Id="SC_Client_Desc" Value="Abrir Karbono Remoto." />',
    ),
    (
        "res/msi/Package/Language/Package.en-us.wxl",
        '<String Id="SC_Client_Tray" Value="RustDesk Tray" />',
        '<String Id="SC_Client_Tray" Value="Karbono Remoto Tray" />',
    ),
    (
        "res/msi/Package/Language/Package.en-us.wxl",
        '<String Id="SC_Uninstall" Value="Uninstall RustDesk" />',
        '<String Id="SC_Uninstall" Value="Desinstalar Karbono Remoto" />',
    ),
    # Karbono palette in Flutter MyTheme (light + dark slate/cobalt/mint)
    (
        "flutter/lib/common.dart",
        "static const Color grayBg = Color(0xFFEFEFF2);",
        "static const Color grayBg = Color(0xFFF1F5F9);",
    ),
    (
        "flutter/lib/common.dart",
        "static const Color accent = Color(0xFF0071FF);",
        "static const Color accent = Color(0xFF1D4ED8);",
    ),
    (
        "flutter/lib/common.dart",
        "static const Color accent50 = Color(0x770071FF);",
        "static const Color accent50 = Color(0x771D4ED8);",
    ),
    (
        "flutter/lib/common.dart",
        "static const Color accent80 = Color(0xAA0071FF);",
        "static const Color accent80 = Color(0xAA1D4ED8);",
    ),
    (
        "flutter/lib/common.dart",
        "static const Color idColor = Color(0xFF00B6F0);",
        "static const Color idColor = Color(0xFF0F766E);",
    ),
    (
        "flutter/lib/common.dart",
        "static const Color button = Color(0xFF2C8CFF);",
        "static const Color button = Color(0xFF2563EB);",
    ),
    (
        "flutter/lib/common.dart",
        "scaffoldBackgroundColor: Colors.white,\n    dialogBackgroundColor: Colors.white,",
        "scaffoldBackgroundColor: Color(0xFFF8FAFC),\n    dialogBackgroundColor: Colors.white,",
    ),
    (
        "flutter/lib/common.dart",
        "colorScheme: ColorScheme.light(\n        primary: Colors.blue, secondary: accent, background: grayBg),",
        "colorScheme: ColorScheme.light(\n        primary: Color(0xFF1D4ED8), secondary: Color(0xFF0F766E), background: grayBg),",
    ),
    (
        "flutter/lib/common.dart",
        "scaffoldBackgroundColor: Color(0xFF18191E),\n    dialogBackgroundColor: Color(0xFF18191E),",
        "scaffoldBackgroundColor: Color(0xFF0F172A),\n    dialogBackgroundColor: Color(0xFF182338),",
    ),
    (
        "flutter/lib/common.dart",
        "cardColor: Color(0xFF24252B),",
        "cardColor: Color(0xFF182338),",
    ),
    (
        "flutter/lib/common.dart",
        "colorScheme: ColorScheme.dark(\n      primary: Colors.blue,\n      secondary: accent,\n      background: Color(0xFF24252B),\n    ),",
        "colorScheme: ColorScheme.dark(\n      primary: Color(0xFF60A5FA),\n      secondary: Color(0xFF86EED1),\n      background: Color(0xFF182338),\n    ),",
    ),
    # Desktop Home Page: official Karbono banner
    (
        "flutter/lib/desktop/pages/desktop_home_page.dart",
        "import 'package:flutter_hbb/common/widgets/custom_password.dart';",
        "import 'package:flutter_hbb/common/widgets/custom_password.dart';\nimport 'package:flutter_hbb/common/widgets/karbono_banner.dart';",
    ),
    (
        "flutter/lib/desktop/pages/desktop_home_page.dart",
        "    final children = <Widget>[\n      if (!isOutgoingOnly) buildPresetPasswordWarning(),",
        "    final children = <Widget>[\n      const KarbonoBanner(compact: true),\n      if (!isOutgoingOnly) buildPresetPasswordWarning(),",
    ),
    # Mobile Home Page: official Karbono banner
    (
        "flutter/lib/mobile/pages/home_page.dart",
        "import '../../common/widgets/chat_page.dart';",
        "import '../../common/widgets/chat_page.dart';\nimport '../../common/widgets/karbono_banner.dart';",
    ),
    (
        "flutter/lib/mobile/pages/home_page.dart",
        "          body: _pages.elementAt(_selectedIndex),",
        "          body: Column(\n            children: [\n              const KarbonoBanner(compact: true),\n              Expanded(child: _pages.elementAt(_selectedIndex)),\n            ],\n          ),",
    ),
    # Desktop About tab: full official Karbono banner
    (
        "flutter/lib/desktop/pages/desktop_setting_page.dart",
        "import 'package:flutter_hbb/common/widgets/setting_widgets.dart';",
        "import 'package:flutter_hbb/common/widgets/karbono_banner.dart';\nimport 'package:flutter_hbb/common/widgets/setting_widgets.dart';",
    ),
    (
        "flutter/lib/desktop/pages/desktop_setting_page.dart",
        "        child: _Card(title: translate('About RustDesk'), children: [\n          Column(\n            crossAxisAlignment: CrossAxisAlignment.start,\n            children: [",
        "        child: _Card(title: 'Acerca de Karbono Remoto', children: [\n          Column(\n            crossAxisAlignment: CrossAxisAlignment.start,\n            children: [\n              const KarbonoBanner(compact: false),",
    ),
]


def copy_icons():
    if not os.path.isdir(BRANDING_FILES):
        sys.exit(f"ERROR: missing branding assets dir: {BRANDING_FILES}")
    count = 0
    for dirpath, _, filenames in os.walk(BRANDING_FILES):
        for name in sorted(filenames):
            src = os.path.join(dirpath, name)
            rel = os.path.relpath(src, BRANDING_FILES)
            dst = os.path.join(ROOT, rel)
            rel_posix = rel.replace(os.sep, "/")
            is_new_msi_bmp = rel_posix in (
                "res/msi/Package/Resources/WixUIBannerBmp.bmp",
                "res/msi/Package/Resources/WixUIDialogBmp.bmp",
            )
            if is_new_msi_bmp:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
            elif not os.path.exists(dst):
                sys.exit(f"ERROR: expected upstream icon missing: {rel}")
            shutil.copy2(src, dst)
            count += 1
    print(f"branding: copied {count} icon assets")


def copy_banner_widget():
    if not os.path.isfile(BANNER_SRC):
        sys.exit(f"ERROR: missing banner widget: {BANNER_SRC}")
    dst = os.path.join(ROOT, BANNER_DST)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(BANNER_SRC, dst)
    print(f"branding: installed {BANNER_DST}")


def apply_text_patches():
    for rel, old, new in TEXT_PATCHES:
        path = os.path.join(ROOT, rel)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        if new in content:
            print(f"branding: already patched {rel}")
        elif old in content:
            content = content.replace(old, new)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"branding: patched {rel}")
        else:
            sys.exit(f"ERROR: anchor not found in {rel}: {old[:60]!r}")


def main():
    copy_icons()
    copy_banner_widget()
    apply_text_patches()
    print("branding: Karbono Remoto branding applied OK")


if __name__ == "__main__":
    main()
