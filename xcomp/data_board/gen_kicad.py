#!/usr/bin/env python3
"""Generate the KiCad 9 schematic of the XCOMP data board from netlist.yaml.

    python gen_kicad.py            write kicad/*.kicad_sch, the project library
                                   and, if kicad-cli is found, verify the result
    python gen_kicad.py --no-verify

Output (all in kicad/):
    xcomp_data_board.kicad_pro / .kicad_sch   project and root sheet (index)
    clock_enable.kicad_sch     the clock and enable paths, laid out by hand
                               (coordinates in clock_enable_sheet() below)
    chips_N.kicad_sch          every other gate and chip, placed in a grid with
                               a net label on each traced pin
    xcomp.kicad_sym            the few symbols KiCad's stock library lacks
    sym-lib-table

Rules the generator keeps:
  * a pin that is on no net in netlist.yaml is left open, never guessed;
  * every wire and label is checked against netlist.yaml, first here, then by
    exporting the netlist with kicad-cli and comparing it net by net.

The stock symbols are read from KiCad's own library folder (KICAD_SYMBOL_DIR,
or the default install path) and embedded in the schematic files, as KiCad
does itself.

Needs Python 3 and PyYAML; kicad-cli 9 for the verification.
"""
import argparse
import copy
import json
import math
import os
import shutil
import subprocess
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import Sym, parse, dump, find, find_all  # noqa: E402
import check_netlist  # noqa: E402

PROJECT = "xcomp_data_board"
OUT = os.path.join(HERE, "kicad")
SCH_VERSION = 20250114
NS = uuid.UUID("5a9c1f0e-7d0b-4c59-9a55-0001785a0001")
DEFAULT_SYMBOL_DIRS = [
    os.environ.get("KICAD_SYMBOL_DIR", ""),
    os.environ.get("KICAD9_SYMBOL_DIR", ""),
    r"C:\Program Files\KiCad\9.0\share\kicad\symbols",
    "/usr/share/kicad/symbols",
    "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols",
]
DEFAULT_CLI = [
    shutil.which("kicad-cli") or "",
    r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe",
]
PAPER = {"A3": (420.0, 297.0), "A2": (594.0, 420.0)}
G = 1.27


def uid(*key):
    return str(uuid.uuid5(NS, "/".join(str(k) for k in key)))


def E(head, *items):
    """Build an s-expression list; the head is a bare token."""
    return [Sym(head)] + list(items)


def r4(v):
    return round(float(v), 4)


def font(size=1.27, *more):
    return E("effects", E("font", E("size", size, size)), *more)


# ---------------------------------------------------------------- symbols
class Pin:
    __slots__ = ("num", "name", "x", "y", "ang", "etype", "unit")

    def __init__(self, num, name, x, y, ang, etype, unit):
        self.num, self.name, self.x, self.y, self.ang, self.etype, self.unit = num, name, x, y, ang, etype, unit


class SymDef:
    """One library symbol, flattened and ready to embed."""

    def __init__(self, lib_id, expr):
        self.lib_id = lib_id
        self.name = lib_id.split(":")[1]
        self.expr = copy.deepcopy(expr)
        self.expr[1] = lib_id
        self.pins = {}
        self.unit_pins = {}
        self.gbox = {}
        common = []
        for sub in find_all(self.expr, "symbol"):
            unit, style = (int(v) for v in sub[1].rsplit("_", 2)[1:])
            if style == 2:
                continue
            pts = self._graphic_points(sub)
            if unit == 0:
                common += pts
            else:
                self.gbox.setdefault(unit, []).extend(pts)
            for p in find_all(sub, "pin"):
                at = find(p, "at")
                pin = Pin(str(find(p, "number")[1]), str(find(p, "name")[1]), float(at[1]), float(at[2]),
                          float(at[3]) if len(at) > 3 else 0.0, str(p[1]), unit)
                if unit == 0:
                    pin.unit = unit = 1
                self.pins[pin.num] = pin
                self.unit_pins.setdefault(unit, []).append(pin)
        self.units = sorted(self.unit_pins)
        for u in self.units:
            pts = self.gbox.get(u, []) + common
            if not pts:
                pts = [(p.x, p.y) for p in self.unit_pins[u]]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            self.gbox[u] = (min(xs), min(ys), max(xs), max(ys))

    @staticmethod
    def _graphic_points(sub):
        pts = []
        for g in sub:
            if not isinstance(g, list):
                continue
            if g[0] in ("rectangle", "arc", "polyline", "circle", "bezier"):
                for key in ("start", "end", "mid", "center"):
                    e = find(g, key)
                    if e:
                        pts.append((float(e[1]), float(e[2])))
                pl = find(g, "pts")
                if pl:
                    pts += [(float(e[1]), float(e[2])) for e in find_all(pl, "xy")]
        return pts


class Library:
    def __init__(self, symbol_dir, custom):
        self.dir = symbol_dir
        self.custom = custom          # name -> expr for the project library
        self.files = {}
        self.cache = {}

    def get(self, lib_id):
        if lib_id in self.cache:
            return self.cache[lib_id]
        lib, name = lib_id.split(":")
        if lib == "xcomp":
            expr = self.custom[name]
        else:
            if lib not in self.files:
                path = os.path.join(self.dir, lib + ".kicad_sym")
                with open(path, encoding="utf-8") as f:
                    self.files[lib] = {s[1]: s for s in find_all(parse(f.read()), "symbol")}
            expr = self.files[lib][name]
            ext = find(expr, "extends")
            if ext:                   # flatten a derived symbol, as KiCad does when it embeds one
                parent = self.files[lib][ext[1]]
                flat = [Sym("symbol"), name]
                flat += [e for e in parent[2:] if isinstance(e, list) and e[0] not in ("property", "symbol")]
                own = {p[1] for p in find_all(expr, "property")}
                flat += find_all(expr, "property")
                flat += [p for p in find_all(parent, "property") if p[1] not in own]
                for sub in find_all(parent, "symbol"):
                    sub = copy.deepcopy(sub)
                    sub[1] = name + sub[1][len(ext[1]):]
                    flat.append(sub)
                expr = flat
        self.cache[lib_id] = SymDef(lib_id, expr)
        return self.cache[lib_id]


def box_symbol(name, desc, left, right, top=(), bottom=(), half_width=7.62):
    """A plain rectangle symbol. Pin lists hold (number, name, type) or None for a gap."""
    rows = max(len(left), len(right))
    y_top = (rows - 1) * 2.54 / 2.0
    y_top = math.ceil(y_top / 2.54) * 2.54
    body_top = y_top + 2.54
    body_bot = y_top - (rows - 1) * 2.54 - 2.54
    pins = []

    def pin(num, pname, etype, x, y, ang):
        style = "inverted" if etype.endswith("!") else "line"
        etype = etype.rstrip("!")
        return E("pin", Sym(etype), Sym(style), E("at", r4(x), r4(y), ang), E("length", 5.08),
                 E("name", pname, font()), E("number", str(num), font()))

    for i, p in enumerate(left):
        if p:
            pins.append(pin(p[0], p[1], p[2], -half_width - 5.08, y_top - i * 2.54, 0))
    for i, p in enumerate(right):
        if p:
            pins.append(pin(p[0], p[1], p[2], half_width + 5.08, y_top - i * 2.54, 180))
    for i, p in enumerate(top):
        pins.append(pin(p[0], p[1], p[2], (i - (len(top) - 1) / 2.0) * 5.08, body_top + 5.08, 270))
    for i, p in enumerate(bottom):
        pins.append(pin(p[0], p[1], p[2], (i - (len(bottom) - 1) / 2.0) * 5.08, body_bot - 5.08, 90))

    def prop(key, value, y, hide=False):
        eff = font(1.27, E("hide", Sym("yes"))) if hide else font()
        return E("property", key, value, E("at", 0, r4(y), 0), eff)

    return [Sym("symbol"), name,
            E("pin_names", E("offset", 1.016)),
            E("exclude_from_sim", Sym("no")), E("in_bom", Sym("yes")), E("on_board", Sym("yes")),
            prop("Reference", "U", body_top + 1.27), prop("Value", name, body_bot - 1.27),
            prop("Footprint", "", 0, True), prop("Datasheet", "", 0, True), prop("Description", desc, 0, True),
            [Sym("symbol"), name + "_0_1",
             E("rectangle", E("start", -half_width, r4(body_top)), E("end", half_width, r4(body_bot)),
               E("stroke", E("width", 0.254), E("type", Sym("default"))), E("fill", E("type", Sym("background"))))],
            [Sym("symbol"), name + "_1_1"] + pins]


def custom_symbols():
    i, o, t, pw, pa = "input", "output", "tri_state", "power_in", "passive"
    syms = {}
    syms["74S64"] = box_symbol(
        "74S64", "4-2-3-2 AND-OR-INVERT: Y = not(A.B.C.D + E.F + G.H.I + J.K)",
        [(1, "A", i), (11, "B", i), (12, "C", i), (13, "D", i), None, (2, "E", i), (3, "F", i), None,
         (4, "G", i), (5, "H", i), (6, "I", i), None, (9, "J", i), (10, "K", i)],
        [None] * 6 + [(8, "Y", o + "!")], [(14, "VCC", pw)], [(7, "GND", pw)])
    syms["74S201"] = box_symbol(
        "74S201", "256 x 1 static RAM, three-state inverted output (pin names not checked against a data sheet)",
        [(1, "A0", i), (2, "A1", i), (7, "A2", i), (9, "A3", i), (10, "A4", i), (11, "A5", i), (14, "A6", i), (15, "A7", i),
         None, (13, "D", i), (12, "~{W}", i), None, (3, "~{S1}", i), (4, "~{S2}", i), (5, "~{S3}", i)],
        [None] * 9 + [(6, "~{Q}", t)], [(16, "VCC", pw)], [(8, "GND", pw)])
    syms["TMS2147H"] = box_symbol(
        "TMS2147H", "4096 x 1 static RAM, 2147 pinout (pin names not checked against a data sheet)",
        [(1, "A0", i), (2, "A1", i), (3, "A2", i), (4, "A3", i), (5, "A4", i), (6, "A5", i), (17, "A6", i), (16, "A7", i),
         (15, "A8", i), (14, "A9", i), (13, "A10", i), (12, "A11", i), None, (11, "D", i), (8, "~{W}", i), (10, "~{S}", i)],
        [None] * 13 + [(7, "Q", t)], [(18, "VCC", pw)], [(9, "GND", pw)])
    syms["UNREAD14"] = box_symbol(
        "UNREAD14", "14-pin part, marking not read",
        [(n, "?", pa) for n in (1, 2, 3, 4, 5, 6)], [(n, "?", pa) for n in (13, 12, 11, 10, 9, 8)],
        [(14, "VCC", pw)], [(7, "GND", pw)])
    syms["S100_DATA_BOARD"] = box_symbol(
        "S100_DATA_BOARD", "S-100 edge connector, only the fingers this board uses",
        [(1, "+8V", pa), (51, "+8V", pa), None, (36, "DO0", pa), (35, "DO1", pa), (88, "DO2", pa), (89, "DO3", pa),
         (38, "DO4", pa), (39, "DO5", pa), (40, "DO6", pa), (90, "DO7", pa)],
        [(95, "DI0", pa), (94, "DI1", pa), (41, "DI2", pa), (42, "DI3", pa), (91, "DI4", pa), (92, "DI5", pa),
         (93, "DI6", pa), (43, "DI7", pa), None, (4, "~{VI0}", pa), (5, "~{VI1}", pa), (6, "~{VI2}", pa), (7, "~{VI3}", pa),
         (8, "~{VI4}", pa), (9, "~{VI5}", pa), (10, "~{VI6}", pa), (11, "~{VI7}", pa)],
        [], [(50, "GND", pa), (100, "GND", pa)])
    return syms


KICAD_TYPE = {  # parts.yaml direction -> acceptable KiCad pin types
    "in": {"input", "power_in"}, "out": {"output"}, "oc": {"open_collector"}, "tri": {"tri_state"},
    "pwr": {"power_in", "power_out", "passive"}, "gnd": {"power_in", "passive"}, "nc": {"no_connect", "input", "passive"},
    "pas": {"passive"}, "cin": {"passive"}, "cout": {"passive"},
}


# ------------------------------------------------------------------ sheets
class Design:
    def __init__(self, nl, lib):
        self.nl, self.lib = nl, lib
        self.root_uuid = uid("root")
        self.sheets = []
        self.placed = {}              # (ref, unit) -> sheet name
        self.pwr_count = 0
        self.problems = []

    def symdef(self, ref):
        if ref in self.nl.components:
            return self.lib.get(self.nl.parts[self.nl.components[ref][1]]["kicad"])
        raise KeyError(ref)

    def value(self, ref):
        kind, typ = self.nl.components[ref]
        if kind == "passives":
            return str(self.nl.doc["passives"][ref].get("value", typ))
        if kind == "connectors":
            return {"P1": "S-100 edge", "P2": "ribbon to interface board"}.get(ref, typ)
        return "? (unread)" if typ == "UNREAD14" else typ

    def check_parts_against_library(self):
        for ref in self.nl.components:
            typ = self.nl.components[ref][1]
            table = self.nl.parts[typ]["pins"]
            sd = self.symdef(ref)
            # a stock symbol may leave out pins with no internal connection
            if set(str(n) for n, v in table.items() if v[1] != "nc") - set(sd.pins) or set(sd.pins) - set(str(n) for n in table):
                self.problems.append("%s (%s): pin numbers differ from symbol %s" % (ref, typ, sd.lib_id))
                continue
            for num, (_, direction) in table.items():
                if str(num) in sd.pins and sd.pins[str(num)].etype not in KICAD_TYPE[direction]:
                    self.problems.append("%s (%s) pin %s: parts.yaml says %s, symbol %s says %s"
                                         % (ref, typ, num, direction, sd.lib_id, sd.pins[str(num)].etype))


class Sheet:
    def __init__(self, design, name, title, page, paper="A3", comment=""):
        self.d, self.name, self.title, self.page, self.paper = design, name, title, page, paper
        self.comment = comment
        self.sym_uuid = uid("sheetsym", name)
        self.items = []               # ready s-expressions (symbols, text)
        self.segments = []            # (x1, y1, x2, y2, style)
        self.anchors = {}             # (x, y) -> list of ("pin", name) / ("label", net) / ("power", net)
        self.pinpos = {}              # 'F4-8' -> (x, y, outward dx, dy)
        self.used = set()
        design.sheets.append(self)

    # -- geometry
    @staticmethod
    def _xf(px, py, ang):
        a = math.radians(ang)
        c, s = round(math.cos(a)), round(math.sin(a))
        return px * c - py * s, px * s + py * c

    def place(self, ref, unit, x, y, angle=0, ref_at=None, val_at=None):
        d = self.d
        if (ref, unit) in d.placed:
            raise ValueError("%s unit %s is already on sheet %s" % (ref, unit, d.placed[(ref, unit)]))
        d.placed[(ref, unit)] = self.name
        sd = d.symdef(ref)
        self.used.add(sd.lib_id)
        x, y = r4(x), r4(y)
        has_top = False
        for p in sd.unit_pins[unit]:
            dx, dy = self._xf(p.x, p.y, angle)
            ox, oy = self._xf(-math.cos(math.radians(p.ang)), -math.sin(math.radians(p.ang)), angle)
            pos = (r4(x + dx), r4(y - dy))
            out = (round(ox), round(-oy))
            self.pinpos["%s-%s" % (ref, p.num)] = pos + out
            self.anchors.setdefault(pos, []).append(("pin", "%s-%s" % (ref, p.num)))
            has_top = has_top or out == (0, -1)
        gx0, gy0, gx1, gy1 = sd.gbox[unit]
        if angle in (90, 270):
            gx0, gy0, gx1, gy1 = -gy1, gx0, -gy0, gx1 if angle == 90 else (gy0, -gx1, gy1, -gx0)[3]
        passive = d.nl.components[ref][0] == "passives"
        if angle in (90, 270):
            auto_ref, auto_val = (x, y - 2.6, "c"), (x, y + 2.6, "c")
        elif passive:
            auto_ref, auto_val = (x + 2.4, y - 1.3, "l"), (x + 2.4, y + 1.3, "l")
        elif (gx1 - gx0) > 11:
            auto_ref, auto_val = (x + gx0, y - gy1 - 1.0, "l"), (x + gx1, y - gy0 + 1.3, "r")
        elif has_top:
            auto_ref, auto_val = (x + gx0 - 0.6, y - gy1 - 1.0, "r"), (x + gx1 + 0.6, y - gy1 - 1.0, "l")
        else:
            auto_ref, auto_val = (x, y - gy1 - 1.4, "c"), (x, y - gy0 + 1.4, "c")
        ref_at = ref_at or auto_ref
        val_at = val_at or auto_val

        def prop(key, value, at, hide=False):
            eff = [E("font", E("size", 1.27, 1.27))]
            if at[2] == "l":
                eff.append(E("justify", Sym("left")))
            elif at[2] == "r":
                eff.append(E("justify", Sym("right")))
            if hide:
                eff.append(E("hide", Sym("yes")))
            return E("property", key, value, E("at", r4(at[0]), r4(at[1]), angle if angle in (90, 270) else 0),
                     [Sym("effects")] + eff)

        path = "/%s/%s" % (d.root_uuid, self.sym_uuid)
        sym = E("symbol", E("lib_id", sd.lib_id), E("at", x, y, angle), E("unit", unit),
                E("exclude_from_sim", Sym("no")), E("in_bom", Sym("yes")), E("on_board", Sym("yes")), E("dnp", Sym("no")),
                E("uuid", uid("sym", ref, unit)),
                prop("Reference", ref, ref_at), prop("Value", d.value(ref), val_at),
                prop("Footprint", "", (x, y, "c"), True), prop("Datasheet", "", (x, y, "c"), True),
                prop("Description", d.nl.parts[d.nl.components[ref][1]].get("desc", ""), (x, y, "c"), True))
        for p in sd.unit_pins[unit]:
            sym.append(E("pin", p.num, E("uuid", uid("pin", ref, p.num))))
        sym.append(E("instances", E("project", PROJECT, E("path", path, E("reference", ref), E("unit", unit)))))
        self.items.append(sym)

    def place_pin(self, pin, x, y, angle=0, **kw):
        """Place the unit that holds `pin` (e.g. 'F4-8')."""
        ref, num = pin.split("-")
        self.place(ref, self.d.symdef(ref).pins[num].unit, x, y, angle, **kw)

    def P(self, pin):
        return self.pinpos[pin][:2]

    # -- drawing
    def wire(self, pts, how="meter"):
        pts = [(r4(x), r4(y)) for x, y in pts]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if (x1, y1) == (x2, y2):
                continue
            if x1 != x2 and y1 != y2:
                raise ValueError("%s: diagonal wire %s -> %s" % (self.name, (x1, y1), (x2, y2)))
            self.segments.append((x1, y1, x2, y2, how))

    def hv(self, a, b, how="meter"):
        """Wire from point a horizontally, then vertically, to point b."""
        self.wire([a, (b[0], a[1]), b], how)

    def vh(self, a, b, how="meter"):
        self.wire([a, (a[0], b[1]), b], how)

    def hvh(self, a, b, mid_x, how="meter"):
        self.wire([a, (mid_x, a[1]), (mid_x, b[1]), b], how)

    def glabel(self, net, x, y, angle=0, shape="passive"):
        x, y = r4(x), r4(y)
        just = "left" if angle in (0, 90) else "right"
        self.items.append(E("global_label", net, E("shape", Sym(shape)), E("at", x, y, angle),
                            font(1.27, E("justify", Sym(just))), E("uuid", uid("glabel", self.name, net, x, y)),
                            E("property", "Intersheetrefs", "${INTERSHEET_REFS}", E("at", x, y, 0),
                              font(1.27, E("hide", Sym("yes"))))))
        self.anchors.setdefault((x, y), []).append(("label", net))

    def label_pin(self, pin, net=None, lead=0.0, how="meter"):
        """Global label on a pin, pointing away from the symbol body."""
        x, y, ox, oy = self.pinpos[pin]
        net = net or self.d.nl.pin_net[pin]
        angle = {(-1, 0): 180, (1, 0): 0, (0, -1): 90, (0, 1): 270}[(ox, oy)]
        if lead:
            self.wire([(x, y), (x + ox * lead, y + oy * lead)], how)
            x, y = x + ox * lead, y + oy * lead
        self.glabel(net, x, y, angle)

    def power(self, pin=None, at=None, net=None, flag=False):
        """Power symbol on a supply pin (short lead if the pin does not face the right way)."""
        d = self.d
        if pin:
            x, y, ox, oy = self.pinpos[pin]
            net = net or d.nl.pin_net[pin]
            want = (0, -1) if net != "GND" else (0, 1)
            ref, num = pin.split("-")
            is_supply_pin = d.symdef(ref).pins[num].etype in ("power_in", "power_out")
            if (ox, oy) != want and (oy != 0 or d.nl.components[ref][0] != "chips" or not is_supply_pin):
                self.label_pin(pin, net)      # a supply symbol would sit upside down or pile up: use a label
                return
            if (ox, oy) != want:
                x2, y2 = x + ox * 2.54, y + oy * 2.54
                x3, y3 = x2, y2 + want[1] * 2.54
                self.wire([(x, y), (x2, y2), (x3, y3)])
                x, y = x3, y3
        else:
            x, y = at
        x, y = r4(x), r4(y)
        lib_id = {"VCC": "power:VCC", "GND": "power:GND", "+8V": "power:+8V"}[net]
        if flag:
            lib_id = "power:PWR_FLAG"
        self.d.lib.get(lib_id)
        self.used.add(lib_id)
        d.pwr_count += 1
        ref = ("#FLG%03d" if flag else "#PWR%03d") % d.pwr_count
        value = "PWR_FLAG" if flag else lib_id.split(":")[1]
        path = "/%s/%s" % (d.root_uuid, self.sym_uuid)
        hide = font(1.27, E("hide", Sym("yes")))
        dy = 3.6 if net == "GND" and not flag else -3.6
        self.items.append(E(
            "symbol", E("lib_id", lib_id), E("at", x, y, 0), E("unit", 1),
            E("exclude_from_sim", Sym("no")), E("in_bom", Sym("yes")), E("on_board", Sym("yes")), E("dnp", Sym("no")),
            E("uuid", uid("pwr", self.name, ref)),
            E("property", "Reference", ref, E("at", x, y, 0), hide),
            E("property", "Value", value, E("at", x, r4(y + dy), 0), font(1.0)),
            E("property", "Footprint", "", E("at", x, y, 0), hide), E("property", "Datasheet", "", E("at", x, y, 0), hide),
            E("property", "Description", "", E("at", x, y, 0), hide),
            E("pin", "1", E("uuid", uid("pwrpin", self.name, ref))),
            E("instances", E("project", PROJECT, E("path", path, E("reference", ref), E("unit", 1))))))
        if not flag:
            self.anchors.setdefault((x, y), []).append(("power", net))
        else:
            self.anchors.setdefault((x, y), []).append(("flag", net))

    def text(self, s, x, y, size=1.27, bold=False):
        f = E("font", E("size", size, size))
        if bold:
            f.append(E("bold", Sym("yes")))
        self.items.append(E("text", s, E("exclude_from_sim", Sym("no")), E("at", r4(x), r4(y), 0),
                            E("effects", f, E("justify", Sym("left"), Sym("top"))), E("uuid", uid("text", self.name, x, y, s[:20]))))

    # -- finishing
    def _split(self):
        pts = set(self.anchors)
        for x1, y1, x2, y2, _ in self.segments:
            pts.add((x1, y1))
            pts.add((x2, y2))
        out = []
        for x1, y1, x2, y2, how in self.segments:
            if x1 == x2:
                inner = sorted(p[1] for p in pts if p[0] == x1 and min(y1, y2) < p[1] < max(y1, y2))
                ys = [min(y1, y2)] + inner + [max(y1, y2)]
                out += [(x1, a, x1, b, how) for a, b in zip(ys, ys[1:])]
            else:
                inner = sorted(p[0] for p in pts if p[1] == y1 and min(x1, x2) < p[0] < max(x1, x2))
                xs = [min(x1, x2)] + inner + [max(x1, x2)]
                out += [(a, y1, b, y1, how) for a, b in zip(xs, xs[1:])]
        return sorted(set(out))

    def finish(self):
        """Split wires at T points, add junctions, and check every wired group against the netlist."""
        nl = self.d.nl
        segs = self._split()
        ends = {}
        parent = {}

        def root(p):
            while parent.setdefault(p, p) != p:
                parent[p] = parent[parent[p]]
                p = parent[p]
            return p

        for x1, y1, x2, y2, _ in segs:
            a, b = (x1, y1), (x2, y2)
            ends[a] = ends.get(a, 0) + 1
            ends[b] = ends.get(b, 0) + 1
            parent[root(a)] = root(b)
        junctions = [p for p, n in ends.items() if n >= 3 or (n == 2 and p in self.anchors)]
        groups = {}
        for p, things in self.anchors.items():
            groups.setdefault(root(p), []).extend(things)
        for things in groups.values():
            nets = set()
            for kind, name in things:
                if kind == "pin":
                    nets.add(nl.pin_net.get(name, "(untraced %s)" % name))
                elif kind in ("label", "power"):
                    nets.add(name)
            if len(nets) > 1:
                self.d.problems.append("sheet %s: one wire group joins %s (%s)" % (
                    self.name, " / ".join(sorted(nets)), " ".join(n for k, n in things if k == "pin")))
        for pin, pos in sorted(self.pinpos.items()):
            if pin in nl.no_connect:
                self.items.append(E("no_connect", E("at", pos[0], pos[1]), E("uuid", uid("nc", self.name, pin))))
        style = {"photo": "dash", "drawing": "dash_dot", "inferred": "dot"}
        for x1, y1, x2, y2, how in segs:
            self.items.append(E("wire", E("pts", E("xy", x1, y1), E("xy", x2, y2)),
                                E("stroke", E("width", 0), E("type", Sym(style.get(how, "default")))),
                                E("uuid", uid("wire", self.name, x1, y1, x2, y2))))
        for x, y in sorted(junctions):
            self.items.append(E("junction", E("at", x, y), E("diameter", 0), E("color", 0, 0, 0, 0),
                                E("uuid", uid("junction", self.name, x, y))))

    def sexpr(self):
        d = self.d
        libsyms = [Sym("lib_symbols")] + [d.lib.get(i).expr for i in sorted(self.used)]
        return E("kicad_sch", E("version", SCH_VERSION), E("generator", "eeschema"), E("generator_version", "9.0"),
                 E("uuid", uid("sheetfile", self.name)), E("paper", self.paper),
                 E("title_block", E("title", self.title), E("date", str(d.nl.doc["board"]["netlist_date"])),
                   E("rev", "netlist %s" % d.nl.doc["board"]["netlist_date"]), E("company", "XCOMP XS data board 001785-1 (reverse engineered)"),
                   E("comment", 1, self.comment)),
                 libsyms, *self.items, E("embedded_fonts", Sym("no")))


# --------------------------------------------------- hand-arranged sheet
def clock_enable_sheet(d):
    """The clock and enable paths. Every coordinate here was chosen by hand.

    Solid wires were beeped with a meter; dashed wires were only followed on
    the board photographs. Pins with nothing on them are not traced yet.
    """
    s = Sheet(d, "clock_enable", "Clock paths and register clock", 2,
              comment="solid = meter, dashed = photo only, open pin = not traced")
    T1, TE, TF, TC, T2 = 139.7, 147.32, 154.94, 167.64, 238.76   # trunks: BITCLK, ENABLE, F4_6, counter clear, BITCLK (right)

    # --- disk clock in, read-mode flag, gate, bit clock driver
    s.place_pin("F5-4", 58.42, 50.8)
    s.place_pin("G3-11", 91.44, 50.8)
    s.place_pin("F4-8", 121.92, 53.34)
    s.glabel("DCLK", 30.48, 50.8, 180, "input")
    s.wire([(30.48, 50.8), s.P("F5-4")])
    s.wire([(35.56, 50.8), (35.56, 73.66), (78.74, 73.66), (78.74, s.P("G3-13")[1]), s.P("G3-13")])
    s.label_pin("F5-2")
    s.label_pin("F5-3")
    s.label_pin("F5-1")
    s.wire([s.P("F5-6"), s.P("G3-12")])
    s.wire([s.P("G3-11"), s.P("F4-9")])
    s.wire([s.P("F4-8"), (T1, s.P("F4-8")[1])])
    s.text("DCLK: 5 MHz from the data\nseparator, ribbon P2 pin 21", 14, 41.5)
    s.text("F5 flip-flop 1, clocked by DCLK. J and clear/ = E4 Q1, K/ tied high:\n"
           "Q goes low at once when E4 Q1 goes low, high at the next DCLK rising\n"
           "edge after it returns. Q high = read: the disk clock passes G3 gate 4.", 49, 24, 1.1)
    s.text("F4-10 = pulse shaper (below),\nF4-11 = ADR/ (CPU write of the\nbuffer address, port BASE+5)", 112, 61, 1.1)
    s.text("BITCLK", 131.5, 49.5, 1.5, True)

    # --- G3 gates 1-3: the write-mode pulse shaper
    s.place_pin("G3-6", 48.26, 93.98)
    s.place_pin("G3-3", 73.66, 91.44)
    s.place("R1", 1, 91.44, 91.44, 90)
    s.place("CX2", 1, 101.6, 99.06, ref_at=(99.6, 97.8, "r"), val_at=(99.6, 100.4, "r"))
    s.place_pin("G3-8", 116.84, 91.44)
    s.wire([s.P("G3-6"), s.P("G3-2")])
    f410, f411, g31 = s.P("F4-10"), s.P("F4-11"), s.P("G3-1")
    s.wire([(60.96, s.P("G3-6")[1]), (60.96, 78.74), (109.22, 78.74), (109.22, f410[1]), f410])
    s.wire([f411, (106.68, f411[1]), (106.68, 81.28), (63.5, 81.28), (63.5, g31[1]), g31])
    s.wire([(63.5, 81.28), (55.88, 81.28)])
    s.glabel("ADR_N", 55.88, 81.28, 180)
    s.wire([s.P("G3-3"), s.P("R1-1")])
    s.wire([s.P("R1-2"), (101.6, 91.44), (105.41, 91.44)])
    s.wire([(101.6, 91.44), s.P("CX2-1")])
    s.wire([(105.41, 91.44), (105.41, s.P("G3-9")[1]), s.P("G3-9")])
    s.wire([(105.41, 91.44), (105.41, s.P("G3-10")[1]), s.P("G3-10")])
    s.wire([s.P("G3-8"), (127.0, 91.44), (127.0, 111.76), (35.56, 111.76), (35.56, s.P("G3-5")[1]), s.P("G3-5")])
    s.power("CX2-2")
    s.text("G3 gates 1-3: pulse shaper (three inversions round a loop with an RC in it).\n"
           "Scope: G3-6 flat high in a read; in write mode a ~65 ns low pulse per bit.\n"
           "Its output G3-6 is F4-10; G3-1 is ADR/. G3-4 (its enable) = E4-3, word bit 6 inverted.", 30, 114.5, 1.1)
    s.label_pin("G3-4")

    # --- the three address counters
    for ref, y in (("B2", 40.64), ("C2", 96.52), ("D2", 152.4)):
        s.place(ref, 1, 190.5, y)
        s.power(ref + "-16")
        s.power(ref + "-8")
        s.wire([(T1, s.P(ref + "-2")[1]), s.P(ref + "-2")])
        s.wire([(TE, s.P(ref + "-7")[1]), s.P(ref + "-7")])
        s.wire([(TC, s.P(ref + "-1")[1]), s.P(ref + "-1")])
    s.wire([(TC, s.P("B2-1")[1]), (TC, s.P("D2-1")[1])])
    s.wire([(TC, s.P("D2-1")[1]), (TC, 177.8), (172.72, 177.8)])
    s.glabel("TIED_UP", 172.72, 177.8, 0)
    TL = 160.02
    s.wire([(TE, s.P("B2-10")[1]), s.P("B2-10")])
    for n in (3, 4, 5, 6):
        s.power("B2-%d" % n)
    c10, d15 = s.P("C2-10"), s.P("D2-15")
    s.wire([c10, (172.72, c10[1]), (172.72, 124.46), (218.44, 124.46), (218.44, d15[1]), d15])
    for pin in ("D2-14", "D2-13", "D2-12", "D2-11", "C2-14", "C2-13", "C2-12", "C2-11"):
        s.label_pin(pin)
    for pin in ("D2-3", "D2-4", "D2-5", "D2-6", "C2-3", "C2-4", "C2-5", "C2-6"):
        s.label_pin(pin)
    for ref in ("B2", "C2", "D2"):
        s.wire([(TL, s.P(ref + "-9")[1]), s.P(ref + "-9")])
    s.wire([(TL, 30.48), (TL, s.P("D2-9")[1])])
    s.glabel("CTR_LOAD_N", TL, 30.48, 90)
    s.wire([(TF, s.P("D2-10")[1]), s.P("D2-10")])
    s.text("B2 counts the bits of a byte (it loads 0);\nD2 (low nibble) and C2 (high nibble) hold\nthe byte address, loaded from latch D1.\nENP of all three and ENT of B2 = ENABLE;\nENT of D2 = F4_6 = B2 Q0.Q1.Q2\n(bit 7 of the byte).\nLOAD/ of all three = A3-8\n(sheet 3).", 208, 62, 1.1)
    s.text("the counters' clear inputs are tied high\n(pull-up net shared with other unused inputs)", 172.72, 181.6, 1.0)

    # --- F4_6 and ENABLE are made on the sequencer sheet
    s.glabel("F4_6", 127.0, 142.24, 180, "input")
    s.wire([(127.0, 142.24), (TF, 142.24), (TF, s.P("D2-10")[1])])
    s.glabel("ENABLE", 127.0, 193.04, 180, "input")
    s.wire([(127.0, 193.04), (TE, 193.04)])
    s.text("F4_6 (last bit of the word) and ENABLE (count enable,\noutput of D5) are made on sheet 3", 60, 196.5, 1.1)

    # --- trunks
    s.wire([(T1, s.P("B2-2")[1]), (T1, 256.54)])
    s.wire([(TE, s.P("B2-7")[1]), (TE, 247.65)])

    # --- the gates round the register clock
    s.place_pin("B4-6", 203.2, 195.58)
    s.place_pin("C4-12", 175.26, 213.36)
    s.place_pin("B4-8", 203.2, 218.44)
    s.place_pin("A4-6", 175.26, 243.84)
    s.place_pin("B4-3", 203.2, 246.38)
    s.wire([(T1, s.P("B4-5")[1]), s.P("B4-5")])
    s.label_pin("B4-6", lead=2.54)
    s.label_pin("B4-4")
    s.wire([(TE, s.P("C4-13")[1]), s.P("C4-13")])
    s.hvh(s.P("C4-12"), s.P("B4-9"), 187.96, "photo")
    s.wire([(T1, s.P("B4-10")[1]), s.P("B4-10")])
    s.wire([(TE, s.P("A4-5")[1]), s.P("A4-5")])
    s.wire([(TF, s.P("D2-10")[1]), (TF, s.P("A4-2")[1]), s.P("A4-2")])
    s.label_pin("A4-1")
    s.label_pin("A4-4")
    s.wire([s.P("A4-6"), s.P("B4-1")])
    s.wire([(T1, 256.54), (190.5, 256.54), (190.5, s.P("B4-2")[1]), s.P("B4-2")])
    s.label_pin("B4-3", lead=2.54)
    s.label_pin("B4-8", lead=2.54)
    s.text("clock of shift register H2:\nruns only while ENABLE is high", 222, 221.5, 1.0)
    s.text("write pulse of both RAMs (B1-12, C3-8)\nand clock of shift register E2", 213.5, 199.2, 1.0)
    s.text("REGCLK = A4_6 OR BITCLK: one low pulse per\n8 bits, loads E4 and H3 on its rising edge", 222, 249, 1.1)
    s.text("(photo)", 181, 209.5, 1.0)
    s.text("unused pin 3 of A4\nis tied to pin 4", 150, 250.5, 1.0)

    # --- the other bit clock loads
    s.wire([(T1, 180.34), (T2, 180.34)])
    col = 266.7
    for pin, y in (("D3-4", 38.1), ("D3-12", 73.66), ("C5-12", 109.22), ("F5-12", 144.78)):
        s.place_pin(pin, col, y)
        s.wire([(T2, s.P(pin)[1]), s.P(pin)])
    for pin, y in (("G5-8", 185.42), ("H5-8", 226.06)):
        ref = pin.split("-")[0]
        s.place(ref, 1, 269.24, y)
        s.wire([(T2, s.P(pin)[1]), s.P(pin)])
        s.power(ref + "-14")
        s.power(ref + "-7")
    s.wire([(T2, s.P("D3-4")[1]), (T2, s.P("H5-8")[1])])
    s.label_pin("C5-14")
    s.label_pin("D3-3")
    s.label_pin("C5-10")
    s.label_pin("C5-11")
    s.label_pin("F5-9")
    for pin in ("D3-2", "D3-14", "D3-6", "D3-10", "C5-13", "C5-9", "F5-14", "F5-13", "B2-14", "B2-13", "B2-12", "C2-15"):
        s.label_pin(pin)
    s.power("C5-15")
    s.power("F5-15")
    for pin in ("D3-1", "D3-15"):
        px, py = s.P(pin)
        s.wire([(px, py), (px + 5.08, py)])
        s.glabel("WFSCT_N", px + 5.08, py, 0)
    for pin in ("G5-9", "G5-1", "G5-2", "H5-9", "G5-13", "H5-1", "H5-2", "H5-13"):
        s.label_pin(pin)
    for pin in ("G5-3", "G5-4", "G5-5"):
        s.label_pin(pin)
    s.label_pin("D3-13")
    s.label_pin("F5-11")
    s.label_pin("F5-10")
    s.text("the twelve inputs on BITCLK:\nB2-2 C2-2 D2-2 (counters)\nD3-4 D3-12 C5-12 F5-12 (flip-flops)\n"
           "G5-8 H5-8 (shift registers)\nB4-2 B4-5 B4-10 (OR gates)", 288, 22, 1.1)

    # --- the word register that holds WRITE GATE, and H3
    s.place("E4", 1, 345.44, 99.06)
    s.power("E4-16")
    s.power("E4-8")
    for pin in ("E4-9", "E4-11", "E4-6", "E4-2", "E4-1", "E4-4", "E4-5", "E4-12", "E4-3", "E4-7"):
        s.label_pin(pin)
    s.text("E4: per-word register.\nQ2/ (pin 11) = WG/, the drive's write gate;\nQ1/ (pin 6) = RG/. Their D inputs are taps\n"
           "of the word shift register H2: D0 = word bit 6,\nD1 = bit 5 (read gate), D2 = bit 4 (write gate).", 330, 128.5, 1.1)
    s.text("What goes wrong (see troubleshooting.md). When a wait is released ENABLE should\n"
           "rise once. At a fault it drops again for half a bit and comes back right at the\n"
           "next BITCLK rising edge (scope). ENABLE is an input of the register clock gate\n"
           "(A4, B4) and the counters' count enable, so, by the wiring: the first REGCLK\n"
           "pulse is cut short, the counters miss that edge, a second REGCLK follows one bit\n"
           "later, and E4 loads a word that is only one bit into the shift register: WRITE\n"
           "GATE for one word (1.6 us) in the middle of a read. Which term of D5 (sheet 3)\n"
           "makes ENABLE drop is not known yet.", 14, 236, 1.3)
    s.text("XCOMP XS data board: clock paths and register clock", 14, 12, 2.5, True)
    s.finish()
    return s


def sequencer_sheet(d):
    """Function decoder, the ENABLE gate with its four terms, the DONE flip-flop.

    Hand-chosen coordinates, like the clock sheet. Everything on it was beeped
    on 2026-12-02 unless a note says otherwise.
    """
    s = Sheet(d, "sequencer", "Function decoder, ENABLE gate, DONE", 3,
              comment="solid = meter, dashed = photo, open pin = not traced, X = swept, nothing on it")

    # --- H3 (function nibble of the word) and the decoder H4
    s.place("H3", 1, 50.8, 99.06)
    s.place("H4", 1, 109.22, 99.06)
    for pin in ("H3-16", "H3-8", "H4-16", "H4-8"):
        s.power(pin)
    for pin in ("H3-9", "H3-1", "H3-4", "H3-5", "H3-12", "H3-13"):
        s.label_pin(pin)
    s.hvh(s.P("H3-7"), s.P("H4-1"), 83.82)
    s.hvh(s.P("H3-15"), s.P("H4-2"), 86.36)
    s.hvh(s.P("H3-10"), s.P("H4-3"), 88.9)
    q1, e3 = s.P("H3-2"), s.P("H4-6")
    s.wire([q1, (73.66, q1[1]), (73.66, 114.3), (91.44, 114.3), (91.44, e3[1]), e3])
    e2, e1 = s.P("H4-5"), s.P("H4-4")
    s.wire([e2, (93.98, e2[1]), (93.98, e1[1]), e1])
    s.wire([(93.98, e1[1]), (93.98, 121.92)])
    s.glabel("F5_Q2_N", 93.98, 121.92, 270)
    for pin in ("H4-13", "H4-12", "H4-11", "H4-10", "H4-9"):
        s.label_pin(pin)
    s.text("H3: function nibble of the microcode word,\nloaded by REGCLK once per word.\n"
           "1Q = word bit 0, 2Q = bit 1, 4Q = bit 2, 3Q = bit 3.\nD inputs from the word shift register H2 (QG..QD).", 20, 62, 1.1)
    s.text("H4 decodes the odd function codes (bit 0 enables it):\n"
           "  Y0  1  wait for SECTOR (41h), write gray mark (51h)\n"
           "  Y1  3  wait for the field mark (63h)\n"
           "  Y2  5  compare (65h)\n"
           "  Y3  7  check bytes (67h)\n"
           "  Y4  9  test (49h)\n"
           "  Y5  B  write the field mark (5Bh); clears H5\n"
           "  Y6  D  sync / data (6Dh, DDh, 5Dh); gates G5's serial input\n"
           "  Y7  F  end of operation (0Fh)\n"
           "Its low-active enables are Q/ of F5 flip-flop 2 (sheet 2).", 20, 136, 1.1)

    # --- the three inverters of D4, the mark detector A4, the gates of term 4
    s.place_pin("D4-8", 238.76, 60.96)
    s.place_pin("A4-8", 238.76, 86.36)
    s.place_pin("D4-6", 238.76, 114.3)
    s.place_pin("D4-10", 238.76, 137.16)
    s.place_pin("F4-6", 236.22, 154.94)
    s.place_pin("A2-11", 238.76, 172.72)
    s.place("D5", 1, 304.8, 116.84)
    s.power("D5-14")
    s.power("D5-7")

    y0 = s.P("H4-15")
    s.wire([y0, (144.78, y0[1]), (144.78, 60.96), s.P("D4-9")])
    s.wire([(144.78, 60.96), (144.78, 50.8)])
    s.glabel("WFSCT_N", 144.78, 50.8, 90)
    s.text("Y0 also holds shift register G5 and both D3 flip-flops\ncleared (sheet 2) and leaves on the ribbon as WFSCT/", 148, 43, 1.1)
    y1 = s.P("H4-14")
    s.wire([y1, (190.5, y1[1]), (190.5, 137.16), s.P("D4-11")])
    y7 = s.P("H4-7")
    s.wire([y7, (160.02, y7[1]), (160.02, 114.3), s.P("D4-5")])
    s.wire([(170.18, 114.3), (170.18, 124.46)])
    s.glabel("H4_Y7_N", 170.18, 124.46, 270)
    s.place("CX1", 1, 208.28, 121.92, ref_at=(206.2, 120.6, "r"), val_at=(206.2, 123.2, "r"))
    s.wire([(208.28, 114.3), s.P("CX1-1")])
    s.power("CX1-2")
    s.text("a false pulse on this\nline would halt the\ncounters and set DONE", 211.5, 119.5, 1.0)
    for pin in ("A4-9", "A4-10", "A4-12", "A4-13"):
        s.label_pin(pin)
    s.text("mark detector: low when the first three\nstages of G5 all hold a 1", 206, 73, 1.0)

    # D5 inputs
    A, B, C, D = s.P("D5-1"), s.P("D5-11"), s.P("D5-12"), s.P("D5-13")
    Ei, Fi, Gi, Hi, Ii, Ji, Ki = (s.P("D5-%d" % n) for n in (2, 3, 4, 5, 6, 9, 10))
    s.wire([(264.16, A[1]), A])
    s.glabel("SECT_N", 264.16, A[1], 180)
    TFX = 284.48
    f46 = s.P("F4-6")
    s.wire([f46, (TFX, f46[1]), (TFX, B[1]), B])
    s.wire([(TFX, C[1]), C])
    s.wire([(TFX, Ii[1]), Ii])
    s.wire([(TFX, f46[1]), (TFX, 160.02)])
    s.glabel("F4_6", TFX, 160.02, 270)
    s.wire([s.P("D4-8"), (279.4, 60.96), (279.4, D[1]), D])
    s.wire([s.P("D4-6"), Fi])
    s.wire([(287.02, Fi[1]), (287.02, Ei[1]), Ei])
    s.wire([s.P("A4-8"), (276.86, 86.36), (276.86, Gi[1]), Gi])
    s.wire([s.P("D4-10"), (274.32, 137.16), (274.32, Hi[1]), Hi])
    s.wire([s.P("A2-11"), (271.78, 172.72), (271.78, Ji[1]), Ji])
    s.wire([Ki, (289.56, Ki[1]), (289.56, 144.78)])
    s.glabel("C5_Q2", 289.56, 144.78, 270)
    yo = s.P("D5-8")
    s.wire([yo, (327.66, yo[1])])
    s.glabel("ENABLE", 327.66, yo[1], 0, "output")
    s.text("ENABLE", 319, yo[1] - 4.2, 1.5, True)
    s.text("D5 (74S64): Y = not(A.B.C.D + E.F + G.H.I + J.K).\n"
           "ENABLE is low, and the address counters stand still,\nwhile any of the four terms is true:\n\n"
           "1  SECT/ . F4_6 . Y0\n   wait for the sector pulse\n\n"
           "2  Y7\n   end of operation (not gated by F4_6)\n\n"
           "3  not(G5 Q0.Q1.Q2) . Y1 . F4_6\n   wait for the field mark: released when three\n   1 bits in a row have been shifted into G5\n\n"
           "4  not(not DONE . BUSY) . C5 Q2\n   stop at the word boundary when idle or done\n\n"
           "F4_6 = Q0 . Q1 . Q2 of counter B2: bit 7, the last\nbit of the byte.", 322, 122, 1.2)

    # --- the DONE flip-flop
    s.place_pin("C4-10", 86.36, 215.9)
    s.place_pin("A5-5", 134.62, 215.9)
    s.place_pin("C1-11", 154.94, 198.12)
    s.place_pin("A5-9", 180.34, 215.9)
    s.label_pin("C4-11")
    c = s.P("C4-10")
    s.wire([c, s.P("A5-3")])
    ck = s.P("A5-11")
    s.wire([(114.3, c[1]), (114.3, 241.3), (165.1, 241.3), (165.1, ck[1]), ck])
    for pin in ("A5-2", "A5-4", "A5-1", "A5-10", "C1-12", "F4-3", "F4-4", "F4-5"):
        s.label_pin(pin)
    a5q, c13 = s.P("A5-5"), s.P("C1-13")
    s.wire([a5q, (144.78, a5q[1]), (144.78, c13[1]), c13])
    s.wire([(144.78, a5q[1]), (144.78, 226.06)])
    s.glabel("INDST", 144.78, 226.06, 270)
    dd = s.P("A5-12")
    s.wire([s.P("C1-11"), (167.64, 198.12), (167.64, dd[1]), dd])
    s.place("R6", 1, 167.64, 190.5, 180)        # pull-up on the open-collector C1-11 (2026-12-05)
    s.wire([s.P("R6-1"), (167.64, 198.12)])
    s.power("R6-2")
    rr = s.P("A5-13")
    s.wire([(200.66, 114.3), (200.66, 228.6), (rr[0], 228.6), rr])
    qq, a12 = s.P("A5-9"), s.P("A2-12")
    s.wire([qq, (215.9, qq[1]), (215.9, a12[1]), a12])
    s.label_pin("A2-13")
    s.label_pin("A5-8")
    s.text("DONE (status bit 0)", 198, 220.5, 1.1)
    s.text("A5 flip-flop 2 is the DONE flip-flop: preset (not done) by the internal reset RST_N and\n"
           "cleared by the end-of-operation line Y7. A5 flip-flop 1 is set by the first index pulse\n"
           "(INDST, status bit 4). At the next index pulse D of the DONE flip-flop = not(BUSY . INDST)\n"
           "is low, so an operation that is still busy is ended: DONE with BUSY = sector not found.", 20, 250, 1.1)
    s.text("index pulse", 97, 211.5, 1.0)

    # --- A3: LOAD/ of the address counters, the microcode's jump
    s.place("A3", 1, 266.7, 220.98)
    s.power("A3-14")
    s.power("A3-7")
    for pin in ("A3-1", "A3-11", "A3-12", "A3-13", "A3-2", "A3-3", "A3-4", "A3-5", "A3-6", "A3-8"):
        s.label_pin(pin)
    s.power("A3-9")
    s.power("A3-10")
    s.text("A3 (74S64) drives LOAD/ of the three address counters:\n"
           "LOAD = ADR + TEST . F4_6 . (COMPER + LPER)\n\n"
           "ADR: the CPU writes the buffer address (BASE+5).\n\n"
           "The other two terms are the microcode's only\nconditional jump: at the last bit of the test word\n"
           "(49h), if the header did not compare or its check\nfailed, the counters are loaded again and the\n"
           "routine starts over. What is loaded is the address\nthe CPU last wrote to BASE+5, held in latch D1\n(D1 Q0-3 to D2, Q4-7 to C2): the start address.", 299, 205, 1.1)
    s.text("XCOMP XS data board: function decoder, ENABLE gate, DONE flip-flop", 14, 12, 2.5, True)
    s.finish()
    return s


# ------------------------------------------------------ generated sheets
def label_width(net):
    return len(net) * 1.05 + 5.0


def auto_sheets(d, first_page):
    """Every unit not placed by hand, in board order, one column per chip."""
    nl = d.nl
    W, H = PAPER["A3"]
    left, top, right, bottom = 16.0, 22.0, W - 14.0, H - 62.0
    strip_y = H - 40.0
    order = sorted(nl.components, key=lambda r: (["chips", "connectors", "passives"].index(nl.components[r][0]),
                                                 check_netlist.natural(r)))
    sheets = []
    state = {"sheet": None, "x": left, "y": top, "row_h": 0.0, "refs": []}

    def new_sheet():
        n = len(sheets) + 1
        sh = Sheet(d, "chips_%d" % n, "", first_page + n - 1,
                   comment="generated: a label on every traced pin; a pin with nothing on it is not traced yet")
        sheets.append(sh)
        state.update(sheet=sh, x=left, y=top, row_h=0.0, refs=[], strip_x=left + 14.0)
        sh.text("supply pins of the gate packages on this sheet:", left, strip_y - 19.0, 1.1)
        return sh

    new_sheet()
    for ref in order:
        sd = d.symdef(ref)
        units = [u for u in sd.units if (ref, u) not in d.placed]
        if not units:
            continue
        elsewhere = sorted({d.placed[(ref, u)] for u in sd.units if (ref, u) in d.placed})
        cells = []
        supply_units = [u for u in units if all(p.etype in ("power_in", "power_out") for p in sd.unit_pins[u])
                        and len(sd.units) > 1]
        for u in units:
            if u in supply_units:
                continue
            pins = sd.unit_pins[u]
            xs = [p.x for p in pins] + [sd.gbox[u][0], sd.gbox[u][2]]
            ys = [p.y for p in pins] + [sd.gbox[u][1], sd.gbox[u][3]]
            lw = max([label_width(nl.pin_net["%s-%s" % (ref, p.num)]) for p in pins
                      if p.ang == 0 and "%s-%s" % (ref, p.num) in nl.pin_net and p.etype not in ("power_in", "power_out")] + [0.0])
            rw = max([label_width(nl.pin_net["%s-%s" % (ref, p.num)]) for p in pins
                      if p.ang == 180 and "%s-%s" % (ref, p.num) in nl.pin_net and p.etype not in ("power_in", "power_out")] + [0.0])
            cells.append((u, min(xs), max(xs), min(ys), max(ys), lw, rw))
        cell_w = (max(c[5] + (c[2] - c[1]) + c[6] for c in cells) + 9.0) if cells else 0.0
        cell_h = sum((c[4] - c[3]) + 11.0 for c in cells) + (5.0 if elsewhere else 0.0)
        if state["x"] + cell_w > right:
            state["x"] = left
            state["y"] += state["row_h"] + 4.0
            state["row_h"] = 0.0
        if state["y"] + cell_h > bottom:
            new_sheet()
        sh = state["sheet"]
        state["refs"].append(ref)
        sh.refs = state["refs"]
        for u in supply_units:
            sx = round(state["strip_x"] / 2.54) * 2.54
            sy = round(strip_y / 2.54) * 2.54
            sh.place(ref, u, sx, sy, ref_at=(sx - 6.0, sy - 1.3, "r"), val_at=(sx - 6.0, sy + 1.3, "r"))
            for p in sd.unit_pins[u]:
                sh.power("%s-%s" % (ref, p.num))
            state["strip_x"] += 22.86
        if not cells:
            continue
        y = state["y"]
        lw_cell = max(c[5] for c in cells)
        if elsewhere:
            pages = sorted({s.page for s in d.sheets if s.name in elsewhere})
            sh.text("%s: other gates on sheet %s" % (ref, ", ".join(str(n) for n in pages)), state["x"], y, 1.0)
            y += 5.0
        for u, x0, x1, y0, y1, lw, rw in cells:
            cx = math.ceil((state["x"] + lw_cell - x0 + 2.0) / 2.54) * 2.54
            cy = math.ceil((y + y1 + 6.0) / 2.54) * 2.54
            sh.place(ref, u, cx, cy)
            for p in sd.unit_pins[u]:
                pin = "%s-%s" % (ref, p.num)
                net = nl.pin_net.get(pin)
                if not net:
                    continue
                if net in ("VCC", "GND", "+8V"):
                    sh.power(pin, net=net)
                else:
                    sh.label_pin(pin)
            y = cy - y0 + 5.0
        state["row_h"] = max(state["row_h"], y - state["y"])
        state["x"] += cell_w
    # supply flags so that ERC sees the rails as driven
    sh = sheets[-1]
    fx, fy = 320.0, 200.0
    fx, fy = round(fx / 2.54) * 2.54, round(fy / 2.54) * 2.54
    for i, net in enumerate(("GND", "+8V")):
        x = fx + i * 12.7
        x = fx + i * 30.48
        sh.power(at=(x, fy), net=net, flag=True)
        sh.power(at=(x + 10.16, fy), net=net)
        sh.wire([(x, fy), (x + 10.16, fy)])
    for sh in sheets:
        refs = getattr(sh, "refs", [])
        sh.title = "Remaining parts %s to %s" % (refs[0], refs[-1]) if refs else "Remaining parts"
        sh.text("XCOMP XS data board: remaining parts, %s to %s" % (refs[0], refs[-1]), 14, 12, 2.5, True)
        sh.finish()
    return sheets


def root_sheet(d, subs):
    nl = d.nl
    c = nl.counts()
    items = []
    y = 60.0
    for sh in subs:
        items.append(E(
            "sheet", E("at", 20.32, r4(y)), E("size", 60.96, 12.7),
            E("exclude_from_sim", Sym("no")), E("in_bom", Sym("yes")), E("on_board", Sym("yes")), E("dnp", Sym("no")),
            E("fields_autoplaced", Sym("yes")),
            E("stroke", E("width", 0.1524), E("type", Sym("solid"))), E("fill", E("color", 0, 0, 0, 0.0)),
            E("uuid", sh.sym_uuid),
            E("property", "Sheetname", sh.name, E("at", 20.32, r4(y - 0.7), 0),
              font(1.27, E("justify", Sym("left"), Sym("bottom")))),
            E("property", "Sheetfile", sh.name + ".kicad_sch", E("at", 20.32, r4(y + 13.3), 0),
              font(1.27, E("justify", Sym("left"), Sym("top")))),
            E("instances", E("project", PROJECT, E("path", "/" + d.root_uuid, E("page", str(sh.page)))))))
        y += 25.4

    def text(s, x, yy, size=1.5, bold=False):
        f = E("font", E("size", size, size))
        if bold:
            f.append(E("bold", Sym("yes")))
        items.append(E("text", s, E("exclude_from_sim", Sym("no")), E("at", x, yy, 0),
                       E("effects", f, E("justify", Sym("left"), Sym("top"))), E("uuid", uid("roottext", x, yy))))

    for i, sh in enumerate(subs):
        text("sheet %d: %s" % (sh.page, sh.title), 23, 64.5 + i * 25.4, 1.5)
    text("XCOMP ST/S hard disk controller: XS data board 001785-1", 20, 18, 3.0, True)
    text("Reverse-engineered schematic, work in progress. Netlist of %s." % nl.doc["board"]["netlist_date"], 20, 26, 2.0)
    text("No vendor schematic of this board's logic is known: the vendor drawing shows it as a box.\n"
         "Everything here was traced on one board with a continuity meter, an oscilloscope and photographs.", 20, 33)
    chipmap = ["Chip map (component side, S-100 fingers to the left, rows A-H from the top, columns 1-5):", ""]
    for row in "ABCDEFGH":
        chipmap.append("  %s   " % row + "   ".join(
            "%-9s" % ("?" if nl.components[row + str(n)][1] == "UNREAD14" else nl.components[row + str(n)][1]) for n in range(1, 6)))
    text("\n".join(chipmap), 110, 60, 1.6)
    text("How to read the sheets\n\n"
         "  Reference designators are the board locations (F4 = row F, column 4).\n"
         "  P1 = S-100 edge connector, P2 = 26-pin ribbon header to the STS interface board.\n"
         "  CX., R. are discrete parts; the board prints no designators (names: images/data_board_resistors.jpg).\n"
         "  Net names ending in _N are active low.\n\n"
         "  A pin with nothing on it has NOT been traced. Nothing is guessed.\n"
         "  A pin with a cross was swept over the whole board with the meter: nothing is connected to it.\n"
         "  On sheets 2 and 3 a solid wire was beeped with a meter; a dashed wire was only followed on photographs.\n"
         "  On the generated sheets every traced pin carries a net label; how each pin is known\n"
         "  (meter, photo, vendor drawing, inferred) and when is recorded in ../netlist.yaml.\n\n"
         "  Pins: %d in all. On a net: %d by meter, %d by photo only, %d from the vendor drawing, %d inferred.\n"
         "  Supply pins assumed from the package: %d. Not traced: %d.\n\n"
         "  The schematic is generated from ../netlist.yaml by ../gen_kicad.py: edit the netlist, not these files."
         % (c["total"], c["meter"], c["photo"], c["drawing"], c["inferred"], c["supply"], c["untraced"]), 110, 110, 1.6)
    return E("kicad_sch", E("version", SCH_VERSION), E("generator", "eeschema"), E("generator_version", "9.0"),
             E("uuid", d.root_uuid), E("paper", "A3"),
             E("title_block", E("title", "XCOMP XS data board 001785-1"), E("date", str(nl.doc["board"]["netlist_date"])),
               E("rev", "netlist %s" % nl.doc["board"]["netlist_date"]), E("company", "reverse engineered, work in progress")),
             E("lib_symbols"), *items,
             E("sheet_instances", E("path", "/", E("page", "1"))), E("embedded_fonts", Sym("no")))


# --------------------------------------------------------- verification
def verify_with_kicad(cli, nl, root_path):
    """Export the netlist with kicad-cli and compare it, net by net, with netlist.yaml."""
    tmp = os.path.join(OUT, "_verify.net")
    res = subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", tmp, root_path],
                         capture_output=True, text=True)
    if res.returncode != 0 or not os.path.exists(tmp):
        return ["kicad-cli netlist export failed: %s %s" % (res.stdout.strip(), res.stderr.strip())]
    with open(tmp, encoding="utf-8") as f:
        doc = parse(f.read())
    os.remove(tmp)
    problems = []
    comps = {str(find(c, "ref")[1]) for c in find_all(find(doc, "components"), "comp")}
    missing = set(nl.components) - comps
    if missing:
        problems.append("parts missing from the schematic: %s" % " ".join(sorted(missing)))
    extra = {c for c in comps if not c.startswith("#")} - set(nl.components)
    if extra:
        problems.append("parts in the schematic that are not in the netlist: %s" % " ".join(sorted(extra)))
    kicad_net = {}
    groups = {}
    for net in find_all(find(doc, "nets"), "net"):
        name = str(find(net, "name")[1])
        nodes = ["%s-%s" % (find(n, "ref")[1], find(n, "pin")[1]) for n in find_all(net, "node")]
        nodes = [n for n in nodes if not n.startswith("#")]
        groups[name] = set(nodes)
        for n in nodes:
            kicad_net[n] = name
    for name, net in nl.nets.items():
        want = {p for p, _, _ in net["pins"] if nl.pin_info(p)[1] != "nc"}
        got_names = {kicad_net.get(p) for p in want}
        if len(got_names) != 1 or None in got_names:
            problems.append("net %s is split or missing in the schematic: %s" % (name, sorted(str(g) for g in got_names)))
            continue
        got = groups[got_names.pop()]
        if got != want:
            problems.append("net %s: schematic has extra pins %s" % (name, " ".join(sorted(got - want))))
    for pin in nl.all_pins():
        if pin not in nl.pin_net and nl.pin_info(pin)[1] != "nc":
            grp = groups.get(kicad_net.get(pin), {pin})
            if len(grp) > 1:
                problems.append("untraced pin %s is connected in the schematic to %s" % (pin, " ".join(sorted(grp - {pin}))))
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--symbols", help="KiCad symbol library folder")
    ap.add_argument("--kicad-cli", help="path of kicad-cli")
    args = ap.parse_args()

    nl = check_netlist.Netlist(os.path.join(HERE, "netlist.yaml"), os.path.join(HERE, "parts.yaml"))
    if nl.errors:
        print("netlist.yaml has errors; run check_netlist.py first:\n  " + "\n  ".join(nl.errors))
        return 1
    symdir = next((p for p in [args.symbols or ""] + DEFAULT_SYMBOL_DIRS if p and os.path.isdir(p)), None)
    if not symdir:
        print("KiCad symbol libraries not found; set KICAD_SYMBOL_DIR or pass --symbols")
        return 1
    custom = custom_symbols()
    d = Design(nl, Library(symdir, custom))
    d.check_parts_against_library()
    hand = clock_enable_sheet(d)
    seq = sequencer_sheet(d)
    autos = auto_sheets(d, first_page=4)
    subs = [hand, seq] + autos
    for ref in nl.components:
        for u in d.symdef(ref).units:
            if (ref, u) not in d.placed:
                d.problems.append("%s unit %d was not placed" % (ref, u))
    if d.problems:
        print("PROBLEMS:\n  " + "\n  ".join(d.problems))
        return 1

    os.makedirs(OUT, exist_ok=True)

    def write(name, text):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    for name in os.listdir(OUT):
        if name.startswith("chips_") and name.endswith(".kicad_sch"):
            os.remove(os.path.join(OUT, name))
    write(PROJECT + ".kicad_sch", dump(root_sheet(d, subs)) + "\n")
    for sh in subs:
        write(sh.name + ".kicad_sch", dump(sh.sexpr()) + "\n")
    write("xcomp.kicad_sym", dump(E("kicad_symbol_lib", E("version", 20241209), E("generator", "gen_kicad"),
                                    E("generator_version", "9.0"), *[custom[k] for k in sorted(custom)])) + "\n")
    write("sym-lib-table", dump(E("sym_lib_table", E("version", 7),
                                  E("lib", E("name", "xcomp"), E("type", "KiCad"), E("uri", "${KIPRJMOD}/xcomp.kicad_sym"),
                                    E("options", ""), E("descr", "symbols the stock KiCad library lacks")))) + "\n")
    pro = os.path.join(OUT, PROJECT + ".kicad_pro")
    if not os.path.exists(pro):
        write(PROJECT + ".kicad_pro", json.dumps({"meta": {"filename": PROJECT + ".kicad_pro", "version": 3},
                                                  "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
                                                  "sheets": [], "text_variables": {}}, indent=2) + "\n")
    print("wrote %d sheets to %s: %s" % (len(subs) + 1, OUT, ", ".join([PROJECT] + [s.name for s in subs])))

    if args.no_verify:
        return 0
    cli = next((p for p in [args.kicad_cli or ""] + DEFAULT_CLI if p and os.path.exists(p)), None)
    if not cli:
        print("kicad-cli not found: schematic written but NOT verified against the netlist")
        return 0
    problems = verify_with_kicad(cli, nl, os.path.join(OUT, PROJECT + ".kicad_sch"))
    if problems:
        print("VERIFICATION FAILED (kicad-cli netlist against netlist.yaml):\n  " + "\n  ".join(problems))
        return 1
    print("verified: the netlist kicad-cli exports from the schematic equals netlist.yaml "
          "(%d nets, every untraced pin open)" % len(nl.nets))
    return 0


if __name__ == "__main__":
    sys.exit(main())
