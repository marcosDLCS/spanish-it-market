"""Offline tests for the pure-Python OLE2/BIFF8 (.xls) reader."""

from __future__ import annotations

import struct

import pytest

from src.domain import IngestionError
from src.ingestion.xls_reader import list_xls_sheet_names, read_xls_sheet_rows

_OLE2_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_END = 0xFFFFFFFE
_FREE = 0xFFFFFFFF


def _biff_rec(opcode: int, payload: bytes) -> bytes:
    return struct.pack("<HH", opcode, len(payload)) + payload


def _short_str(text: str, *, utf16: bool = False) -> bytes:
    if utf16:
        return struct.pack("<BB", len(text), 1) + text.encode("utf-16le")
    return struct.pack("<BB", len(text), 0) + text.encode("latin-1")


def _long_str(text: str, *, utf16: bool = False) -> bytes:
    if utf16:
        return struct.pack("<HB", len(text), 1) + text.encode("utf-16le")
    return struct.pack("<HB", len(text), 0) + text.encode("latin-1")


def build_synthetic_xls(
    sheets: list[tuple[str, list[bytes]]],
    sst_strings: list[tuple[str, bool]] = (),
    *,
    split_sst_at: int | None = None,
) -> bytes:
    """Build a minimal valid OLE2/BIFF8 .xls workbook in memory for offline tests."""
    # Construct global stream with placeholder BOUNDSHEET offsets first.
    bof_global = _biff_rec(0x0809, struct.pack("<HHHHII", 0x0600, 0x0005, 0, 0, 0, 0))
    eof_rec = _biff_rec(0x000A, b"")

    sst_payload = bytearray(struct.pack("<II", len(sst_strings), len(sst_strings)))
    for text, utf16 in sst_strings:
        sst_payload.extend(_long_str(text, utf16=utf16))

    if split_sst_at is not None and split_sst_at < len(sst_payload):
        # Emit SST + CONTINUE with a 1-byte continuation compression flag (0 = latin-1).
        head = bytes(sst_payload[:split_sst_at])
        tail = b"\x00" + bytes(sst_payload[split_sst_at:])
        sst_records = _biff_rec(0x00FC, head) + _biff_rec(0x003C, tail)
    else:
        sst_records = _biff_rec(0x00FC, bytes(sst_payload)) if sst_strings else b""

    placeholder_bs = b"".join(
        _biff_rec(0x0085, struct.pack("<IBB", 0, 0, 0) + _short_str(name)) for name, _ in sheets
    )
    globals_len = len(bof_global) + len(placeholder_bs) + len(sst_records) + len(eof_rec)

    sheet_streams: list[bytes] = []
    offsets: list[int] = []
    cursor = globals_len
    for _, cell_records in sheets:
        offsets.append(cursor)
        bof_ws = _biff_rec(0x0809, struct.pack("<HHHHII", 0x0600, 0x0010, 0, 0, 0, 0))
        ws_bytes = bof_ws + b"".join(cell_records) + eof_rec
        sheet_streams.append(ws_bytes)
        cursor += len(ws_bytes)

    real_bs = b"".join(
        _biff_rec(0x0085, struct.pack("<IBB", off, 0, 0) + _short_str(name))
        for (name, _), off in zip(sheets, offsets, strict=True)
    )
    workbook = bof_global + real_bs + sst_records + eof_rec + b"".join(sheet_streams)
    # Pad workbook above 4096-byte mini-stream cutoff so it uses the regular FAT.
    if len(workbook) < 4096:
        workbook += b"\x00" * (4096 - len(workbook))

    sector_size = 512
    wb_sectors = (len(workbook) + sector_size - 1) // sector_size
    wb_padded = workbook + b"\x00" * (wb_sectors * sector_size - len(workbook))

    # Layout: sector 0 = Directory, sectors 1..wb_sectors = Workbook, last sector = FAT.
    fat_sector_idx = 1 + wb_sectors
    header = bytearray(512)
    header[0:8] = _OLE2_MAGIC
    struct.pack_into("<HH", header, 24, 0x003E, 0x0003)
    struct.pack_into("<HH", header, 28, 0xFFFE, 9)  # sector_shift = 9 (512 bytes)
    struct.pack_into("<H", header, 32, 6)  # mini_sector_shift = 6 (64 bytes)
    struct.pack_into("<I", header, 44, 1)  # num_fat_sectors = 1
    struct.pack_into("<I", header, 48, 0)  # dir_start = sector 0
    struct.pack_into("<I", header, 56, 4096)  # mini_cutoff
    struct.pack_into("<I", header, 60, _END)  # mini_fat_start
    struct.pack_into("<I", header, 64, 0)  # num_mini_fat
    struct.pack_into("<I", header, 68, _END)  # difat_start
    struct.pack_into("<I", header, 72, 0)  # num_difat
    for i in range(109):
        struct.pack_into("<I", header, 76 + i * 4, fat_sector_idx if i == 0 else _FREE)

    def _dir_entry(name: str, obj_type: int, start: int, size: int) -> bytes:
        entry = bytearray(128)
        encoded = (name + "\x00").encode("utf-16le")
        entry[: len(encoded)] = encoded
        struct.pack_into("<H", entry, 64, len(encoded))
        entry[66] = obj_type
        entry[67] = 1
        struct.pack_into("<III", entry, 68, _FREE, _FREE, _FREE)
        if obj_type == 5:
            struct.pack_into("<I", entry, 76, 1)  # child = Workbook
        struct.pack_into("<I", entry, 116, start)
        struct.pack_into("<Q", entry, 120, size)
        return bytes(entry)

    dir_sector = (
        _dir_entry("Root Entry", 5, _END, 0)
        + _dir_entry("Workbook", 2, 1, len(workbook))
        + _dir_entry("", 0, _FREE, 0)
        + _dir_entry("", 0, _FREE, 0)
    )

    fat = [_FREE] * (sector_size // 4)
    fat[0] = _END  # directory
    for s in range(1, wb_sectors):
        fat[s] = s + 1
    fat[wb_sectors] = _END
    fat[fat_sector_idx] = 0xFFFFFFFD  # FATSECT
    fat_sector = struct.pack(f"<{len(fat)}I", *fat)

    return bytes(header) + dir_sector + wb_padded + fat_sector


def test_xls_reader_parses_sst_continue_and_numeric_records() -> None:
    # Header + CONTINUE split mid-string inside "PARADOS".
    sst = [
        ("OCUPACION", False),
        ("PARADOS", False),
        ("27 PROF. TECNOLOGÍAS DE LA INFORMACIÓN", True),
    ]
    # Header SST payload = 8 bytes (counts) + 3 + 9 bytes ("OCUPACION") + 3 + 3 bytes ("PAR") = 26
    split_pos = 8 + 3 + 9 + 3 + 3

    rk_int_100 = (100 << 2) | 0x02  # int30 = 100
    rk_div_100 = (2550 << 2) | 0x03  # 25.50
    mulrk_payload = struct.pack("<HHHIHIH", 1, 2, 0, rk_int_100, 0, rk_div_100, 3)

    formula_val = struct.pack("<HHHd", 2, 3, 0, 8558.0) + b"\x00\x00\x00\x00\x00\x00\x00\x00"
    cells = [
        _biff_rec(0x00FD, struct.pack("<HHHI", 0, 1, 0, 0)),  # LABELSST (0,1)="OCUPACION"
        _biff_rec(0x00FD, struct.pack("<HHHI", 0, 3, 0, 1)),  # LABELSST (0,3)="PARADOS"
        _biff_rec(0x00FD, struct.pack("<HHHI", 1, 1, 0, 2)),  # LABELSST (1,1)=UTF-16 CNO 27
        _biff_rec(0x00BD, mulrk_payload),  # MULRK row 1 cols 2..3
        _biff_rec(0x0203, struct.pack("<HHHd", 2, 2, 0, 1234.0)),  # NUMBER (2,2)
        _biff_rec(0x0006, formula_val),  # FORMULA (2,3)=8558.0
        _biff_rec(0x0204, struct.pack("<HHH", 3, 0, 0) + _long_str("INLINE")),  # LABEL (3,0)
    ]

    xls_bytes = build_synthetic_xls([("1.3", cells)], sst_strings=sst, split_sst_at=split_pos)
    assert list_xls_sheet_names(xls_bytes) == ["1.3"]
    rows = read_xls_sheet_rows(xls_bytes, "1.3")

    assert rows[0][1] == "OCUPACION"
    assert rows[0][3] == "PARADOS"
    assert rows[1][1] == "27 PROF. TECNOLOGÍAS DE LA INFORMACIÓN"
    assert rows[1][2] == 100.0
    assert rows[1][3] == 25.5
    assert rows[2][2] == 1234.0
    assert rows[2][3] == 8558.0
    assert rows[3][0] == "INLINE"


def test_xls_reader_rejects_invalid_and_missing_sheet() -> None:
    with pytest.raises(IngestionError, match="OLE2/BIFF8"):
        read_xls_sheet_rows(b"not an xls", "1.3")

    xls_bytes = build_synthetic_xls([("Hoja1", [])])
    with pytest.raises(IngestionError, match=r"1\.3"):
        read_xls_sheet_rows(xls_bytes, "1.3")
