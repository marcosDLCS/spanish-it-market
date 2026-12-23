"""Pure-Python OLE2/BIFF8 (.xls) reader using only the standard library."""

from __future__ import annotations

import struct

from src.domain.exceptions import IngestionError

_OLE2_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_END_OF_CHAIN = 0xFFFFFFFE
_FREE_SECT = 0xFFFFFFFF

_REC_FORMULA = 0x0006
_REC_EOF = 0x000A
_REC_CONTINUE = 0x003C
_REC_BOUNDSHEET = 0x0085
_REC_MULRK = 0x00BD
_REC_SST = 0x00FC
_REC_LABELSST = 0x00FD
_REC_NUMBER = 0x0203
_REC_LABEL = 0x0204
_REC_STRING = 0x0207
_REC_RK = 0x027E
_REC_BOF = 0x0809


def _read_chain(
    raw: bytes,
    start_sector: int,
    fat: list[int],
    sector_size: int,
    header_offset: int,
    max_size: int | None = None,
) -> bytes:
    """Follow an OLE2 FAT or mini-FAT sector chain and return its concatenated bytes."""
    chunks: list[bytes] = []
    visited: set[int] = set()
    sect = start_sector
    while sect not in (_END_OF_CHAIN, _FREE_SECT) and sect < len(fat):
        if sect in visited:
            raise IngestionError("Detected cyclic sector chain in OLE2 .xls container.")
        visited.add(sect)
        pos = header_offset + sect * sector_size
        end = pos + sector_size
        if end > len(raw):
            raise IngestionError("Truncated sector in OLE2 .xls container.")
        chunks.append(raw[pos:end])
        sect = fat[sect]
    data = b"".join(chunks)
    if max_size is not None:
        return data[:max_size]
    return data


def _extract_workbook_stream(raw: bytes) -> bytes:
    """Extract the BIFF8 ``Workbook`` (or ``Book``) stream from an OLE2 compound file."""
    if len(raw) < 512 or raw[:8] != _OLE2_MAGIC:
        raise IngestionError("File is not a valid OLE2/BIFF8 .xls workbook.")

    sector_shift = struct.unpack_from("<H", raw, 30)[0]
    mini_sector_shift = struct.unpack_from("<H", raw, 32)[0]
    sector_size = 1 << sector_shift
    mini_sector_size = 1 << mini_sector_shift
    if sector_size < 64 or mini_sector_size < 16:
        raise IngestionError("Invalid sector dimensions in OLE2 .xls header.")

    dir_start = struct.unpack_from("<I", raw, 48)[0]
    mini_cutoff = struct.unpack_from("<I", raw, 56)[0]
    mini_fat_start = struct.unpack_from("<I", raw, 60)[0]
    num_mini_fat = struct.unpack_from("<I", raw, 64)[0]
    difat_start = struct.unpack_from("<I", raw, 68)[0]
    num_difat = struct.unpack_from("<I", raw, 72)[0]

    # Collect FAT sector numbers from the 109 inline header DIFAT entries plus chained sectors.
    fat_sectors: list[int] = [
        entry
        for entry in struct.unpack_from("<109I", raw, 76)
        if entry not in (_FREE_SECT, _END_OF_CHAIN)
    ]
    entries_per_difat = (sector_size // 4) - 1
    current_difat = difat_start
    visited_difat: set[int] = set()
    for _ in range(num_difat):
        if current_difat in (_FREE_SECT, _END_OF_CHAIN):
            break
        if current_difat in visited_difat:
            raise IngestionError("Detected cyclic DIFAT chain in OLE2 .xls container.")
        visited_difat.add(current_difat)
        pos = 512 + current_difat * sector_size
        end = pos + sector_size
        if end > len(raw):
            raise IngestionError("Truncated DIFAT sector in OLE2 .xls container.")
        table = struct.unpack_from(f"<{entries_per_difat + 1}I", raw, pos)
        for entry in table[:entries_per_difat]:
            if entry not in (_FREE_SECT, _END_OF_CHAIN):
                fat_sectors.append(entry)
        current_difat = table[entries_per_difat]

    fat: list[int] = []
    entries_per_sect = sector_size // 4
    for sect in fat_sectors:
        pos = 512 + sect * sector_size
        end = pos + sector_size
        if end > len(raw):
            raise IngestionError("Truncated FAT sector in OLE2 .xls container.")
        fat.extend(struct.unpack_from(f"<{entries_per_sect}I", raw, pos))

    dir_bytes = _read_chain(raw, dir_start, fat, sector_size, 512)
    root_start = _END_OF_CHAIN
    root_size = 0
    wb_start: int | None = None
    wb_size = 0

    for offset in range(0, len(dir_bytes) - 127, 128):
        entry = dir_bytes[offset : offset + 128]
        name_len = struct.unpack_from("<H", entry, 64)[0]
        if name_len < 2 or name_len > 64:
            continue
        name = entry[: name_len - 2].decode("utf-16le", errors="ignore")
        obj_type = entry[66]
        start_sect = struct.unpack_from("<I", entry, 116)[0]
        stream_size = struct.unpack_from("<Q", entry, 120)[0] & 0xFFFFFFFF
        if obj_type == 5:  # Root Entry holds the mini-stream.
            root_start = start_sect
            root_size = stream_size
        elif obj_type == 2 and name.lower() in ("workbook", "book"):
            wb_start = start_sect
            wb_size = stream_size

    if wb_start is None:
        raise IngestionError("OLE2 .xls file does not contain a Workbook stream.")

    if (
        wb_size < mini_cutoff
        and num_mini_fat > 0
        and mini_fat_start not in (_END_OF_CHAIN, _FREE_SECT)
    ):
        mini_stream = _read_chain(raw, root_start, fat, sector_size, 512, max_size=root_size)
        mini_fat_bytes = _read_chain(raw, mini_fat_start, fat, sector_size, 512)
        mini_fat = list(struct.unpack_from(f"<{len(mini_fat_bytes) // 4}I", mini_fat_bytes, 0))
        return _read_chain(mini_stream, wb_start, mini_fat, mini_sector_size, 0, max_size=wb_size)

    return _read_chain(raw, wb_start, fat, sector_size, 512, max_size=wb_size)


def _iter_records(stream: bytes, start: int = 0) -> list[tuple[int, bytes]]:
    """Parse BIFF8 (opcode, payload) records starting at ``start``."""
    records: list[tuple[int, bytes]] = []
    pos = start
    limit = len(stream)
    while pos + 4 <= limit:
        opcode, length = struct.unpack_from("<HH", stream, pos)
        pos += 4
        if pos + length > limit:
            raise IngestionError("Truncated BIFF8 record in .xls workbook stream.")
        records.append((opcode, stream[pos : pos + length]))
        pos += length
        if opcode == _REC_EOF and start > 0:
            break
    return records


def _decode_rk(rk_val: int) -> float:
    """Decode a BIFF8 RK encoded number into a Python float."""
    is_div_100 = bool(rk_val & 0x01)
    is_int = bool(rk_val & 0x02)
    if is_int:
        signed_int = struct.unpack("<i", struct.pack("<I", rk_val))[0] >> 2
        num = float(signed_int)
    else:
        ieee_bytes = struct.pack("<II", 0, rk_val & 0xFFFFFFFC)
        num = struct.unpack("<d", ieee_bytes)[0]
    if is_div_100:
        num /= 100.0
    return num


def _decode_short_biff8_string(data: bytes, offset: int) -> str:
    """Decode a BIFF8 short string (1-byte length + flags + chars)."""
    if offset + 2 > len(data):
        return ""
    char_count = data[offset]
    flags = data[offset + 1]
    pos = offset + 2
    if flags & 0x01:
        end = pos + char_count * 2
        return data[pos:end].decode("utf-16le", errors="replace")
    end = pos + char_count
    return data[pos:end].decode("latin-1", errors="replace")


def _decode_long_biff8_string(data: bytes, offset: int) -> str:
    """Decode a BIFF8 16-bit-length string (2-byte length + flags + chars)."""
    if offset + 3 > len(data):
        return ""
    char_count = struct.unpack_from("<H", data, offset)[0]
    flags = data[offset + 2]
    pos = offset + 3
    if flags & 0x01:
        end = pos + char_count * 2
        return data[pos:end].decode("utf-16le", errors="replace")
    end = pos + char_count
    return data[pos:end].decode("latin-1", errors="replace")


class _ChunkedReader:
    """Sequential reader over an SST record followed by zero or more CONTINUE records."""

    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = chunks
        self._idx = 0
        self._pos = 0

    def _ensure_chunk(self) -> bool:
        while self._idx < len(self._chunks) and self._pos >= len(self._chunks[self._idx]):
            self._idx += 1
            self._pos = 0
        return self._idx < len(self._chunks)

    def read_raw(self, count: int) -> bytes:
        """Read ``count`` raw bytes across CONTINUE boundaries without flag stripping."""
        out = bytearray()
        remaining = count
        while remaining > 0 and self._ensure_chunk():
            chunk = self._chunks[self._idx]
            avail = len(chunk) - self._pos
            take = min(remaining, avail)
            out.extend(chunk[self._pos : self._pos + take])
            self._pos += take
            remaining -= take
        return bytes(out)

    def read_u8(self) -> int:
        raw = self.read_raw(1)
        if not raw:
            raise IngestionError("Unexpected end of BIFF8 SST record.")
        return raw[0]

    def read_u16(self) -> int:
        raw = self.read_raw(2)
        if len(raw) < 2:
            raise IngestionError("Unexpected end of BIFF8 SST record.")
        return struct.unpack("<H", raw)[0]

    def read_u32(self) -> int:
        raw = self.read_raw(4)
        if len(raw) < 4:
            raise IngestionError("Unexpected end of BIFF8 SST record.")
        return struct.unpack("<I", raw)[0]

    def read_biff8_string(self) -> str:
        """Read a BIFF8 Unicode string, handling CONTINUE compression switches."""
        char_count = self.read_u16()
        flags = self.read_u8()
        is_utf16 = bool(flags & 0x01)
        has_ext = bool(flags & 0x04)
        has_rich = bool(flags & 0x08)
        rich_runs = self.read_u16() if has_rich else 0
        ext_size = self.read_u32() if has_ext else 0

        pieces: list[str] = []
        remaining = char_count
        while remaining > 0 and self._ensure_chunk():
            chunk = self._chunks[self._idx]
            if self._pos == 0 and self._idx > 0:
                # Continuation of string character bytes begins with a 1-byte option flag.
                cont_flag = chunk[0]
                self._pos = 1
                is_utf16 = bool(cont_flag & 0x01)
                if self._pos >= len(chunk):
                    continue
            bytes_per_char = 2 if is_utf16 else 1
            avail_chars = (len(chunk) - self._pos) // bytes_per_char
            if avail_chars == 0:
                # Move to next chunk when fewer than 1 full char remains.
                self._idx += 1
                self._pos = 0
                continue
            take_chars = min(remaining, avail_chars)
            take_bytes = take_chars * bytes_per_char
            raw_chars = chunk[self._pos : self._pos + take_bytes]
            self._pos += take_bytes
            remaining -= take_chars
            encoding = "utf-16le" if is_utf16 else "latin-1"
            pieces.append(raw_chars.decode(encoding, errors="replace"))

        if rich_runs > 0:
            self.read_raw(rich_runs * 4)
        if ext_size > 0:
            self.read_raw(ext_size)
        return "".join(pieces)


def _parse_workbook_globals(stream: bytes) -> tuple[list[tuple[int, str]], list[str]]:
    """Parse BOUNDSHEET directory and Shared String Table (SST) from Workbook globals."""
    sheets: list[tuple[int, str]] = []
    sst_chunks: list[bytes] = []
    in_sst = False
    pos = 0
    limit = len(stream)

    while pos + 4 <= limit:
        opcode, length = struct.unpack_from("<HH", stream, pos)
        pos += 4
        if pos + length > limit:
            raise IngestionError("Truncated BIFF8 global record in .xls workbook.")
        payload = stream[pos : pos + length]
        pos += length

        if opcode == _REC_BOUNDSHEET and len(payload) >= 8:
            sheet_offset = struct.unpack_from("<I", payload, 0)[0]
            sheet_name = _decode_short_biff8_string(payload, 6)
            sheets.append((sheet_offset, sheet_name))
            in_sst = False
        elif opcode == _REC_SST:
            sst_chunks = [payload]
            in_sst = True
        elif opcode == _REC_CONTINUE and in_sst:
            sst_chunks.append(payload)
        else:
            in_sst = False
            if opcode == _REC_EOF:
                break

    sst: list[str] = []
    if sst_chunks:
        reader = _ChunkedReader(sst_chunks)
        _total_refs = reader.read_u32()
        unique_count = reader.read_u32()
        for _ in range(unique_count):
            sst.append(reader.read_biff8_string())
    return sheets, sst


def list_xls_sheet_names(raw_bytes: bytes) -> list[str]:
    """Return all worksheet names present in a BIFF8 .xls workbook."""
    stream = _extract_workbook_stream(raw_bytes)
    sheets, _ = _parse_workbook_globals(stream)
    return [name for _, name in sheets]


def read_xls_sheet_rows(raw_bytes: bytes, sheet_name: str) -> list[list[str | float]]:
    """Read cell values from the named BIFF8 .xls worksheet into a dense row matrix."""
    stream = _extract_workbook_stream(raw_bytes)
    sheets, sst = _parse_workbook_globals(stream)
    target = sheet_name.strip().lower()
    sheet_offset: int | None = None
    for offset, name in sheets:
        if name.strip().lower() == target:
            sheet_offset = offset
            break
    if sheet_offset is None:
        available = ", ".join(name for _, name in sheets) or "none"
        raise IngestionError(
            f"Worksheet '{sheet_name}' not found in .xls workbook (available: {available})."
        )

    if sheet_offset + 4 > len(stream):
        raise IngestionError(f"Invalid offset for worksheet '{sheet_name}' in .xls workbook.")

    first_opcode = struct.unpack_from("<H", stream, sheet_offset)[0]
    if first_opcode != _REC_BOF:
        raise IngestionError(f"Worksheet '{sheet_name}' does not begin with a BIFF8 BOF record.")

    records = _iter_records(stream, start=sheet_offset)
    cells: dict[tuple[int, int], str | float] = {}
    max_row = -1
    max_col = -1
    pending_string_cell: tuple[int, int] | None = None

    for opcode, payload in records:
        if opcode == _REC_LABELSST and len(payload) >= 10:
            row, col, _xf, sst_idx = struct.unpack_from("<HHHI", payload, 0)
            if 0 <= sst_idx < len(sst):
                cells[(row, col)] = sst[sst_idx]
                max_row = max(max_row, row)
                max_col = max(max_col, col)
            pending_string_cell = None
        elif opcode == _REC_LABEL and len(payload) >= 9:
            row, col, _xf = struct.unpack_from("<HHH", payload, 0)
            cells[(row, col)] = _decode_long_biff8_string(payload, 6)
            max_row = max(max_row, row)
            max_col = max(max_col, col)
            pending_string_cell = None
        elif opcode == _REC_NUMBER and len(payload) >= 14:
            row, col, _xf, num = struct.unpack_from("<HHHd", payload, 0)
            cells[(row, col)] = float(num)
            max_row = max(max_row, row)
            max_col = max(max_col, col)
            pending_string_cell = None
        elif opcode == _REC_RK and len(payload) >= 10:
            row, col, _xf, rk_val = struct.unpack_from("<HHHI", payload, 0)
            cells[(row, col)] = _decode_rk(rk_val)
            max_row = max(max_row, row)
            max_col = max(max_col, col)
            pending_string_cell = None
        elif opcode == _REC_MULRK and len(payload) >= 12:
            row, col_first = struct.unpack_from("<HH", payload, 0)
            col_last = struct.unpack_from("<H", payload, len(payload) - 2)[0]
            count = col_last - col_first + 1
            for idx in range(count):
                entry_pos = 4 + idx * 6
                if entry_pos + 6 > len(payload) - 2:
                    break
                _xf, rk_val = struct.unpack_from("<HI", payload, entry_pos)
                col = col_first + idx
                cells[(row, col)] = _decode_rk(rk_val)
                max_row = max(max_row, row)
                max_col = max(max_col, col)
            pending_string_cell = None
        elif opcode == _REC_FORMULA and len(payload) >= 14:
            row, col, _xf = struct.unpack_from("<HHH", payload, 0)
            result_bytes = payload[6:14]
            if result_bytes[6:8] == b"\xff\xff":
                if result_bytes[0] == 0x00:
                    pending_string_cell = (row, col)
                else:
                    pending_string_cell = None
            else:
                cells[(row, col)] = float(struct.unpack("<d", result_bytes)[0])
                max_row = max(max_row, row)
                max_col = max(max_col, col)
                pending_string_cell = None
        elif opcode == _REC_STRING and pending_string_cell is not None:
            row, col = pending_string_cell
            cells[(row, col)] = _decode_long_biff8_string(payload, 0)
            max_row = max(max_row, row)
            max_col = max(max_col, col)
            pending_string_cell = None
        else:
            pending_string_cell = None

    if max_row < 0 or max_col < 0:
        return []

    rows: list[list[str | float]] = []
    for r in range(max_row + 1):
        rows.append([cells.get((r, c), "") for c in range(max_col + 1)])
    return rows
