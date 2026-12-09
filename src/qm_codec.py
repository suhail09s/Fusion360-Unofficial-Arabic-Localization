"""Binary parser and rewriter for Qt compiled translation (.qm) files."""

import struct
from pathlib import Path
from typing import Callable

QM_MAGIC = b"\x3c\xb8\x64\x18\xca\xef\x9c\x95\xcd\x21\x1c\xbf\x60\xa1\xbd\xdd"

TAG_END = 1
TAG_SOURCE_TEXT16 = 2
TAG_TRANSLATION = 3
TAG_CONTEXT16 = 4
TAG_OBSOLETE1 = 5
TAG_SOURCE_TEXT = 6
TAG_CONTEXT = 7
TAG_COMMENT = 8
TAG_OBSOLETE2 = 9


def _parse_sections(data: bytes) -> list[tuple[int, bytes]]:
    if not data.startswith(QM_MAGIC):
        raise ValueError("Invalid .qm magic header")
    pos = len(QM_MAGIC)
    sections = []
    while pos + 5 <= len(data):
        tag = data[pos]
        slen = struct.unpack(">I", data[pos + 1 : pos + 5])[0]
        pos += 5
        sections.append((tag, data[pos : pos + slen]))
        pos += slen
    return sections


def _parse_messages(msg_bytes: bytes) -> list[tuple[int, list[tuple[int, bytes]]]]:
    """Return list of (start_offset, [(subtag, payload_bytes), ...]) for section 0x69."""
    i = 0
    records = []
    while i < len(msg_bytes):
        start_off = i
        fields = []
        while i < len(msg_bytes):
            t = msg_bytes[i]
            i += 1
            if t == TAG_END:
                fields.append((TAG_END, b""))
                break
            elif t in (
                TAG_SOURCE_TEXT16,
                TAG_TRANSLATION,
                TAG_CONTEXT16,
                TAG_SOURCE_TEXT,
                TAG_CONTEXT,
                TAG_COMMENT,
            ):
                length = struct.unpack(">I", msg_bytes[i : i + 4])[0]
                if length == 0xFFFFFFFF:
                    payload = None
                    i += 4
                else:
                    payload = msg_bytes[i + 4 : i + 4 + length]
                    i += 4 + length
                fields.append((t, payload))
            elif t in (TAG_OBSOLETE1, TAG_OBSOLETE2):
                payload = msg_bytes[i : i + 4]
                i += 4
                fields.append((t, payload))
            else:
                raise ValueError(f"Unknown .qm message subtag {t:#x} at offset {i - 1}")
        records.append((start_off, fields))
    return records


def extract_sources(qm_path: Path) -> list[tuple[str, str, str]]:
    """Return list of (context, source, current_translation) from a .qm file."""
    data = qm_path.read_bytes()
    sections = dict(_parse_sections(data))
    if 0x69 not in sections:
        return []
    out = []
    for _, fields in _parse_messages(sections[0x69]):
        fmap = {t: p for t, p in fields}
        ctx = (fmap.get(TAG_CONTEXT) or b"").decode("utf-8", errors="replace")
        src = (fmap.get(TAG_SOURCE_TEXT) or b"").decode("utf-8", errors="replace")
        tr = (fmap.get(TAG_TRANSLATION) or b"").decode("utf-16be", errors="replace")
        out.append((ctx, src, tr))
    return out


def rewrite_qm(
    src_qm_path: Path,
    dst_qm_path: Path,
    translate_fn: Callable[[str, str, str], str],
) -> int:
    """Rewrite translations in a .qm file and update all 0x42 hash offsets.

    `translate_fn(context, source, old_translation)` returns the new translation string.
    Returns count of updated messages.
    """
    data = src_qm_path.read_bytes()
    sections = _parse_sections(data)
    sec_dict = dict(sections)
    if 0x69 not in sec_dict:
        dst_qm_path.parent.mkdir(parents=True, exist_ok=True)
        dst_qm_path.write_bytes(data)
        return 0

    records = _parse_messages(sec_dict[0x69])
    new_msg_buf = bytearray()
    offset_map: dict[int, int] = {}
    updated = 0

    for old_off, fields in records:
        new_off = len(new_msg_buf)
        offset_map[old_off] = new_off

        fmap = {t: p for t, p in fields}
        ctx = (fmap.get(TAG_CONTEXT) or b"").decode("utf-8", errors="replace")
        src = (fmap.get(TAG_SOURCE_TEXT) or b"").decode("utf-8", errors="replace")
        old_tr = (fmap.get(TAG_TRANSLATION) or b"").decode("utf-16be", errors="replace")
        new_tr = translate_fn(ctx, src, old_tr)

        for t, payload in fields:
            if t == TAG_END:
                new_msg_buf.append(TAG_END)
            elif t == TAG_TRANSLATION:
                new_msg_buf.append(TAG_TRANSLATION)
                if payload is None and new_tr == old_tr:
                    new_msg_buf.extend(struct.pack(">I", 0xFFFFFFFF))
                else:
                    encoded = new_tr.encode("utf-16be")
                    new_msg_buf.extend(struct.pack(">I", len(encoded)))
                    new_msg_buf.extend(encoded)
                if new_tr != old_tr:
                    updated += 1
            elif t in (TAG_OBSOLETE1, TAG_OBSOLETE2):
                new_msg_buf.append(t)
                new_msg_buf.extend(payload)
            else:
                new_msg_buf.append(t)
                if payload is None:
                    new_msg_buf.extend(struct.pack(">I", 0xFFFFFFFF))
                else:
                    new_msg_buf.extend(struct.pack(">I", len(payload)))
                    new_msg_buf.extend(payload)

    new_msg_bytes = bytes(new_msg_buf)

    # Rebuild 0x42 Hashes with updated offsets
    new_sections = []
    for tag, payload in sections:
        if tag == 0x69:
            new_sections.append((tag, new_msg_bytes))
        elif tag == 0x42:
            new_hashes = bytearray()
            for i in range(0, len(payload), 8):
                h, old_off = struct.unpack(">II", payload[i : i + 8])
                if old_off not in offset_map:
                    raise KeyError(f"Offset {old_off} in 0x42 missing from 0x69 records")
                new_hashes.extend(struct.pack(">II", h, offset_map[old_off]))
            new_sections.append((tag, bytes(new_hashes)))
        else:
            new_sections.append((tag, payload))

    out_buf = bytearray(QM_MAGIC)
    for tag, payload in new_sections:
        out_buf.append(tag)
        out_buf.extend(struct.pack(">I", len(payload)))
        out_buf.extend(payload)

    dst_qm_path.parent.mkdir(parents=True, exist_ok=True)
    dst_qm_path.write_bytes(bytes(out_buf))
    return updated
