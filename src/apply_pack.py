"""Standalone offline Arabic pack applier/uninstaller (uses Fusion's bundled Python)."""

import argparse
import hashlib
import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not (HERE / "terminology.py").exists() and (HERE.parent / "terminology.py").exists():
    sys.path.insert(0, str(HERE.parent))

from cad_glossary import protect_bidi_ltr_tokens, validate_specifiers
from home_tab_i18n import find_fcdr_home_tab_bundles, find_home_tab_bundle, patch_home_tab_bytes
from qm_codec import rewrite_qm
from terminology import TerminologyApplier, load_prefs

CAM_NS = "http://www.hsmworks.com/xml/2008/locale"
NEUCAM_HU_PATTERN = b"h\x00u\x00\x00\x00\x00\x00\x00\x00\x00\x00h\x00u\x00-\x00H\x00U\x00"
NEUCAM_EN_PATCH = b"e\x00n\x00\x00\x00\x00\x00\x00\x00\x00\x00e\x00n\x00-\x00U\x00S\x00"


def _atomic_write_bytes(target: Path, data: bytes) -> None:
    tmp = target.with_name(target.name + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, target)
    except PermissionError as exc:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"FILE_LOCKED: الملف قيد الاستخدام من قِبل Fusion 360: {target.name}") from exc
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def _atomic_write_xml(tree: ET.ElementTree, target: Path) -> None:
    tmp = target.with_name(target.name + ".tmp")
    try:
        tree.write(tmp, encoding="utf-8", xml_declaration=True)
        os.replace(tmp, target)
    except PermissionError as exc:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"FILE_LOCKED: الملف قيد الاستخدام من قِبل Fusion 360: {target.name}") from exc
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def hash_key(src: str) -> str:
    return hashlib.sha256(src.encode("utf-8")).hexdigest()[:16]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def find_fusion_root(override: str | None = None) -> Path:
    if override:
        p = Path(override)
        if not (p / "StringTable/tr-TR").exists():
            raise FileNotFoundError(f"Invalid Fusion root: {p}")
        return p
    prod_base = Path(os.environ.get("LOCALAPPDATA", "")) / "Autodesk/webdeploy/production"
    if not prod_base.exists():
        raise FileNotFoundError(f"Autodesk webdeploy directory not found: {prod_base}")
    candidates = [
        d for d in prod_base.iterdir()
        if d.is_dir() and (d / "Fusion360.exe").exists() and (d / "StringTable/tr-TR").exists()
    ]
    if not candidates:
        raise FileNotFoundError(f"Could not locate Fusion 360 under {prod_base}")
    candidates.sort(key=lambda p: (p / "Fusion360.exe").stat().st_mtime, reverse=True)
    return candidates[0]


def get_options_xml(override: str | None = None) -> Path:
    if override:
        return Path(override)
    return Path(os.environ["APPDATA"]) / "Autodesk/Neutron Platform/Options/NMachineSpecificOptions.xml"


def get_backup_base(override: str | None = None) -> Path:
    if override:
        return Path(override)
    return Path(os.environ["LOCALAPPDATA"]) / "Fusion360-Arabic/backups"


def _merge_missing_en_labels(en_dir: Path, tr_tree: ET.ElementTree, filename: str) -> None:
    en_path = en_dir / filename
    if not en_path.exists():
        return
    tr_root = tr_tree.getroot()
    existing = {lb.attrib.get("commandName", "") for lb in tr_root.findall(".//label")}
    for lb in ET.parse(en_path).findall(".//label"):
        cn = lb.attrib.get("commandName", "")
        if cn and cn not in existing:
            tr_root.append(ET.Element("label", {"commandName": cn, "devLabel": lb.attrib.get("devLabel", ""), "translation": ""}))
            existing.add(cn)


def _set_user_language(options_xml: Path, lang_code: str | None) -> str:
    """Set userLanguageOptionId Value (or remove if lang_code is None). Returns prior value."""
    text = options_xml.read_bytes().decode("utf-16")
    opt_root = ET.fromstring(text)
    bs = opt_root.find("BootstrapOptionsGroup")
    if bs is None:
        if lang_code is None:
            return ""
        bs = ET.SubElement(opt_root, "BootstrapOptionsGroup", {"SchemaVersion": "2"})
    el = bs.find("userLanguageOptionId")
    prev = el.attrib.get("Value", "") if el is not None else ""
    if lang_code is None:
        if el is not None:
            bs.remove(el)
    else:
        if el is None:
            el = ET.SubElement(bs, "userLanguageOptionId")
            el.set("UserName", "User language")
        el.set("Value", lang_code)
    out = '<?xml version="1.0" encoding="UTF-16" standalone="no" ?>\n' + ET.tostring(opt_root, encoding="unicode")
    _atomic_write_bytes(options_xml, out.encode("utf-16"))
    return prev


def _preflight_disk_and_perms(root: Path, backup_base: Path, bak_dir: Path) -> None:
    """Verify write permissions and free disk space before creating backups or patching."""
    try:
        backup_base.mkdir(parents=True, exist_ok=True)
        probe_bak = backup_base / ".write_probe.tmp"
        probe_bak.write_bytes(b"ok")
        probe_bak.unlink(missing_ok=True)
    except PermissionError as exc:
        raise RuntimeError(f"WRITE_PERMISSION_DENIED: لا توجد صلاحية للكتابة في مجلد النسخ الاحتياطي: {backup_base}") from exc

    try:
        probe_root = (root / "StringTable") if (root / "StringTable").exists() else root
        probe_file = probe_root / ".write_probe.tmp"
        probe_file.write_bytes(b"ok")
        probe_file.unlink(missing_ok=True)
    except PermissionError as exc:
        raise RuntimeError(f"WRITE_PERMISSION_DENIED: لا توجد صلاحية للكتابة في مجلد Fusion 360: {root}") from exc

    min_bytes = 30 * 1024 * 1024 if (bak_dir / "manifest.json").exists() else 150 * 1024 * 1024
    free_bytes = shutil.disk_usage(backup_base).free
    if free_bytes < min_bytes:
        free_mb = free_bytes // (1024 * 1024)
        need_mb = min_bytes // (1024 * 1024)
        raise RuntimeError(f"LOW_DISK_SPACE: المساحة الحرة غير كافية ({free_mb} MB متاح، المطلوب {need_mb} MB على الأقل).")


def install_pack(
    fusion_root: str | None = None,
    options_xml_path: str | None = None,
    backup_base_path: str | None = None,
    rtl: bool = False,
    force: bool = False,
    update_if_changed: bool = False,
    mode: str = "standard",
    prefs_path: str | None = None,
    home_tab: bool = False,
    splash: bool = False,
) -> dict:
    if mode not in ("standard", "pro"):
        raise ValueError(f"Unsupported mode: {mode}")
    locale = "en-US"
    short_code = "en"
    prefs = load_prefs(prefs_path)
    applier = TerminologyApplier(prefs)
    prefs_hash = hashlib.sha256(json.dumps(prefs, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    root = find_fusion_root(fusion_root)
    options_xml = get_options_xml(options_xml_path)
    backup_base = get_backup_base(backup_base_path)
    bak_dir = backup_base / root.name
    manifest_path = bak_dir / "manifest.json"
    _preflight_disk_and_perms(root, backup_base, bak_dir)

    exe_path = root / "Fusion360.exe"
    exe_sha = sha256_file(exe_path) if exe_path.exists() else ""

    if manifest_path.exists():
        try:
            old_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            if not force:
                raise RuntimeError(f"BACKUP_CORRUPT: Manifest unreadable ({exc}). Use --force to overwrite.") from exc
            old_manifest = None
        if (
            update_if_changed
            and old_manifest
            and old_manifest.get("exe_sha256") == exe_sha
            and old_manifest.get("mode") == mode
            and old_manifest.get("prefs_sha256", "") == prefs_hash
            and bool(old_manifest.get("rtl", False)) == bool(rtl)
            and bool(old_manifest.get("home_tab", False)) == bool(home_tab)
            and bool(old_manifest.get("splash", False)) == bool(splash)
        ):
            # Verify modified files are still intact
            intact = all(
                (root / rel).exists() and sha256_file(root / rel) == info["installed_sha256"]
                for rel, info in old_manifest.get("files", {}).items()
            )
            if intact:
                return {"status": "up_to_date", "fusion_root": str(root), "mode": mode}
        # If switching modes while already installed, restore prior mode cleanly first!
        if old_manifest and old_manifest.get("mode", "standard") != mode:
            uninstall_pack(fusion_root=fusion_root, options_xml_path=options_xml_path, backup_base_path=backup_base_path)
    elif bak_dir.exists() and any(bak_dir.rglob("*")) and not force:
        raise RuntimeError("BACKUP_CORRUPT: Backup folder exists without manifest.json. Use --force to overwrite.")

    dict_path = HERE / "translations_ar.json"
    if not dict_path.exists():
        alt_dict = HERE.parent / "translations/translations_ar_hashed.json"
        if alt_dict.exists():
            dict_path = alt_dict
    if not dict_path.exists():
        raise FileNotFoundError(f"Missing translation dictionary: {dict_path}")
    tr_map: dict[str, str] = json.loads(dict_path.read_text(encoding="utf-8"))

    bak_dir.mkdir(parents=True, exist_ok=True)
    opt_bak = backup_base / "NMachineSpecificOptions.xml"
    if not opt_bak.exists() and options_xml.exists():
        shutil.copy2(options_xml, opt_bak)

    prev_lang = ""
    opt_source = opt_bak if opt_bak.exists() else options_xml
    if opt_source.exists():
        text = opt_source.read_bytes().decode("utf-16")
        bs = ET.fromstring(text).find("BootstrapOptionsGroup")
        if bs is not None and bs.find("userLanguageOptionId") is not None:
            prev_lang = bs.find("userLanguageOptionId").attrib.get("Value", "")

    manifest_files: dict[str, dict[str, str]] = {}
    created_files: list[str] = []

    def prepare_target(target: Path, created_only: bool = False) -> Path:
        rel = target.relative_to(root).as_posix()
        bak = bak_dir / rel
        if created_only:
            if bak.exists():
                bak.unlink()
            if rel not in created_files:
                created_files.append(rel)
            return target
        if not bak.exists() and target.exists():
            bak.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, bak)
        if rel not in manifest_files and bak.exists():
            manifest_files[rel] = {"orig_sha256": sha256_file(bak)}
        elif not target.exists() and rel not in created_files:
            created_files.append(rel)
        return bak if bak.exists() else target

    def finalize_target(target: Path) -> None:
        rel = target.relative_to(root).as_posix()
        if rel in manifest_files and target.exists():
            manifest_files[rel]["installed_sha256"] = sha256_file(target)

    def lookup(src: str) -> str:
        ar = tr_map.get(hash_key(src)) or tr_map.get(src)
        if not ar:
            return src
        if not validate_specifiers(src, ar):
            return src
        return protect_bidi_ltr_tokens(applier.apply(src, ar))

    counts = {"xml_labels": 0, "cam_messages": 0, "qm_entries": 0, "walkthrough": 0, "home_tab": 0, "splash": 0, "dll_patched": False}
    dll_skip_reason = ""

    # Pre-flight NaNeuCAM10.dll compatibility check before touching any Fusion files
    if mode == "pro":
        neucam_probe = root / "Applications/CAM360/NaNeuCAM10.dll"
        if neucam_probe.exists():
            bak_dll = bak_dir / "Applications/CAM360/NaNeuCAM10.dll"
            probe_bytes = (bak_dll if bak_dll.exists() else neucam_probe).read_bytes()
            hits = probe_bytes.count(NEUCAM_HU_PATTERN)
            if hits != 1 and NEUCAM_EN_PATCH not in probe_bytes:
                dll_skip_reason = f"pattern_changed_hits_{hits}"

    # 1. StringTable/<locale>/*.xml
    st_target = root / f"StringTable/{locale}"
    st_en = root / "StringTable/en-US"
    for xml_path in sorted(st_target.glob("*.xml")):
        src_path = prepare_target(xml_path)
        tree = ET.parse(src_path)
        for lb in tree.findall(".//label"):
            cn = lb.attrib.get("commandName", "")
            dl = lb.attrib.get("devLabel", "")
            if not dl:
                continue
            if xml_path.name == "NsBaseCore10.xml":
                if cn == "UserLanguageValueEnglish":
                    lb.set("translation", "العربية (Arabic)")
                    counts["xml_labels"] += 1
                    continue
                elif cn == "UserLanguageValueTurkish":
                    lb.set("translation", "Turkish")
                    counts["xml_labels"] += 1
                    continue
            lb.set("translation", lookup(dl))
            counts["xml_labels"] += 1
        _atomic_write_xml(tree, xml_path)
        finalize_target(xml_path)

        for mirror_dir in [
            root / f"Fusion/Build/Common/Tools/Localization/StringTable/{locale}",
            root / f"FusionDoc/Build/Common/Tools/Localization/StringTable/{locale}",
        ]:
            mirror = mirror_dir / xml_path.name
            if mirror.exists():
                prepare_target(mirror)
                _atomic_write_bytes(mirror, xml_path.read_bytes())
                finalize_target(mirror)

    # 2. CAM360 translations & NaNeuCAM10.dll (for pro mode)
    if mode == "pro":
        neucam = root / "Applications/CAM360/NaNeuCAM10.dll"
        if neucam.exists() and not dll_skip_reason:
            src_dll = prepare_target(neucam)
            dll_bytes = src_dll.read_bytes()
            cur_dll = neucam.read_bytes()
            if NEUCAM_HU_PATTERN not in cur_dll and NEUCAM_EN_PATCH in cur_dll:
                finalize_target(neucam)
                counts["dll_patched"] = True
            elif dll_bytes.count(NEUCAM_HU_PATTERN) == 1:
                _atomic_write_bytes(neucam, dll_bytes.replace(NEUCAM_HU_PATTERN, NEUCAM_EN_PATCH, 1))
                finalize_target(neucam)
                counts["dll_patched"] = True

        cam_src = root / "Applications/CAM360/Data/Translations/turkish_tr.xml"
        # Use backup of turkish_tr.xml if present, or german_de.xml as clean template
        bak_tr_cam = bak_dir / "Applications/CAM360/Data/Translations/turkish_tr.xml"
        cam_tpl = bak_tr_cam if bak_tr_cam.exists() else (root / "Applications/CAM360/Data/Translations/german_de.xml")
        if not cam_tpl.exists():
            cam_tpl = cam_src
        cam_en = root / "Applications/CAM360/Data/Translations/english_en.xml"
        if cam_tpl.exists():
            prepare_target(cam_en, created_only=True)
            ET.register_namespace("", CAM_NS)
            tree = ET.parse(cam_tpl)
            desc = tree.find(f".//{{{CAM_NS}}}description")
            ctry = tree.find(f".//{{{CAM_NS}}}country")
            if desc is not None:
                desc.text = "English"
            if ctry is not None:
                ctry.text = "en"
            for msg in tree.findall(f".//{{{CAM_NS}}}message"):
                name = msg.attrib.get("name", "")
                if name:
                    msg.text = lookup(name)
                    counts["cam_messages"] += 1
            _atomic_write_xml(tree, cam_en)
            finalize_target(cam_en)

        ff_en = root / "Applications/CAM360/Data/Translations/featureflags.en.xml"
        if ff_en.exists():
            src_ff = prepare_target(ff_en)
            ET.register_namespace("", CAM_NS)
            ff_tree = ET.parse(src_ff)
            for msg in ff_tree.findall(f".//{{{CAM_NS}}}message"):
                key = msg.attrib.get("name", "")
                if key.endswith("-contextid"):
                    continue
                if msg.text:
                    msg.text = lookup(msg.text)
                    counts["cam_messages"] += 1
            _atomic_write_xml(ff_tree, ff_en)
            finalize_target(ff_en)

        cam_tr2 = root / "Applications/CAM360/translations/english_en.xml"
        if cam_tr2.exists():
            src_tr2 = prepare_target(cam_tr2)
            ET.register_namespace("", CAM_NS)
            t2 = ET.parse(src_tr2)
            for msg in t2.findall(f".//{{{CAM_NS}}}message"):
                name = msg.attrib.get("name", "")
                if name:
                    msg.text = lookup(name)
                    counts["cam_messages"] += 1
            _atomic_write_xml(t2, cam_tr2)
            finalize_target(cam_tr2)
    else:
        cam_tr = root / "Applications/CAM360/Data/Translations/turkish_tr.xml"
        if cam_tr.exists():
            src_path = prepare_target(cam_tr)
            ET.register_namespace("", CAM_NS)
            tree = ET.parse(src_path)
            for msg in tree.findall(f".//{{{CAM_NS}}}message"):
                name = msg.attrib.get("name", "")
                if name:
                    msg.text = lookup(name)
                    counts["cam_messages"] += 1
            _atomic_write_xml(tree, cam_tr)
            finalize_target(cam_tr)

        ff_en = root / "Applications/CAM360/Data/Translations/featureflags.en.xml"
        ff_tr = root / "Applications/CAM360/Data/Translations/featureflags.tr.xml"
        if ff_en.exists() and ff_tr.exists():
            src_path = prepare_target(ff_tr)
            en_map = {
                m.attrib.get("name", ""): (m.text or "")
                for m in ET.parse(ff_en).findall(f".//{{{CAM_NS}}}message")
            }
            ET.register_namespace("", CAM_NS)
            tr_tree = ET.parse(src_path)
            for msg in tr_tree.findall(f".//{{{CAM_NS}}}message"):
                key = msg.attrib.get("name", "")
                if key.endswith("-contextid"):
                    continue
                en_txt = en_map.get(key)
                if en_txt:
                    msg.text = lookup(en_txt)
                    counts["cam_messages"] += 1
            _atomic_write_xml(tr_tree, ff_tr)
            finalize_target(ff_tr)

        cam_tr2 = root / "Applications/CAM360/translations/turkish_tr.xml"
        if cam_tr2.exists():
            src_tr2 = prepare_target(cam_tr2)
            ET.register_namespace("", CAM_NS)
            t2 = ET.parse(src_tr2)
            for msg in t2.findall(f".//{{{CAM_NS}}}message"):
                name = msg.attrib.get("name", "")
                if name:
                    msg.text = lookup(name)
                    counts["cam_messages"] += 1
            _atomic_write_xml(t2, cam_tr2)
            finalize_target(cam_tr2)

    # 3. FusionDocAcad StringTable/<locale>/*.xml
    fd_target = root / f"FusionDocStream/Autodesk/FusionDocAcad/StringTable/{locale}"
    fd_en = root / "FusionDocStream/Autodesk/FusionDocAcad/StringTable/en-US"
    if fd_target.exists():
        for xml_path in sorted(fd_target.glob("*.xml")):
            src_path = prepare_target(xml_path)
            tree = ET.parse(src_path)
            for lb in tree.findall(".//label"):
                dl = lb.attrib.get("devLabel", "")
                if not dl:
                    continue
                lb.set("translation", lookup(dl))
                counts["xml_labels"] += 1
            _atomic_write_xml(tree, xml_path)
            finalize_target(xml_path)

    # 4. .qm files (use untouched de-DE templates when building en-US stubs in pro mode)
    qm_pairs = [
        (f"{locale}/AdCoreUnitsUI.qm", "de-DE/AdCoreUnitsUI.qm"),
        (f"{locale}/AdMaterialUI.qm", "de-DE/AdMaterialUI.qm"),
        (f"{locale}/AdUICore.qm", "de-DE/AdUICore.qm"),
        (f"{locale}/ContentServiceUIImp.qm", "de-DE/ContentServiceUIImp.qm"),
        (f"Applications/Electron/LibEagle/bin/eagle_{short_code}.qm", "Applications/Electron/LibEagle/bin/eagle_de.qm"),
    ]
    for dst_rel, tpl_rel in qm_pairs:
        qp = root / dst_rel
        tpl = root / tpl_rel
        if qp.exists():
            src_qp = prepare_target(qp)
            template_qp = tpl if tpl.exists() else src_qp
            counts["qm_entries"] += rewrite_qm(
                template_qp, qp, lambda _c, src, old: lookup(src) if src else old
            )
            finalize_target(qp)

    # 5. Walkthrough resources.json
    wp_en = root / "Neutron/UI/Base/Resources/Walkthrough/Configs/Strings/en-US/resources.json"
    wp_dst = root / f"Neutron/UI/Base/Resources/Walkthrough/Configs/Strings/{locale}/resources.json"
    if wp_en.exists() and wp_dst.exists():
        src_wp = prepare_target(wp_dst)
        en_data = json.loads(src_wp.read_text(encoding="utf-8"))
        ar_data = {k: (lookup(v) if isinstance(v, str) else v) for k, v in en_data.items()}
        _atomic_write_bytes(wp_dst, json.dumps(ar_data, ensure_ascii=False, indent=4).encode("utf-8"))
        counts["walkthrough"] = len(ar_data)
        finalize_target(wp_dst)

    # 6. qtbase_ar.qm -> qtbase_<short>.qm
    qt_ar = root / "translations/qtbase_ar.qm"
    qt_dst = root / f"translations/qtbase_{short_code}.qm"
    if qt_ar.exists() and qt_dst.exists():
        prepare_target(qt_dst)
        if rtl:
            shutil.copy2(qt_ar, qt_dst)
        else:
            rewrite_qm(
                qt_ar,
                qt_dst,
                lambda ctx, src, old: ("LTR" if (ctx == "QGuiApplication" and src == "QT_LAYOUT_DIRECTION") else old),
            )
        finalize_target(qt_dst)

    if options_xml.exists():
        _set_user_language(options_xml, locale)

    # 7. Optional Home Tab JS locale JSON patching (Standard: tr, Pro: en)
    # Patches both the local fallback (FusionCDEHostApps) and live FCDR cache (%APPDATA%/Autodesk/Neutron Platform/fcdr)
    fcdr_files: dict[str, dict[str, str]] = {}
    if home_tab:
        target_loc = "en"
        ht_js = find_home_tab_bundle(root)
        if ht_js is not None:
            src_ht = prepare_target(ht_js)
            patched_ht, ht_cnt = patch_home_tab_bytes(src_ht.read_bytes(), target_locale=target_loc)
            if ht_cnt > 0:
                _atomic_write_bytes(ht_js, patched_ht)
                finalize_target(ht_js)
                counts["home_tab"] = ht_cnt

        appdata_dir = os.environ.get("APPDATA", "")
        fcdr_base = Path(appdata_dir) / "Autodesk/Neutron Platform/fcdr" if appdata_dir else None
        for fcdr_js in find_fcdr_home_tab_bundles(fcdr_base):
            rel_f = fcdr_js.relative_to(fcdr_base).as_posix()
            bak_f = bak_dir / "_fcdr" / rel_f
            if not bak_f.exists():
                bak_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(fcdr_js, bak_f)
            fcdr_files[rel_f] = {"orig_sha256": sha256_file(bak_f)}
            patched_f, f_cnt = patch_home_tab_bytes(bak_f.read_bytes(), target_locale=target_loc)
            if f_cnt > 0:
                _atomic_write_bytes(fcdr_js, patched_f)
                fcdr_files[rel_f]["installed_sha256"] = sha256_file(fcdr_js)
                counts["home_tab"] = max(counts["home_tab"], f_cnt)

    # 8. Optional local-only Arabic splash overlay (zero Autodesk images stored in repo)
    if splash:
        splash_ps1 = HERE / "splash_overlay.ps1"
        if splash_ps1.exists():
            import subprocess
            import tempfile
            splash_candidates = [
                root / "Fusion/Applications/Fusion360Application/Resources/forgesplash.png",
                root / "Fusion/Applications/Fusion360Application/Resources/forgesplash@2x.png",
                root / "Applications/Fusion/Fusion360App/forgesplash@2x.png",
            ]
            targets = []
            for sp in splash_candidates:
                if sp.exists():
                    src_sp = prepare_target(sp)
                    targets.append({"src": str(src_sp), "dst": str(sp)})
            if targets:
                with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
                    json.dump(targets, tf, ensure_ascii=False)
                    tf_path = tf.name
                try:
                    subprocess.run(
                        ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass",
                         "-File", str(splash_ps1), "-TargetsJson", tf_path],
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    for item in targets:
                        finalize_target(Path(item["dst"]))
                    counts["splash"] = len(targets)
                finally:
                    Path(tf_path).unlink(missing_ok=True)

    manifest = {
        "installed_at": datetime.now(timezone.utc).isoformat(),
        "fusion_root": str(root),
        "build_hash": root.name,
        "exe_sha256": exe_sha,
        "mode": mode,
        "locale": locale,
        "rtl": rtl,
        "home_tab": home_tab,
        "splash": splash,
        "prefs_sha256": prefs_hash,
        "custom_terms_count": len(prefs),
        "dll_skip_reason": dll_skip_reason,
        "prev_user_language": prev_lang,
        "counts": counts,
        "files": manifest_files,
        "fcdr_files": fcdr_files,
        "created_files": created_files,
    }
    _atomic_write_bytes(manifest_path, json.dumps(manifest, indent=2).encode("utf-8"))
    return {"status": "installed", **manifest}


def uninstall_pack(
    fusion_root: str | None = None,
    options_xml_path: str | None = None,
    backup_base_path: str | None = None,
) -> dict:
    root = find_fusion_root(fusion_root)
    options_xml = get_options_xml(options_xml_path)
    backup_base = get_backup_base(backup_base_path)
    bak_dir = backup_base / root.name
    manifest_path = bak_dir / "manifest.json"
    _preflight_disk_and_perms(root, backup_base, bak_dir)

    restored = 0
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for rel in manifest.get("files", {}):
            bak = bak_dir / rel
            dst = root / rel
            if bak.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(bak, dst)
                restored += 1
        appdata_dir = os.environ.get("APPDATA", "")
        if appdata_dir:
            fcdr_base = Path(appdata_dir) / "Autodesk/Neutron Platform/fcdr"
            for rel_f in manifest.get("fcdr_files", {}):
                bak_f = bak_dir / "_fcdr" / rel_f
                dst_f = fcdr_base / rel_f
                if bak_f.exists() and dst_f.parent.exists():
                    shutil.copy2(bak_f, dst_f)
                    restored += 1
        for rel in manifest.get("created_files", []):
            created = root / rel
            if created.exists():
                created.unlink()
        prev_lang = manifest.get("prev_user_language", "")
        if options_xml.exists():
            _set_user_language(options_xml, prev_lang or None)
        shutil.rmtree(bak_dir, ignore_errors=True)
    elif bak_dir.exists():
        # Legacy backup cleanup without manifest
        for bak in bak_dir.rglob("*"):
            if bak.is_file():
                rel = bak.relative_to(bak_dir)
                dst = root / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(bak, dst)
                restored += 1
        shutil.rmtree(bak_dir, ignore_errors=True)

    opt_bak = backup_base / "NMachineSpecificOptions.xml"
    if opt_bak.exists() and not any(backup_base.glob("*/manifest.json")):
        if options_xml.exists() and restored == 0:
            shutil.copy2(opt_bak, options_xml)
        opt_bak.unlink(missing_ok=True)

    return {"status": "restored", "restored_files": restored, "fusion_root": str(root)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("action", nargs="?", choices=["install", "uninstall", "restore", "status"])
    p.add_argument("--restore", action="store_true", help="Alias for uninstall/restore action")
    p.add_argument("--fusion-root", default=None)
    p.add_argument("--options-xml", default=None)
    p.add_argument("--backup-base", default=None)
    p.add_argument("--rtl", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--update-if-changed", action="store_true")
    p.add_argument("--mode", choices=["standard", "pro"], default="standard")
    p.add_argument("--prefs-json", default=None)
    p.add_argument("--home-tab", action="store_true")
    p.add_argument("--splash", action="store_true")
    args = p.parse_args()

    action = "uninstall" if args.restore else args.action
    if action is None:
        p.error("the following arguments are required: action (or --restore)")

    if action == "install":
        res = install_pack(
            fusion_root=args.fusion_root,
            options_xml_path=args.options_xml,
            backup_base_path=args.backup_base,
            rtl=args.rtl,
            force=args.force,
            update_if_changed=args.update_if_changed,
            mode=args.mode,
            prefs_path=args.prefs_json,
            home_tab=args.home_tab,
            splash=args.splash,
        )
        print(json.dumps(res, ensure_ascii=False))
    elif action in ("uninstall", "restore"):
        res = uninstall_pack(
            fusion_root=args.fusion_root,
            options_xml_path=args.options_xml,
            backup_base_path=args.backup_base,
        )
        print(json.dumps(res, ensure_ascii=False))
    elif action == "status":
        root = find_fusion_root(args.fusion_root)
        backup_base = get_backup_base(args.backup_base)
        manifest_path = backup_base / root.name / "manifest.json"
        print(json.dumps({
            "fusion_root": str(root),
            "installed": manifest_path.exists(),
            "manifest": json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else None,
        }, ensure_ascii=False))


if __name__ == "__main__":
    main()
