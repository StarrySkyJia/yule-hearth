#!/usr/bin/env python3
"""Drop unused embedded paints from the Yule GLBs without touching geometry.

The game overrides every imported surface with its two shared atlas textures
from assets/yule_hearth/tex. Each original GLB nevertheless embeds another
copy of both 2048² PNGs. This tool removes only those images, textures,
samplers and material bindings; mesh buffers, accessors, node names and
transforms stay byte-for-byte equivalent.

Usage:
    python tools/slim_yule_models.py assets/yule_hearth/models
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import struct


JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942


def read_glb(path: pathlib.Path) -> tuple[dict, bytes]:
    data = path.read_bytes()
    magic, version, total = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2 or total != len(data):
        raise ValueError(f"{path.name}: not a valid GLB 2.0 container")
    offset, document, binary = 12, None, b""
    while offset < total:
        length, kind = struct.unpack_from("<I4s", data, offset)
        payload = data[offset + 8 : offset + 8 + length]
        if kind == b"JSON":
            document = json.loads(payload)
        elif kind == b"BIN\x00":
            binary = payload
        offset += 8 + length
    if document is None:
        raise ValueError(f"{path.name}: JSON chunk missing")
    return document, binary


def write_glb(path: pathlib.Path, document: dict, binary: bytes) -> None:
    encoded = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    encoded += b" " * (-len(encoded) % 4)
    binary += b"\x00" * (-len(binary) % 4)
    total = 12 + 8 + len(encoded) + 8 + len(binary)
    with path.open("wb") as stream:
        stream.write(struct.pack("<4sII", b"glTF", 2, total))
        stream.write(struct.pack("<I4s", len(encoded), b"JSON"))
        stream.write(encoded)
        stream.write(struct.pack("<I4s", len(binary), b"BIN\x00"))
        stream.write(binary)


def slim(path: pathlib.Path) -> tuple[int, int]:
    original_size = path.stat().st_size
    document, binary = read_glb(path)
    primitives = [primitive for mesh in document.get("meshes", []) for primitive in mesh["primitives"]]
    needs_cleaning = bool(document.get("images") or document.get("materials") or document.get("textures"))
    if not needs_cleaning:
        return original_size, original_size
    if any("draco" in primitive.get("extensions", {}) for primitive in primitives):
        raise ValueError(f"{path.name}: geometry extension requires a dedicated repacker")
    if len(document.get("buffers", [])) != 1 or document["buffers"][0].get("uri"):
        raise ValueError(f"{path.name}: expected one embedded binary buffer")

    # Remove render-only references. Geometry accessors and the node hierarchy
    # are deliberately left untouched.
    for primitive in primitives:
        primitive.pop("material", None)
    for key in ("materials", "textures", "images", "samplers"):
        document.pop(key, None)
    if document.get("extensionsUsed") == ["KHR_materials_specular"]:
        document.pop("extensionsUsed")
    if "extensions" in document and not document["extensions"]:
        document.pop("extensions")

    # Repack only bufferViews still referenced by accessors. Image payloads
    # occupied whole independent views in these GLBs, so no mesh bytes overlap.
    referenced = {
        accessor["bufferView"]
        for accessor in document.get("accessors", [])
        if "bufferView" in accessor
    }
    old_views = document["bufferViews"]
    remap: dict[int, int] = {}
    new_views: list[dict] = []
    chunks: list[bytes] = []
    cursor = 0
    for old_index, view in enumerate(old_views):
        if old_index not in referenced:
            continue
        copied = copy.deepcopy(view)
        start = view.get("byteOffset", 0)
        length = view["byteLength"]
        if start + length > len(binary):
            raise ValueError(f"{path.name}: bufferView {old_index} exceeds BIN chunk")
        padding = -cursor % 4
        if padding:
            chunks.append(b"\x00" * padding)
            cursor += padding
        copied["byteOffset"] = cursor
        remap[old_index] = len(new_views)
        new_views.append(copied)
        chunks.append(binary[start : start + length])
        cursor += length
    for accessor in document.get("accessors", []):
        if "bufferView" in accessor:
            accessor["bufferView"] = remap[accessor["bufferView"]]
    document["bufferViews"] = new_views
    document["buffers"][0]["byteLength"] = cursor
    write_glb(path, document, b"".join(chunks))
    return original_size, path.stat().st_size
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=pathlib.Path)
    args = parser.parse_args()
    total_before = total_after = 0
    for path in sorted(args.model_dir.glob("yule_*_pixel.glb")):
        before, after = slim(path)
        total_before += before
        total_after += after
        print(f"{path.name}: {before:,} -> {after:,} bytes ({before - after:,} removed)")
    print(f"Total: {total_before:,} -> {total_after:,} bytes; removed {total_before - total_after:,}")


if __name__ == "__main__":
    main()
