"""Automated verification gate for Fusion360-Arabic Standard & Pro editions."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from build_arabic_pack import find_fusion_root
from cad_glossary import validate_specifiers
from qm_codec import extract_sources

WORKSPACE = Path(__file__).resolve().parent.parent
HASH_KEY_RE = re.compile(r"^[0-9a-f]{16}$")
ZIP_PATHS = {
    "standard": WORKSPACE / "dist/Fusion360-Arabic-Standard.zip",
    "pro": WORKSPACE / "dist/Fusion360-Arabic-Pro.zip",
}
NEUCAM_EN_ORIG = b"e\x00n\x00\x00\x00\x00\x00\x00\x00\x00\x00e\x00n\x00-\x00U\x00S\x00"
NEUCAM_TR_PATCH = b"t\x00r\x00\x00\x00\x00\x00\x00\x00\x00\x00e\x00n\x00-\x00U\x00S\x00"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def check_live_fusion() -> None:
    root = find_fusion_root()
    manifest_path = Path(os.environ["LOCALAPPDATA"]) / "Fusion360-Arabic/backups" / root.name / "manifest.json"
    mode = "tr-TR"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        mode = manifest.get("locale", "tr-TR")

    st_target = root / f"StringTable/{mode}"
    st_en = root / "StringTable/en-US"
    mismatches = 0
    for p in sorted(st_target.glob("*.xml")):
        tree = ET.parse(p)
        for lb in tree.findall(".//label"):
            dl = lb.attrib.get("devLabel", "")
            tr = lb.attrib.get("translation", "")
            if dl and not validate_specifiers(dl, tr):
                mismatches += 1
    assert mismatches == 0, f"Found {mismatches} specifier mismatches in live Fusion XMLs ({mode})"

    if mode == "tr-TR":
        missing = 0
        for p in sorted(st_en.glob("*.xml")):
            en_c = len(ET.parse(p).findall(".//label"))
            tr_c = len(ET.parse(st_target / p.name).findall(".//label")) if (st_target / p.name).exists() else 0
            if en_c > tr_c:
                missing += 1
        assert missing == 0, f"Found {missing} XML files missing en-US labels"

    short = "en" if mode == "en-US" else "tr"
    for rel in [
        f"{mode}/AdCoreUnitsUI.qm",
        f"{mode}/AdMaterialUI.qm",
        f"{mode}/AdUICore.qm",
        f"{mode}/ContentServiceUIImp.qm",
        f"Applications/Electron/LibEagle/bin/eagle_{short}.qm",
        f"translations/qtbase_{short}.qm",
    ]:
        entries = extract_sources(root / rel)
        assert len(entries) > 0, f"Empty/corrupt .qm: {rel}"

    if mode == "en-US":
        dll_bytes = (root / "Applications/CAM360/NaNeuCAM10.dll").read_bytes()
        assert NEUCAM_TR_PATCH in dll_bytes, "Live Pro mode missing tr->en-US patch in NaNeuCAM10.dll"
        ff_tr = root / "Applications/CAM360/Data/Translations/featureflags.tr.xml"
        assert ff_tr.exists() and "التصنيع" in ff_tr.read_text(encoding="utf-8"), "Missing Arabic featureflags.tr.xml"

    print(f"[PASS] Live Fusion verified in {mode} mode (0 specifier mismatches, all .qm catalogs valid)")


def check_zip_and_bat_format() -> None:
    for edition, zp in ZIP_PATHS.items():
        assert zp.exists(), f"Missing release ZIP: {zp}"
        with zipfile.ZipFile(zp, "r") as zf:
            names = zf.namelist()
            top_entries = {n.split("/")[0] for n in names}
            expected_top = {"Install-Arabic.bat", "Uninstall-Arabic.bat", "README.md", "data"}
            assert top_entries == expected_top, f"{edition} unexpected ZIP root layout: {top_entries}"

            for bat_name in ["Install-Arabic.bat", "Uninstall-Arabic.bat"]:
                raw = zf.read(bat_name)
                assert not raw.startswith(b"\xef\xbb\xbf"), f"{edition}/{bat_name} has UTF-8 BOM"
                try:
                    txt = raw.decode("ascii")
                except UnicodeDecodeError as exc:
                    raise AssertionError(f"{edition}/{bat_name} is not pure ASCII: {exc}") from exc
                assert b"\r\n" in raw and b"\n" not in raw.replace(b"\r\n", b""), f"{edition}/{bat_name} must use CRLF"
                if bat_name == "Install-Arabic.bat":
                    assert f"-Mode {edition}" in txt, f"{edition}/Install-Arabic.bat missing -Mode {edition}"

            ps1_raw = zf.read("data/installer.ps1")
            assert ps1_raw.startswith(b"\xef\xbb\xbf") and not ps1_raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"), (
                f"{edition}/data/installer.ps1 must have a single UTF-8 BOM"
            )
            assert "data/LICENSE.txt" in names, f"{edition} ZIP missing data/LICENSE.txt"
            hashed_dict = json.loads(zf.read("data/translations_ar.json").decode("utf-8"))
            assert len(hashed_dict) > 40000, f"{edition} dictionary unexpectedly small"
            non_hash = [k for k in hashed_dict if not HASH_KEY_RE.match(k)]
            assert not non_hash, f"{edition} contains unhashed English keys: {non_hash[:5]}"

    repo_dict = WORKSPACE / "translations/translations_ar_hashed.json"
    assert repo_dict.exists(), "Missing translations/translations_ar_hashed.json"
    repo_json = json.loads(repo_dict.read_text(encoding="utf-8"))
    assert all(HASH_KEY_RE.match(k) for k in repo_json), "Non-hash key found in translations_ar_hashed.json"
    for p in (WORKSPACE / "src").rglob("*"):
        assert p.suffix.lower() not in (".dll", ".exe", ".qm", ".xml"), f"Prohibited file in src/: {p}"

    print("[PASS] Release ZIPs, pure-ASCII CRLF .bat, single PS1 UTF-8 BOM, LICENSE, and hashed-dictionary hygiene verified")


def _build_fixture(td_path: Path, live_root: Path) -> Path:
    fix_root = td_path / "fusion_fixture"
    for d in [
        "StringTable/tr-TR", "StringTable/en-US",
        "Applications/CAM360/Data/Translations",
        "Applications/Electron/LibEagle/bin",
        "FusionDocStream/Autodesk/FusionDocAcad/StringTable/tr-TR",
        "FusionDocStream/Autodesk/FusionDocAcad/StringTable/en-US",
        "tr-TR", "de-DE", "en-US", "translations",
        "Neutron/UI/Base/Resources/Walkthrough/Configs/Strings/en-US",
        "Neutron/UI/Base/Resources/Walkthrough/Configs/Strings/tr-TR",
        "Python",
    ]:
        (fix_root / d).mkdir(parents=True, exist_ok=True)

    (fix_root / "Fusion360.exe").write_bytes(b"MZ-DUMMY-FUSION")
    shutil.copy2(live_root / "Applications/CAM360/NaNeuCAM10.dll", fix_root / "Applications/CAM360/NaNeuCAM10.dll")
    # If live NaNeuCAM10.dll is currently patched (pro mode), restore original bytes in fixture from backup if present
    live_bak_dll = Path(os.environ["LOCALAPPDATA"]) / "Fusion360-Arabic/backups" / live_root.name / "Applications/CAM360/NaNeuCAM10.dll"
    if live_bak_dll.exists():
        shutil.copy2(live_bak_dll, fix_root / "Applications/CAM360/NaNeuCAM10.dll")

    shutil.copy2(live_root / "translations/qtbase_ar.qm", fix_root / "translations/qtbase_ar.qm")
    shutil.copy2(live_root / "translations/qtbase_ar.qm", fix_root / "translations/qtbase_tr.qm")
    shutil.copy2(live_root / "translations/qtbase_ar.qm", fix_root / "translations/qtbase_en.qm")
    shutil.copy2(live_root / "de-DE/AdUICore.qm", fix_root / "de-DE/AdUICore.qm")
    shutil.copy2(live_root / "de-DE/AdUICore.qm", fix_root / "tr-TR/AdUICore.qm")
    shutil.copy2(live_root / "de-DE/AdUICore.qm", fix_root / "en-US/AdUICore.qm")
    shutil.copy2(live_root / "Applications/Electron/LibEagle/bin/eagle_de.qm", fix_root / "Applications/Electron/LibEagle/bin/eagle_de.qm")
    shutil.copy2(live_root / "Applications/CAM360/Data/Translations/turkish_tr.xml", fix_root / "Applications/CAM360/Data/Translations/turkish_tr.xml")
    shutil.copy2(live_root / "Applications/CAM360/Data/Translations/featureflags.en.xml", fix_root / "Applications/CAM360/Data/Translations/featureflags.en.xml")
    shutil.copy2(live_root / "Applications/CAM360/Data/Translations/featureflags.tr.xml", fix_root / "Applications/CAM360/Data/Translations/featureflags.tr.xml")

    sample_xml = (
        '<?xml version="1.0" encoding="utf-8"?><Resource>'
        '<label commandName="Extrude" devLabel="Extrude" translation="Ekstrüzyon"/>'
        '<label commandName="NewBtn" devLabel="Match Device Theme" translation="Cihaz"/>'
        '</Resource>'
    )
    en_xml = (
        '<?xml version="1.0" encoding="utf-8"?><Resource>'
        '<label commandName="Extrude" devLabel="Extrude" translation=""/>'
        '<label commandName="NewBtn" devLabel="Match Device Theme" translation=""/>'
        '<label commandName="ExtraNew" devLabel="Restore Defaults" translation=""/>'
        '</Resource>'
    )
    (fix_root / "StringTable/tr-TR/Test10.xml").write_text(sample_xml, encoding="utf-8")
    (fix_root / "StringTable/en-US/Test10.xml").write_text(en_xml, encoding="utf-8")
    (fix_root / "Neutron/UI/Base/Resources/Walkthrough/Configs/Strings/en-US/resources.json").write_text(
        '{"DoneButton": "Done"}', encoding="utf-8"
    )
    (fix_root / "Neutron/UI/Base/Resources/Walkthrough/Configs/Strings/tr-TR/resources.json").write_text(
        '{"DoneButton": "Bitti"}', encoding="utf-8"
    )
    (fix_root / "FusionCDEHostApps/fusion-home-tab").mkdir(parents=True, exist_ok=True)
    ht_payload = (
        ("/*p*/" * 205000)
        + 'e.exports=JSON.parse(\'{"text":{"greeting.title.returning":"Hi {userName}","topSection.sectionTitle":"Start working"}}\');'
        + 't.exports=JSON.parse(\'{"text":{"greeting.title.returning":"Merhaba {userName}","topSection.sectionTitle":"Çalışmaya başla"}}\');'
    )
    (fix_root / "FusionCDEHostApps/fusion-home-tab/5174.test.js").write_text(ht_payload, encoding="utf-8")
    return fix_root


def check_packaged_zip_e2e() -> None:
    live_root = find_fusion_root()
    for edition, zp in ZIP_PATHS.items():
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            extract_dir = td_path / "pkg"
            with zipfile.ZipFile(zp, "r") as zf:
                zf.extractall(extract_dir)

            fix_root = _build_fixture(td_path, live_root)
            opt_xml = td_path / "NMachineSpecificOptions.xml"
            opt_xml.write_bytes(
                ('<?xml version="1.0" encoding="UTF-16" standalone="no" ?>\n'
                 '<OptionGroups><BootstrapOptionsGroup SchemaVersion="2"></BootstrapOptionsGroup></OptionGroups>'
                ).encode("utf-16")
            )
            bak_base = td_path / "backups"

            orig_xml_sha = sha256_bytes((fix_root / "StringTable/tr-TR/Test10.xml").read_bytes())
            orig_en_xml_sha = sha256_bytes((fix_root / "StringTable/en-US/Test10.xml").read_bytes())
            orig_dll_sha = sha256_bytes((fix_root / "Applications/CAM360/NaNeuCAM10.dll").read_bytes())
            orig_ht_sha = sha256_bytes((fix_root / "FusionCDEHostApps/fusion-home-tab/5174.test.js").read_bytes())

            py_exe = live_root / "Python/python.exe"
            assert py_exe.exists(), f"Missing bundled python at {py_exe}"
            r_py = subprocess.run(
                [str(py_exe), str(extract_dir / "data/apply_pack.py"), "status",
                 "--fusion-root", str(fix_root), "--backup-base", str(bak_base)],
                capture_output=True, text=True, check=True,
            )
            assert json.loads(r_py.stdout.strip())["installed"] is False

            # Render offscreen WinForms UI preview PNGs for BOTH tabs from packaged ZIP
            for tab_idx in (0, 1):
                preview_png = td_path / f"ui_{edition}_tab{tab_idx}.png"
                subprocess.run(
                    [
                        "powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass",
                        "-File", str(extract_dir / "data/installer.ps1"),
                        "-Mode", edition, "-FusionRoot", str(fix_root),
                        "-PreviewTab", str(tab_idx), "-PreviewPng", str(preview_png),
                    ],
                    capture_output=True, text=True, check=True,
                )
                assert preview_png.exists() and preview_png.stat().st_size > 1000, f"Empty preview PNG for {edition} tab {tab_idx}"

            prefs_file = td_path / "terminology_prefs.json"

            # Exercise live WinForms Tab 2 ComboBox + Workshop/Default preset event handlers
            subprocess.run(
                [
                    "powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass",
                    "-File", str(extract_dir / "data/installer.ps1"),
                    "-Mode", edition, "-FusionRoot", str(fix_root),
                    "-PrefsJson", str(prefs_file), "-VerifyUiEvents",
                ],
                capture_output=True, text=True, check=True,
            )

            prefs_file.write_text('{"extrude": "إكسترود (Extrude)"}', encoding="utf-8")

            cmd_install = [
                "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", str(extract_dir / "data/installer.ps1"),
                "-Silent", "-Mode", edition,
                "-FusionRoot", str(fix_root),
                "-OptionsXml", str(opt_xml),
                "-BackupBase", str(bak_base),
                "-PrefsJson", str(prefs_file),
                "-HomeTab",
            ]
            r1 = subprocess.run(cmd_install, capture_output=True, text=True)
            assert r1.returncode == 0, f"{edition} install failed ({r1.returncode}):\nSTDOUT:\n{r1.stdout}\nSTDERR:\n{r1.stderr}"
            res1 = json.loads(r1.stdout.strip().splitlines()[-1])
            assert res1["status"] == "installed" and res1["mode"] == edition and res1["custom_terms_count"] == 1, res1

            if edition == "standard":
                parsed = ET.parse(fix_root / "StringTable/en-US/Test10.xml")
                by_cn = {lb.attrib["commandName"]: lb.attrib["translation"] for lb in parsed.findall(".//label")}
                assert by_cn["Extrude"] == "إكسترود (Extrude)", by_cn
                assert by_cn["NewBtn"] == "مطابقة سمة النظام", by_cn
                assert by_cn["ExtraNew"] == "استعادة الافتراضيات", by_cn
                assert sha256_bytes((fix_root / "StringTable/tr-TR/Test10.xml").read_bytes()) == orig_xml_sha
                assert sha256_bytes((fix_root / "Applications/CAM360/NaNeuCAM10.dll").read_bytes()) == orig_dll_sha
                ht_txt = (fix_root / "FusionCDEHostApps/fusion-home-tab/5174.test.js").read_text(encoding="utf-8")
                assert "ابدأ العمل" in ht_txt and "مرحبًا {userName}" in ht_txt, "Standard Home Tab en block not patched"
                assert "Çalışmaya başla" in ht_txt and "Start working" not in ht_txt, "Standard touched wrong Home Tab locale"
            else:
                parsed = ET.parse(fix_root / "StringTable/en-US/Test10.xml")
                by_cn = {lb.attrib["commandName"]: lb.attrib["translation"] for lb in parsed.findall(".//label")}
                assert by_cn["Extrude"] == "إكسترود (Extrude)", by_cn
                assert NEUCAM_TR_PATCH in (fix_root / "Applications/CAM360/NaNeuCAM10.dll").read_bytes()
                ff_tr_txt = (fix_root / "Applications/CAM360/Data/Translations/featureflags.tr.xml").read_text(encoding="utf-8")
                assert "التصنيع" in ff_tr_txt, "featureflags.tr.xml not localized"
                ht_txt = (fix_root / "FusionCDEHostApps/fusion-home-tab/5174.test.js").read_text(encoding="utf-8")
                assert "ابدأ العمل" in ht_txt and "مرحبًا {userName}" in ht_txt, "Pro Home Tab JS not patched"
                assert "Çalışmaya başla" in ht_txt and "Start working" not in ht_txt, "Pro touched wrong Home Tab locale"

            r2 = subprocess.run(cmd_install + ["-UpdateIfChanged"], capture_output=True, text=True, check=True)
            res2 = json.loads(r2.stdout.strip().splitlines()[-1])
            assert res2["status"] == "up_to_date", res2

            # Corrupt terminology_prefs.json must not crash install
            prefs_file.write_text("{corrupt-json", encoding="utf-8")
            r_corrupt_pref = subprocess.run(cmd_install + ["-UpdateIfChanged"], capture_output=True, text=True, check=True)
            res_cp = json.loads(r_corrupt_pref.stdout.strip().splitlines()[-1])
            assert res_cp["status"] == "installed" and res_cp["custom_terms_count"] == 0, res_cp

            manifest_file = bak_base / fix_root.name / "manifest.json"
            manifest_file.unlink()
            r3 = subprocess.run(cmd_install, capture_output=True, text=True)
            assert r3.returncode != 0 and "BACKUP_CORRUPT" in (r3.stdout + r3.stderr), (r3.stdout, r3.stderr)

            r4 = subprocess.run(cmd_install + ["-Force"], capture_output=True, text=True, check=True)
            res4 = json.loads(r4.stdout.strip().splitlines()[-1])
            assert res4["status"] == "installed", res4

            cmd_uninstall = [
                "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", str(extract_dir / "data/installer.ps1"),
                "-Uninstall", "-Silent",
                "-FusionRoot", str(fix_root),
                "-OptionsXml", str(opt_xml),
                "-BackupBase", str(bak_base),
            ]
            r5 = subprocess.run(cmd_uninstall, capture_output=True, text=True, check=True)
            res5 = json.loads(r5.stdout.strip().splitlines()[-1])
            assert res5["status"] == "restored", res5
            assert sha256_bytes((fix_root / "StringTable/tr-TR/Test10.xml").read_bytes()) == orig_xml_sha
            assert sha256_bytes((fix_root / "StringTable/en-US/Test10.xml").read_bytes()) == orig_en_xml_sha
            assert sha256_bytes((fix_root / "Applications/CAM360/NaNeuCAM10.dll").read_bytes()) == orig_dll_sha
            assert sha256_bytes((fix_root / "FusionCDEHostApps/fusion-home-tab/5174.test.js").read_bytes()) == orig_ht_sha
            assert not (fix_root / "Applications/CAM360/Data/Translations/english_en.xml").exists()
            opt_restored = ET.fromstring(opt_xml.read_bytes().decode("utf-16"))
            assert opt_restored.find("BootstrapOptionsGroup/userLanguageOptionId") is None

            # Test --restore flag alias via apply_pack.py on second quick cycle (pro/standard)
            r_re = subprocess.run(
                [str(py_exe), str(extract_dir / "data/apply_pack.py"), "install", "--mode", edition,
                 "--fusion-root", str(fix_root), "--options-xml", str(opt_xml), "--backup-base", str(bak_base)],
                capture_output=True, text=True, check=True,
            )
            assert json.loads(r_re.stdout.strip())["status"] == "installed"
            r_rest = subprocess.run(
                [str(py_exe), str(extract_dir / "data/apply_pack.py"), "--restore",
                 "--fusion-root", str(fix_root), "--options-xml", str(opt_xml), "--backup-base", str(bak_base)],
                capture_output=True, text=True, check=True,
            )
            assert json.loads(r_rest.stdout.strip())["status"] == "restored"

            if edition == "pro":
                # Simulate future Fusion update where NaNeuCAM10.dll pattern changed & unknown new labels exist
                (fix_root / "Applications/CAM360/NaNeuCAM10.dll").write_bytes(b"FUTURE-CHANGED-DLL")
                r_fut = subprocess.run(
                    [str(py_exe), str(extract_dir / "data/apply_pack.py"), "install", "--mode", "pro",
                     "--fusion-root", str(fix_root), "--options-xml", str(opt_xml), "--backup-base", str(bak_base)],
                    capture_output=True, text=True, check=True,
                )
                fut_res = json.loads(r_fut.stdout.strip())
                assert fut_res["status"] == "installed" and fut_res["counts"]["dll_patched"] is False
                assert "pattern_changed" in fut_res["dll_skip_reason"]
                assert (fix_root / "Applications/CAM360/NaNeuCAM10.dll").read_bytes() == b"FUTURE-CHANGED-DLL"
                subprocess.run(
                    [str(py_exe), str(extract_dir / "data/apply_pack.py"), "--restore",
                     "--fusion-root", str(fix_root), "--options-xml", str(opt_xml), "--backup-base", str(bak_base)],
                    capture_output=True, text=True, check=True,
                )

        print(f"[PASS] Packaged {edition} ZIP E2E fixture test passed (install, PreviewPng, UpdateIfChanged, corrupt-backup guard, Force, uninstall, --restore)")


def check_end_user_edge_cases() -> None:
    import stat
    live_root = find_fusion_root()
    zp = ZIP_PATHS["standard"]
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        extract_dir = td_path / "pkg (user '1') تعريب"
        with zipfile.ZipFile(zp, "r") as zf:
            zf.extractall(extract_dir)

        fix_root = _build_fixture(td_path, live_root)
        # Remove StringTable/tr-TR to verify en-US-only Fusion installs still work
        shutil.rmtree(fix_root / "StringTable/tr-TR")
        # Mark target XML read-only
        target_xml = fix_root / "StringTable/en-US/Test10.xml"
        os.chmod(target_xml, stat.S_IREAD)

        # Empty/corrupt options XML should not crash install
        opt_xml = td_path / "NMachineSpecificOptions.xml"
        opt_xml.write_bytes(b"")
        bak_base = td_path / "backups"

        # Simulate default US-English Windows cp1252 + bogus global PYTHONHOME
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "cp1252"
        env.pop("PYTHONUTF8", None)
        env["PYTHONHOME"] = r"C:\NonExistentPythonHome"

        r = subprocess.run(
            [
                "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", str(extract_dir / "data/installer.ps1"),
                "-Silent", "-Mode", "standard",
                "-FusionRoot", str(fix_root),
                "-OptionsXml", str(opt_xml),
                "-BackupBase", str(bak_base),
                "-HomeTab",
            ],
            env=env, capture_output=True, text=True, encoding="utf-8",
        )
        assert r.returncode == 0, f"End-user edge case install failed:\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}"
        res = json.loads(r.stdout.strip().splitlines()[-1])
        assert res["status"] == "installed", res

        # Verify read-only file was updated and can be restored cleanly
        parsed = ET.parse(target_xml)
        by_cn = {lb.attrib["commandName"]: lb.attrib["translation"] for lb in parsed.findall(".//label")}
        assert by_cn["ExtraNew"] == "استعادة الافتراضيات", by_cn

        r_un = subprocess.run(
            [
                "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", str(extract_dir / "data/installer.ps1"),
                "-Uninstall", "-Silent",
                "-FusionRoot", str(fix_root),
                "-OptionsXml", str(opt_xml),
                "-BackupBase", str(bak_base),
            ],
            env=env, capture_output=True, text=True, encoding="utf-8", check=True,
        )
        assert json.loads(r_un.stdout.strip().splitlines()[-1])["status"] == "restored"
        os.chmod(target_xml, stat.S_IWRITE)
    print("[PASS] End-user edge cases passed (cp1252, bogus PYTHONHOME, read-only files, empty options XML, en-US-only, special-char path)")


def check_bidi_and_checksums() -> None:
    from cad_glossary import protect_bidi_ltr_tokens
    sample = "حفظ ملف .f3d عبر Ctrl+S بسرعة"
    protected = protect_bidi_ltr_tokens(sample)
    assert "\u200E.f3d\u200E" in protected and "\u200ECtrl+S\u200E" in protected, repr(protected)
    assert protect_bidi_ltr_tokens("Plain English .f3d Ctrl+S") == "Plain English .f3d Ctrl+S"
    sums_path = WORKSPACE / "dist/SHA256SUMS.txt"
    assert sums_path.exists(), f"Missing {sums_path}"
    sums_txt = sums_path.read_text(encoding="utf-8")
    for zp in ZIP_PATHS.values():
        digest = sha256_bytes(zp.read_bytes())
        assert f"{digest}  {zp.name}" in sums_txt, f"Checksum mismatch for {zp.name}"
    print("[PASS] BiDi LTR token protection and dist/SHA256SUMS.txt verified")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true", help="Run CI-safe checks without requiring local Fusion 360")
    args = ap.parse_args()
    if args.ci:
        check_zip_and_bat_format()
        check_bidi_and_checksums()
        print("\nALL CI VERIFICATION GATES PASSED.")
    else:
        check_live_fusion()
        check_bidi_and_checksums()
        check_zip_and_bat_format()
        check_packaged_zip_e2e()
        check_end_user_edge_cases()
        print("\nALL VERIFICATION GATES PASSED.")
