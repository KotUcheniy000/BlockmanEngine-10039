
from __future__ import annotations

import base64
import gzip
import io
import json
import re
import struct
import threading
import zlib
from collections import OrderedDict
from pathlib import Path
from typing import Any


class WorldFormatError(RuntimeError):
    pass


def _read_exact(stream: io.BytesIO, size: int) -> bytes:
    data = stream.read(size)
    if len(data) != size:
        raise WorldFormatError(f"Unexpected end of NBT stream: wanted {size}, got {len(data)}")
    return data


def _read_nbt_payload(stream: io.BytesIO, tag_type: int, depth: int = 0) -> Any:
    if depth > 80:
        raise WorldFormatError("NBT nesting limit exceeded")
    if tag_type == 1:
        return struct.unpack(">b", _read_exact(stream, 1))[0]
    if tag_type == 2:
        return struct.unpack(">h", _read_exact(stream, 2))[0]
    if tag_type == 3:
        return struct.unpack(">i", _read_exact(stream, 4))[0]
    if tag_type == 4:
        return struct.unpack(">q", _read_exact(stream, 8))[0]
    if tag_type == 5:
        return struct.unpack(">f", _read_exact(stream, 4))[0]
    if tag_type == 6:
        return struct.unpack(">d", _read_exact(stream, 8))[0]
    if tag_type == 7:
        length = struct.unpack(">i", _read_exact(stream, 4))[0]
        if not 0 <= length <= 32 * 1024 * 1024:
            raise WorldFormatError(f"Invalid NBT byte array length: {length}")
        return _read_exact(stream, length)
    if tag_type == 8:
        length = struct.unpack(">H", _read_exact(stream, 2))[0]
        return _read_exact(stream, length).decode("utf-8", "replace")
    if tag_type == 9:
        item_type = _read_exact(stream, 1)[0]
        length = struct.unpack(">i", _read_exact(stream, 4))[0]
        if not 0 <= length <= 1_000_000:
            raise WorldFormatError(f"Invalid NBT list length: {length}")
        return [_read_nbt_payload(stream, item_type, depth + 1) for _ in range(length)]
    if tag_type == 10:
        result: dict[str, Any] = {}
        while True:
            child_type = _read_exact(stream, 1)[0]
            if child_type == 0:
                return result
            name_len = struct.unpack(">H", _read_exact(stream, 2))[0]
            name = _read_exact(stream, name_len).decode("utf-8", "replace")
            result[name] = _read_nbt_payload(stream, child_type, depth + 1)
    if tag_type == 11:
        length = struct.unpack(">i", _read_exact(stream, 4))[0]
        if not 0 <= length <= 2_000_000:
            raise WorldFormatError(f"Invalid NBT int array length: {length}")
        raw = _read_exact(stream, length * 4)
        return struct.unpack(">" + "i" * length, raw) if length else ()
    if tag_type == 12:
        length = struct.unpack(">i", _read_exact(stream, 4))[0]
        if not 0 <= length <= 2_000_000:
            raise WorldFormatError(f"Invalid NBT long array length: {length}")
        raw = _read_exact(stream, length * 8)
        return struct.unpack(">" + "q" * length, raw) if length else ()
    raise WorldFormatError(f"Unsupported NBT tag type: {tag_type}")


def parse_nbt(raw: bytes) -> dict[str, Any]:
    stream = io.BytesIO(raw)
    root_type = _read_exact(stream, 1)[0]
    if root_type != 10:
        raise WorldFormatError(f"Expected NBT compound root, got tag {root_type}")
    name_len = struct.unpack(">H", _read_exact(stream, 2))[0]
    _read_exact(stream, name_len)  # root name
    root = _read_nbt_payload(stream, 10)
    if not isinstance(root, dict):
        raise WorldFormatError("NBT root is not a compound")
    return root


def _nibble(data: bytes | bytearray, index: int) -> int:
    byte = data[index >> 1]
    return (byte & 0x0F) if (index & 1) == 0 else (byte >> 4)


class AnvilWorld:
    """Read-only loader for legacy 0..255 Anvil/MCRegion-style block worlds."""

    def __init__(self, region_dir: str | Path, config_path: str | Path | None = None, cache_size: int = 32):
        self.region_dir = Path(region_dir)
        self.config_path = Path(config_path) if config_path else None
        self.cache_size = max(1, int(cache_size))
        self._cache: OrderedDict[tuple[int, int], dict[str, Any]] = OrderedDict()
        self._lock = threading.RLock()
        self._config = self._load_config()
        if not self.region_dir.is_dir():
            raise FileNotFoundError(f"World region directory not found: {self.region_dir}")

    def _load_config(self) -> dict[str, Any]:
        if not self.config_path or not self.config_path.is_file():
            return {}
        text = self.config_path.read_text(encoding="utf-8-sig", errors="replace")
        result: dict[str, Any] = {}
        for match in re.finditer(r"(?m)^\s*([A-Za-z0-9_]+)\s*:\s*(.*?)\s*$", text):
            key, raw = match.group(1), match.group(2).split("#", 1)[0].strip()
            if raw.startswith("[") and raw.endswith("]"):
                try:
                    result[key] = [float(x.strip()) for x in raw[1:-1].split(",")]
                except ValueError:
                    result[key] = raw
            else:
                try:
                    result[key] = float(raw) if "." in raw else int(raw)
                except ValueError:
                    result[key] = raw.strip('"\'')
        return result

    @property
    def spawn(self) -> dict[str, float] | None:
        coords = self._config.get("genislandPosYaw")
        if not isinstance(coords, list) or len(coords) < 3:
            return None
        return {
            "x": float(coords[0]), "y": float(coords[1]), "z": float(coords[2]),
            "yaw": float(coords[3]) if len(coords) > 3 else 0.0,
        }

    def _region_path(self, cx: int, cz: int) -> tuple[Path, int]:
        rx, rz = cx // 32, cz // 32
        lx, lz = cx % 32, cz % 32
        path = self.region_dir / f"r.{rx}.{rz}.mca"
        return path, lz * 32 + lx

    def _read_region_chunk(self, path: Path, index: int) -> dict[str, Any] | None:
        if not path.is_file():
            return None
        with path.open("rb") as stream:
            header = stream.read(4096)
            if len(header) != 4096:
                raise WorldFormatError(f"Truncated region header: {path.name}")
            offset_count = struct.unpack_from(">I", header, index * 4)[0]
            sector_offset, sector_count = offset_count >> 8, offset_count & 0xFF
            if sector_offset == 0 or sector_count == 0:
                return None
            stream.seek(sector_offset * 4096)
            length = struct.unpack(">I", _read_exact(stream, 4))[0]
            if not 1 <= length <= sector_count * 4096 - 4:
                raise WorldFormatError(f"Invalid chunk record length in {path.name}")
            compression = _read_exact(stream, 1)[0]
            compressed = _read_exact(stream, length - 1)
        if compression == 1:
            raw = gzip.decompress(compressed)
        elif compression == 2:
            raw = zlib.decompress(compressed)
        elif compression == 3:
            raw = compressed
        else:
            raise WorldFormatError(f"Unsupported Anvil compression type {compression} in {path.name}")
        root = parse_nbt(raw)
        level = root.get("Level", root)
        if not isinstance(level, dict):
            raise WorldFormatError("Chunk has no Level compound")
        return level

    def get_chunk(self, cx: int, cz: int) -> dict[str, Any] | None:
        key = (int(cx), int(cz))
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]
        path, index = self._region_path(*key)
        level = self._read_region_chunk(path, index)
        if level is None:
            return None
        with self._lock:
            self._cache[key] = level
            self._cache.move_to_end(key)
            while len(self._cache) > self.cache_size:
                self._cache.popitem(last=False)
        return level

    def world_info(self) -> dict[str, Any]:
        regions: list[dict[str, Any]] = []
        chunks: list[tuple[int, int]] = []
        for path in sorted(self.region_dir.glob("r.*.*.mca")):
            match = re.fullmatch(r"r\.(-?\d+)\.(-?\d+)\.mca", path.name)
            if not match:
                continue
            rx, rz = int(match.group(1)), int(match.group(2))
            with path.open("rb") as stream:
                header = stream.read(4096)
            if len(header) != 4096:
                continue
            region_chunks = 0
            region_coords: list[tuple[int, int]] = []
            for index in range(1024):
                value = struct.unpack_from(">I", header, index * 4)[0]
                if (value >> 8) and (value & 0xFF):
                    cx, cz = rx * 32 + (index % 32), rz * 32 + (index // 32)
                    chunks.append((cx, cz))
                    region_coords.append((cx, cz))
                    region_chunks += 1
            if region_chunks:
                regions.append({
                    "file": path.name, "chunks": region_chunks,
                    "x_min": min(c[0] for c in region_coords), "x_max": max(c[0] for c in region_coords),
                    "z_min": min(c[1] for c in region_coords), "z_max": max(c[1] for c in region_coords),
                    "bytes": path.stat().st_size,
                })
        spawn = self.spawn
        return {
            "format": "Anvil region (.mca), legacy NBT sections",
            "world_path": str(self.region_dir),
            "region_count": len(regions),
            "chunk_count": len(chunks),
            "chunk_bounds": {
                "x_min": min(c[0] for c in chunks) if chunks else None,
                "x_max": max(c[0] for c in chunks) if chunks else None,
                "z_min": min(c[1] for c in chunks) if chunks else None,
                "z_max": max(c[1] for c in chunks) if chunks else None,
            },
            "height": {"min_y": 0, "max_y": 255, "section_count": 16},
            "spawn": spawn,
            "spawn_chunk": {
                "x": int(spawn["x"]) // 16, "z": int(spawn["z"]) // 16
            } if spawn else None,
            "regions": regions,
            "read_only_source": True,
        }

    def block_at(self, x: int, y: int, z: int) -> dict[str, int]:
        x, y, z = int(x), int(y), int(z)
        if not 0 <= y <= 255:
            raise ValueError("y must be in range 0..255")
        cx, cz = x // 16, z // 16
        level = self.get_chunk(cx, cz)
        if level is None:
            raise KeyError(f"Chunk {cx},{cz} is not present")
        section_y, local_y = divmod(y, 16)
        section = next((s for s in level.get("Sections", []) if int(s.get("Y", -999)) == section_y), None)
        if section is None:
            return {"x": x, "y": y, "z": z, "block_id": 0, "meta": 0, "section_y": section_y}
        index = (local_y << 8) | ((z & 15) << 4) | (x & 15)
        blocks = section.get("Blocks", b"")
        if not isinstance(blocks, (bytes, bytearray)) or len(blocks) != 4096:
            raise WorldFormatError(f"Invalid Blocks array in section {section_y}")
        block_id = blocks[index]
        add = section.get("Add", b"")
        if isinstance(add, (bytes, bytearray)) and len(add) >= 2048:
            block_id |= _nibble(add, index) << 8
        data = section.get("Data", b"")
        meta = _nibble(data, index) if isinstance(data, (bytes, bytearray)) and len(data) >= 2048 else 0
        return {
            "x": x, "y": y, "z": z, "block_id": int(block_id), "meta": int(meta),
            "section_y": section_y,
        }

    def chunk_payload(self, cx: int, cz: int, include_light: bool = True) -> dict[str, Any]:
        level = self.get_chunk(cx, cz)
        if level is None:
            raise KeyError(f"Chunk {cx},{cz} is not present")
        result_sections = []
        for section in sorted(level.get("Sections", []), key=lambda s: int(s.get("Y", 0))):
            entry: dict[str, Any] = {"y": int(section.get("Y", 0))}
            for key in ("Blocks", "Add", "Data"):
                value = section.get(key, b"")
                if isinstance(value, (bytes, bytearray)) and value:
                    entry[key.lower()] = base64.b64encode(value).decode("ascii")
            if include_light:
                for key in ("BlockLight", "SkyLight"):
                    value = section.get(key, b"")
                    if isinstance(value, (bytes, bytearray)) and value:
                        entry[key.lower()] = base64.b64encode(value).decode("ascii")
            result_sections.append(entry)
        biomes = level.get("Biomes", b"")
        heightmap = level.get("HeightMap", ())
        return {
            "chunk": {"x": int(level.get("xPos", cx)), "z": int(level.get("zPos", cz))},
            "sections": result_sections,
            "section_count": len(result_sections),
            "biomes_b64": base64.b64encode(biomes).decode("ascii") if isinstance(biomes, (bytes, bytearray)) else None,
            "heightmap": list(heightmap) if isinstance(heightmap, (list, tuple)) else None,
            "tile_entity_count": len(level.get("TileEntities", [])),
            "entity_count": len(level.get("Entities", [])),
            "source_format": "Anvil/NBT legacy block arrays",
        }