"""Extract, translate (GPU NMT + CAD glossary), and cache Fusion 360 Arabic strings."""

import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from cad_glossary import (
    _HTML_TAG_RE,
    lookup_glossary,
    mask_placeholders,
    postprocess_arabic_cad,
    should_skip_translation,
    strip_mnemonics,
    unmask_placeholders,
    validate_specifiers,
)
from qm_codec import extract_sources

WORKSPACE = Path(__file__).resolve().parent.parent
CACHE_PATH = WORKSPACE / "translations_cache_ar.json"


def find_fusion_root() -> Path:
    prod_base = Path(os.environ["LOCALAPPDATA"]) / "Autodesk/webdeploy/production"
    candidates = []
    for d in prod_base.iterdir():
        if d.is_dir() and (d / "Fusion360.exe").exists() and (d / "StringTable/tr-TR").exists():
            candidates.append(d)
    if not candidates:
        raise FileNotFoundError(f"Could not find Fusion 360 production directory under {prod_base}")
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0]


def _orig_file(root: Path, rel: str) -> Path:
    bak = Path(os.environ.get("LOCALAPPDATA", "")) / "Fusion360-Arabic/backups" / root.name / rel
    return bak if bak.exists() else (root / rel)


def collect_all_sources(root: Path) -> dict[str, str | None]:
    """Return {english_text: tr_hint_or_None} for every translatable string in Fusion 360."""
    sources: dict[str, str | None] = {}

    def add(src: str, hint: str | None = None) -> None:
        if not src:
            return
        if src not in sources:
            sources[src] = hint

    # 1. StringTable/tr-TR/*.xml (+ any new labels from en-US)
    st_tr = root / "StringTable/tr-TR"
    for p in sorted(st_tr.glob("*.xml")):
        tree = ET.parse(_orig_file(root, f"StringTable/tr-TR/{p.name}"))
        for lb in tree.findall(".//label"):
            dl = lb.attrib.get("devLabel", "")
            tr = lb.attrib.get("translation", "")
            if dl:
                add(dl, tr)
    st_en = root / "StringTable/en-US"
    if st_en.exists():
        for p in sorted(st_en.glob("*.xml")):
            for lb in ET.parse(p).findall(".//label"):
                dl = lb.attrib.get("devLabel", "")
                if dl:
                    add(dl, None)

    # 2. CAM360 turkish_tr.xml + german_de.xml (Pro mode template uses german_de.xml)
    for rel_cam in [
        "Applications/CAM360/Data/Translations/turkish_tr.xml",
        "Applications/CAM360/Data/Translations/german_de.xml",
    ]:
        cam_p = _orig_file(root, rel_cam)
        if cam_p.exists():
            tree = ET.parse(cam_p)
            for msg in tree.findall(".//{http://www.hsmworks.com/xml/2008/locale}message"):
                name = msg.attrib.get("name", "")
                if name:
                    add(name, msg.text or "")

    # 3. CAM360 featureflags.en.xml
    ff_en = _orig_file(root, "Applications/CAM360/Data/Translations/featureflags.en.xml")
    if ff_en.exists():
        tree = ET.parse(ff_en)
        for msg in tree.findall(".//{http://www.hsmworks.com/xml/2008/locale}message"):
            key = msg.attrib.get("name", "")
            if key.endswith("-contextid"):
                continue
            if msg.text:
                add(msg.text)

    # 4. FusionDocAcad StringTable/tr-TR/*.xml (+ en-US)
    fd_tr = root / "FusionDocStream/Autodesk/FusionDocAcad/StringTable/tr-TR"
    if fd_tr.exists():
        for p in sorted(fd_tr.glob("*.xml")):
            tree = ET.parse(_orig_file(root, f"FusionDocStream/Autodesk/FusionDocAcad/StringTable/tr-TR/{p.name}"))
            for lb in tree.findall(".//label"):
                dl = lb.attrib.get("devLabel", "")
                tr = lb.attrib.get("translation", "")
                if dl:
                    add(dl, tr)
    fd_en = root / "FusionDocStream/Autodesk/FusionDocAcad/StringTable/en-US"
    if fd_en.exists():
        for p in sorted(fd_en.glob("*.xml")):
            for lb in ET.parse(p).findall(".//label"):
                dl = lb.attrib.get("devLabel", "")
                if dl:
                    add(dl, None)

    # 5. .qm files (AdCoreUnitsUI, AdMaterialUI, AdUICore, ContentServiceUIImp, eagle)
    qm_rels = [
        "tr-TR/AdCoreUnitsUI.qm",
        "tr-TR/AdMaterialUI.qm",
        "tr-TR/AdUICore.qm",
        "tr-TR/ContentServiceUIImp.qm",
        "Applications/Electron/LibEagle/bin/eagle_tr.qm",
        "Applications/Electron/LibEagle/bin/eagle_de.qm",
    ]
    for rel in qm_rels:
        qp = _orig_file(root, rel)
        if qp.exists():
            for _ctx, src, tr in extract_sources(qp):
                if src:
                    add(src, tr)

    # 6. Walkthrough resources.json (English source)
    wp = _orig_file(root, "Neutron/UI/Base/Resources/Walkthrough/Configs/Strings/en-US/resources.json")
    if wp.exists():
        data = json.loads(wp.read_text(encoding="utf-8"))
        for v in data.values():
            if isinstance(v, str) and v:
                add(v)

    return sources


def extract_plain_segments(text: str) -> list[tuple[str, bool, dict[str, str]]]:
    """Split text into [(segment_or_tag, is_tag, placeholder_map), ...]."""
    parts = _HTML_TAG_RE.split(text)
    out = []
    for part in parts:
        if not part:
            continue
        if _HTML_TAG_RE.fullmatch(part):
            out.append((part, True, {}))
        else:
            cleaned = strip_mnemonics(part)
            masked, ph_map = mask_placeholders(cleaned)
            out.append((masked, False, ph_map))
    return out


def translate_segments_gpu(segments: list[str], cache: dict[str, str], batch_size: int = 96) -> None:
    """Translate uncached plain-text segments on CUDA GPU using opus-mt-tc-big-en-ar."""
    pending = [s for s in segments if s not in cache]
    if not pending:
        print("All plain-text segments already cached!")
        return

    print(f"Translating {len(pending)} unique plain segments on GPU (cached={len(cache)})...")
    sys.modules["torchvision"] = None
    import torch
    from transformers import AutoTokenizer, MarianMTModel

    model_name = "Helsinki-NLP/opus-mt-tc-big-en-ar"
    tok = AutoTokenizer.from_pretrained(model_name)
    model = MarianMTModel.from_pretrained(model_name, dtype=torch.float16).cuda().eval()

    # Sort by length to minimize padding waste
    pending.sort(key=len)
    t0 = time.time()
    done = 0

    for i in range(0, len(pending), batch_size):
        batch = pending[i : i + batch_size]
        inputs = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=256).to("cuda")
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=256, num_beams=1)
        preds = tok.batch_decode(out, skip_special_tokens=True)
        for src, dst in zip(batch, preds):
            cache[src] = postprocess_arabic_cad(dst.strip(), src)
        done += len(batch)
        if done % (batch_size * 25) == 0 or done == len(pending):
            elapsed = time.time() - t0
            rate = done / max(elapsed, 0.01)
            eta = (len(pending) - done) / max(rate, 0.01)
            print(f"  [{done}/{len(pending)}] {rate:.1f} seg/s | elapsed {elapsed:.1f}s | ETA {eta:.1f}s")
            CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")

    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    print(f"Finished GPU translation in {time.time() - t0:.1f}s")


def resolve_translation(
    src: str,
    tr_hint: str | None,
    seg_cache: dict[str, str],
) -> str:
    """Resolve full Arabic string for `src`, enforcing glossary & specifier integrity."""
    gloss = lookup_glossary(src)
    if gloss is not None:
        return gloss

    if should_skip_translation(src, tr_hint):
        return src

    # Check if single plain segment matches glossary after stripping mnemonics
    stripped = strip_mnemonics(src).strip()
    gloss2 = lookup_glossary(stripped)
    if gloss2 is not None:
        return gloss2

    parts = extract_plain_segments(src)
    rebuilt = []
    for seg, is_tag, ph_map in parts:
        if is_tag:
            rebuilt.append(seg)
            continue
        if not seg.strip() or not re.search(r"[A-Za-z]{2,}", re.sub(r"\b\d{5,}\b", "", seg)):
            restored = unmask_placeholders(seg, ph_map)
            rebuilt.append(restored if restored is not None else seg)
            continue
        tr_seg = seg_cache.get(seg)
        if not tr_seg:
            return src
        tr_seg = postprocess_arabic_cad(tr_seg, src)
        restored = unmask_placeholders(tr_seg, ph_map)
        if restored is None:
            # Placeholder lost during NMT -> safely fall back to source segment
            restored = unmask_placeholders(seg, ph_map)
            if restored is None:
                return src
        if len(parts) > 1 and not restored.startswith(" ") and not restored.startswith("\n"):
            restored = " " + restored
        if len(parts) > 1 and not restored.endswith(" ") and not restored.endswith("\n"):
            restored = restored + " "
        rebuilt.append(restored)

    final = "".join(rebuilt)
    # Preserve leading/trailing whitespace if original had it (important for CAM360 fragments like " matching hole found")
    lead = len(src) - len(src.lstrip(" "))
    trail = len(src) - len(src.rstrip(" "))
    if lead and not final.startswith(" "):
        final = (" " * lead) + final
    if trail and not final.endswith(" "):
        final = final + (" " * trail)

    if not validate_specifiers(src, final):
        return src
    return final


def build_cache(root: Path | None = None) -> tuple[dict[str, str | None], dict[str, str]]:
    if root is None:
        root = find_fusion_root()
    print(f"Fusion 360 root: {root}")
    sources = collect_all_sources(root)
    print(f"Collected {len(sources)} unique source strings.")

    seg_cache: dict[str, str] = {}
    if CACHE_PATH.exists():
        seg_cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        print(f"Loaded {len(seg_cache)} cached segments from {CACHE_PATH.name}")

    # Collect unique plain-text segments needing NMT
    needed_segs: set[str] = set()
    for src, hint in sources.items():
        if lookup_glossary(src) is not None or lookup_glossary(strip_mnemonics(src).strip()) is not None:
            continue
        if should_skip_translation(src, hint):
            continue
        for seg, is_tag, _ in extract_plain_segments(src):
            if is_tag:
                continue
            if not seg.strip() or not re.search(r"[A-Za-z]{2,}", re.sub(r"\b\d{5,}\b", "", seg)):
                continue
            if seg not in seg_cache:
                needed_segs.add(seg)

    print(f"Unique plain segments needing NMT: {len(needed_segs)}")
    if needed_segs:
        translate_segments_gpu(sorted(needed_segs), seg_cache)

    return sources, seg_cache


if __name__ == "__main__":
    build_cache()
