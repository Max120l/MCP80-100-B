#!/usr/bin/env python3
"""The vendor's own hard disk boot in the MCP simulator: MCPMON's L reads
XCOMP's boot loader (MSBOOT) from sector 0, the loader switches the ROM
out and loads the system tracks, and XCOMP's BIOS (MSIOS1) signs on. Then
the BIOS's disk entries are called directly: read, write, seeks with seek
verify, both logical drives.

    python3 test_msios.py

Needs only what is published here: MSBOOT.HEX and MSIOS1.HEX from
disk/original-system. The disk is synthetic (xcomp.default_data), and where
CP/M's CCP would be there is a two-byte loop, so no CP/M is needed: the
test calls the BIOS jump table itself.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mcpsim import MCP
from xcomp import XComp, default_data

SYS = os.path.join(HERE, "..", "..", "disk", "original-system")
ROM = open(os.path.join(HERE, "mcpmon_2716.bin"), "rb").read()
MS = 6000                       # T-states per millisecond at 6 MHz
CCP, BIOS = 0xDC00, 0xF200      # the 62K system
fails = 0


def check(name, cond, detail=""):
    global fails
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + detail))
    if not cond:
        fails += 1


def load_hex(path):
    mem = {}
    for line in open(path, "rb").read().split(b"\x1a")[0].decode("ascii").split():
        rec = bytes.fromhex(line[1:])
        if rec[3] == 0:
            addr = (rec[1] << 8) | rec[2]
            for i in range(rec[0]):
                mem[addr + i] = rec[4 + i]
    return mem


boot = load_hex(os.path.join(SYS, "MSBOOT.HEX"))
bios = load_hex(os.path.join(SYS, "MSIOS1.HEX"))
sector0 = bytes(boot.get(a, 0) for a in range(256))
system = bytearray(0x2000)                      # DC00h-FBFFh, the 32 sectors MSBOOT loads
system[0:2] = system[3:5] = b"\x18\xfe"         # where the CCP's two entries are: JR $
for a, v in bios.items():
    system[a - CCP] = v


def disk(c, h, s):
    """sector 0 = the boot loader; the next 32 sectors (head 0 sectors
    1-31, head 1 sector 0) = the system; the rest the model's test data"""
    n = h * 32 + s
    if c == 0 and n == 0:
        return sector0
    if c == 0 and n <= 32:
        return bytes(system[(n - 1) * 256:n * 256])
    return default_data(c, h, s)


s = MCP(ROM)
x = XComp(s.now, data=disk, start_cyl=137)
s.hdc_model = x
s.run()
s.output()

# ---- boot ---------------------------------------------------------------
s.type("L")
for _ in range(400):                            # up to 20 s
    s.ticks(50 * MS)
    if s.m.pc in (CCP, CCP + 3):
        break
out = s.output()
check("L boots MSBOOT and MSIOS to the CCP's entry", s.m.pc in (CCP, CCP + 3), "PC=%04X %r" % (s.m.pc, out[-60:]))
check("the BIOS signs on", "62K MSIOS (16 Meg)" in out and "CP/M Vers 2.2" in out, repr(out))
check("the loader switched the ROM out (port 09h = 01h)", (0x09, 0x01) in s.port_log and s.rom_out)
check("the BIOS is in RAM over the ROM's addresses",
      max(bios) >= 0xF800 and all(s.m.memory[a] == v for a, v in bios.items() if a >= 0xF800))
check("33 sectors read: the boot sector and the 32 of the system",
      [r[2] for r in x.reads] == [bytes([0, 0, 0, 0])] + [bytes([0, 0, n // 32, n % 32]) for n in range(1, 33)]
      and all(r[3] is not None for r in x.reads), repr(x.reads[:3]))
check("nothing written during the boot", x.write_starts == 0)

# port 09h both ways (bit 0 = 0 bringing the ROM back is the simulator's assumption)
s.out(0x09, 0x00)
rom_back = bytes(s.m.memory[0xF800:0x10000]) == ROM.ljust(2048, b"\xff")
s.out(0x09, 0x01)
check("port 09h = 00h brings the ROM back, 01h the RAM with the BIOS still in it",
      rom_back and all(s.m.memory[a] == v for a, v in bios.items() if a >= 0xF800))


# ---- the BIOS's disk entries ----------------------------------------------
def call(n, bc=0, de=0):
    """call entry n of the BIOS jump table; returns (A, HL)"""
    m = s.m
    m.bc, m.de = bc, de
    m.sp = 0xDB00 - 2
    m.memory[0xDB00 - 2] = CCP & 0xFF           # return into the loop at the CCP's entry
    m.memory[0xDB00 - 1] = CCP >> 8
    m.pc = BIOS + 3 * n
    for _ in range(40000):                      # up to 20 s
        s.ticks(MS // 2)
        if m.pc == CCP:
            return m.a, m.hl
    raise RuntimeError("BIOS entry %d did not return, PC=%04X" % (n, m.pc))

SELDSK, SETTRK, SETSEC, SETDMA, READ, WRITE = 9, 10, 11, 12, 13, 14


def rd(drive, track, sector, dma):
    """one 128-byte CP/M sector through the BIOS; CP/M track = cylinder x 4 +
    head within the logical drive, CP/M sector = physical sector x 2 + half"""
    call(SELDSK, bc=drive, de=1)
    call(SETTRK, bc=track)
    call(SETSEC, bc=sector)
    call(SETDMA, bc=dma)
    return call(READ)[0]


a, hl = call(SELDSK, bc=0, de=0)
check("SELDSK A: returns a disk parameter header", hl != 0, "HL=%04X" % hl)

n_seeks = x.seeks
st = rd(0, 2 * 4 + 1, 5, 0x8000)
check("BIOS read, A: track 9 sector 5 = cylinder 2 head 1 sector 2, second half",
      st == 0 and bytes(s.m.memory[0x8000:0x8080]) == default_data(2, 1, 2)[128:], "A=%02X" % st)
check("it sought to cylinder 2 and verified the cylinder",
      x.seeks == n_seeks + 1 and x.cyl == 2 and x.verifies and x.verifies[-1] == (2, 0, bytes([2, 0]), True),
      "%d seeks, cyl %d, %r" % (x.seeks - n_seeks, x.cyl, x.verifies[-1:]))

pattern = bytes((i * 5 + 3) & 0xFF for i in range(128))
s.m.memory[0x8100:0x8180] = pattern
call(SELDSK, bc=0, de=1)
call(SETTRK, bc=2 * 4 + 1)
call(SETSEC, bc=4)
call(SETDMA, bc=0x8100)
st = call(WRITE, bc=1)[0]                       # C = 1: directory write, goes to the disk at once
check("BIOS write of the first half of that sector: one sector written, the other half kept",
      st == 0 and x.writes == [(2, 1, bytes([2, 0, 1, 2]), 2)]
      and x.written.get((2, 1, 2)) == pattern + default_data(2, 1, 2)[128:],
      "A=%02X %r" % (st, x.writes))
check("the write microcode was started once", x.write_starts == 1, str(x.write_starts))

n_seeks = x.seeks
st = rd(1, 0, 0, 0x8200)
check("B: track 0 is cylinder 240: read, seek and verify",
      st == 0 and bytes(s.m.memory[0x8200:0x8280]) == default_data(240, 0, 0)[:128]
      and x.seeks == n_seeks + 1 and x.verifies[-1] == (240, 0, bytes([240, 0]), True),
      "A=%02X %r" % (st, x.verifies[-1:]))

st = rd(0, 2 * 4 + 1, 4, 0x8300)
check("back on A:, the written half reads back from the disk",
      st == 0 and bytes(s.m.memory[0x8300:0x8380]) == pattern and x.cyl == 2, "A=%02X cyl %d" % (st, x.cyl))
check("the BIOS never took the SEEK bit away between seeks (03h each time)",
      x.seeks >= 4 and not any(p == 0x60 and not v & 1 for p, v in s.port_log[s.port_log.index((0x09, 0x01)):]))

# a seek that lands one cylinder off: the verify fails, the BIOS restores and seeks again
x.seek_errors[x.seeks] = 1
n_seeks, n_ver = x.seeks, len(x.verifies)
st = rd(0, 100 * 4 + 3, 63, 0x8400)
ver = [v[3] for v in x.verifies[n_ver:]]
check("a seek landing one cylinder off fails the verify (3 tries), then restore and a good seek",
      st == 0 and bytes(s.m.memory[0x8400:0x8480]) == default_data(100, 3, 31)[128:]
      and ver == [False, False, False, True] and x.cyl == 100 and x.seeks >= n_seeks + 3,
      "A=%02X verifies %r seeks %d cyl %d" % (st, ver, x.seeks - n_seeks, x.cyl))

# a sector that is not there: the BIOS gives up with an error after its retries
x.bad[(5, 0, 7)] = "missing"
n_reads = len(x.reads)
st = rd(0, 5 * 4 + 0, 14, 0x8500)
check("a sector with no header: error after 10 tries", st != 0 and len(x.reads) == n_reads + 10,
      "A=%02X, %d reads" % (st, len(x.reads) - n_reads))

# ---- the model on its own: a write start the ROM's table does not cover ----
y = XComp(lambda: 0)
y.out(0x61, 0x01)
y.out(0x64, 0x01); y.out(0x65, 0xD3); y.out(0x64, 0x09)     # bank 1 at D3h, nothing loaded
check("bank 1 started without the write table: counted, nothing written, never done",
      y.write_starts == 1 and not y.writes and not y.written and not y.inp(0x64) & 1)

print("\n%d failure(s)" % fails)
sys.exit(1 if fails else 0)
