"""Mitsubishi 144-bit (18-byte) full-state IR frame encoder and Broadlink packet builder.

Pure Python, no Home Assistant imports, so it can be tested offline.
Field map derived from SmartIR 1124 codes and live SG17B captures (AB#505, AB#506):

  b0-4   header 23 cb 26 01 00
  b5     power (0x20 on)
  b6     mode  (heat 08, dry 10, cool 18, auto 20, fan 38)
  b7     temperature - 16 (low nibble)
  b8     high nibble wide (left/right) vane: 1..5 = far left..far right, 0xC swing;
         low nibble per-mode constant
  b9     bits0-2 fan (auto 0, low 1, normal 2, high 3, highest 4, quiet 5),
         bits3-5 up/down vane (auto 0, 1..5, swing 7), bits6-7 profile flags
  b10    clock (SG17B sends 0)
  b11-13 timers (unused, 0)
  b14    bit 0x20 econo cool, bit 0x40 night mode
  b15-16 0
  b17    checksum = sum(b0..b16) & 0xFF

Night mode on the SG17B also clears b9 bit 6 (confirmed on hardware).
"""
from __future__ import annotations

import base64
from dataclasses import dataclass

HEADER = bytes.fromhex("23cb260100")
MODE_CODE = {"heat": 0x08, "dry": 0x10, "cool": 0x18, "auto": 0x20, "fan_only": 0x38}
MODE_B8_LO = {"heat": 0x0, "dry": 0x2, "cool": 0x6, "auto": 0x6, "fan_only": 0x0}
CODE_MODE = {v: k for k, v in MODE_CODE.items()}
FAN = {"auto": 0, "low": 1, "normal": 2, "high": 3, "highest": 4, "quiet": 5}
VANE = {"auto": 0, "high": 1, "mid_high": 2, "middle": 3, "mid_low": 4, "low": 5, "swing": 7}
WIDE = {"swing": 0xC, "far_left": 1, "left": 2, "center": 3, "right": 4, "far_right": 5}
B14_ECONO, B14_NIGHT = 0x20, 0x40


@dataclass
class State:
    power: bool = True
    mode: str = "cool"
    temp: int = 24
    fan: int = 0          # raw 0-5
    vane: int = 0         # raw 0-7
    wide: int = 3         # raw nibble
    econo: bool = False
    night: bool = False
    clock: int = 0
    b8_lo: int | None = None   # None -> per-mode default
    b9_hi: int = 1        # raw bits 6-7 profile flags
    b14_base: int = 0x00  # raw b14 bits other than econo/night
    b11_13: bytes = b"\0\0\0"


def checksum(b: bytes) -> int:
    return sum(b) & 0xFF


def encode(s: State) -> bytes:
    if not 16 <= s.temp <= 31:
        raise ValueError("temp out of range")
    b = bytearray(HEADER)
    b.append(0x20 if s.power else 0x00)
    b.append(MODE_CODE[s.mode])
    b.append((s.temp - 16) & 0x0F)
    lo = MODE_B8_LO[s.mode] if s.b8_lo is None else s.b8_lo
    b.append(((s.wide & 0xF) << 4) | lo)
    hi = (s.b9_hi & 3) & (~1 if s.night else 3)
    b.append((s.fan & 7) | ((s.vane & 7) << 3) | (hi << 6))
    b.append(s.clock & 0xFF)
    b += s.b11_13
    b.append(s.b14_base | (B14_ECONO if s.econo else 0) | (B14_NIGHT if s.night else 0))
    b += b"\0\0"
    b.append(checksum(b))
    return bytes(b)


def parse(b: bytes) -> State:
    assert len(b) == 18 and b[:5] == HEADER and checksum(b[:17]) == b[17]
    assert b[15] == 0 and b[16] == 0, "unmodelled bytes 15/16"
    assert b[5] & ~0x20 == 0 and b[7] & 0xF0 == 0, "unmodelled bits b5/b7"
    return State(
        power=bool(b[5] & 0x20), mode=CODE_MODE[b[6]], temp=16 + (b[7] & 0xF),
        fan=b[9] & 7, vane=(b[9] >> 3) & 7, wide=b[8] >> 4,
        econo=bool(b[14] & B14_ECONO), night=bool(b[14] & B14_NIGHT), clock=b[10],
        b8_lo=b[8] & 0xF, b9_hi=b[9] >> 6,
        b14_base=b[14] & ~(B14_ECONO | B14_NIGHT) & 0xFF, b11_13=bytes(b[11:14]),
    )


# ---- Broadlink -------------------------------------------------------------
TICK_US = 8192 / 269  # Broadlink unit = 269/8192 ms
HDR_MARK, HDR_SPACE, BIT_MARK, ONE_SPACE, ZERO_SPACE = 3450, 1750, 450, 1300, 420
FRAME_GAP, END_GAP = 10000, 100000


def _frame_pulses(data: bytes) -> list[int]:
    p = [HDR_MARK, HDR_SPACE]
    for i in range(len(data) * 8):
        bit = (data[i // 8] >> (i % 8)) & 1
        p += [BIT_MARK, ONE_SPACE if bit else ZERO_SPACE]
    return p + [BIT_MARK]


def pulses_for(frame: bytes) -> list[int]:
    """Full frame sent twice, the format SmartIR uses and the units accept."""
    return _frame_pulses(frame) + [FRAME_GAP] + _frame_pulses(frame) + [END_GAP]


def broadlink_b64(pulses_us: list[int]) -> str:
    body = bytearray()
    for us in pulses_us:
        t = round(us / TICK_US)
        if t < 256:
            body.append(t)
        else:
            body += bytes([0, t >> 8, t & 0xFF])
    pkt = bytearray([0x26, 0x00, len(body) & 0xFF, len(body) >> 8]) + body + b"\x0d\x05"
    return base64.b64encode(bytes(pkt)).decode()


def to_broadlink(s: State) -> str:
    return broadlink_b64(pulses_for(encode(s)))
