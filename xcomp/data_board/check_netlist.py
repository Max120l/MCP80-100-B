#!/usr/bin/env python3
"""Check the XCOMP data board netlist and print what is left to trace.

    python check_netlist.py                  check netlist.yaml
    python check_netlist.py extra.yaml ...   also merge net fragments (see below)
    python check_netlist.py --nets           print every net with its pins
    python check_netlist.py --brief          untraced pins, one line per chip
    python check_netlist.py --report FILE    write the untraced-pin list as Markdown

Checks (any failure gives exit status 1):
  * every chip type has a pin table in parts.yaml;
  * every pin named exists on its part's package;
  * no pin is on two nets;
  * no net has two totem-pole outputs, or a totem-pole output together with an
    open-collector / three-state one;
  * every net has an output, unless it is a supply, is fed through a resistor
    or capacitor, or says `driver_unknown: true`;
  * every `how` is one of meter / scope / photo / drawing / inferred and has a ref;
  * no pair listed under `not_connected` ended up on one net;
  * no pin listed under `no_connect` (swept, nothing on it) is on a net.

A fragment file is a YAML file with a top-level `nets:` mapping in the same
format as netlist.yaml (and optionally `pin_notes:` and `not_connected:`).
Pins given for a net that already exists are added to it, so new bench
results can be checked against the main file before they are merged by hand.

Needs Python 3 and PyYAML.
"""
import argparse
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
HOWS = ("meter", "scope", "photo", "drawing", "inferred")
SOURCES = ("out", "cin")          # hard drivers
SHARED = ("oc", "tri")            # may share a net with their own kind
LOADS = ("in", "cout")


class UniqueKeyLoader(yaml.SafeLoader):
    """PyYAML keeps the last of two equal keys without a word; refuse instead."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise yaml.constructor.ConstructorError(
                    None, None, "duplicate key %r" % (key,), key_node.start_mark)
            seen.add(key)
        return super().construct_mapping(node, deep)


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.load(f, Loader=UniqueKeyLoader)


def natural(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", str(s))]


class Netlist:
    def __init__(self, main_path, parts_path, fragments=()):
        self.errors = []
        self.warnings = []
        self.parts = load_yaml(parts_path)
        self.doc = load_yaml(main_path)
        self.components = {}          # ref -> (kind, type name)
        for kind in ("chips", "connectors", "passives"):
            for ref, info in (self.doc.get(kind) or {}).items():
                if ref in self.components:
                    self.err("component %s defined twice" % ref)
                self.components[ref] = (kind, str(info["type"]))
                if str(info["type"]) not in self.parts:
                    self.err("%s: part type %s has no pin table in parts.yaml" % (ref, info["type"]))
        self.nets = {}                # name -> dict(desc, pins=[(pin, how, ref)], flags)
        self.pin_net = {}             # pin -> net name
        self.pin_notes = dict(self.doc.get("pin_notes") or {})
        self.not_connected = list(self.doc.get("not_connected") or [])
        self.no_connect = {}          # pin -> ref: swept with the meter, nothing on it
        for item in self.doc.get("no_connect") or []:
            self.no_connect[str(item["pin"])] = str(item.get("ref", ""))
        self._add_nets(self.doc.get("nets") or {}, main_path)
        for frag in fragments:
            d = load_yaml(frag) or {}
            self._add_nets(d.get("nets") or {}, frag)
            for k, v in (d.get("pin_notes") or {}).items():
                self.pin_notes[k] = v
            self.not_connected += list(d.get("not_connected") or [])
            for item in d.get("no_connect") or []:
                self.no_connect[str(item["pin"])] = str(item.get("ref", ""))
        self._add_power()
        for pin, ref in self.no_connect.items():
            if self.pin_info(pin) is None:
                self.err("no_connect: no such pin %s" % pin)
            elif pin in self.pin_net:
                self.err("no_connect: %s was swept with nothing on it (%s) but is on net %s" % (pin, ref, self.pin_net[pin]))
            elif not ref:
                self.err("no_connect: %s has no ref" % pin)
        self._check_pin_notes()
        self._check_drivers()
        self._check_not_connected()

    # ------------------------------------------------------------ helpers
    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)

    def pin_info(self, pin):
        """(name, direction) of a pin such as 'F4-8', or None with an error."""
        m = re.fullmatch(r"([A-Z]+\d+)-(\d+)", str(pin))
        if not m:
            return None
        ref, num = m.group(1), int(m.group(2))
        if ref not in self.components:
            return None
        table = self.parts.get(self.components[ref][1], {}).get("pins", {})
        return tuple(table[num]) if num in table else None

    def all_pins(self, kinds=("chips", "connectors", "passives")):
        out = []
        for ref, (kind, typ) in self.components.items():
            if kind in kinds and typ in self.parts:
                for num in self.parts[typ]["pins"]:
                    out.append("%s-%d" % (ref, num))
        return out

    # ------------------------------------------------------------ loading
    def _add_nets(self, nets, where):
        for name, body in nets.items():
            net = self.nets.setdefault(name, {"desc": "", "pins": [], "driver_unknown": False, "complete": False})
            if body.get("desc"):
                net["desc"] = body["desc"]
            net["driver_unknown"] = bool(body.get("driver_unknown", net["driver_unknown"]))
            net["complete"] = bool(body.get("complete", net["complete"]))
            for entry in body.get("pins") or []:
                pin, how, ref = str(entry.get("pin")), entry.get("how"), entry.get("ref")
                tag = "%s, net %s, pin %s" % (os.path.basename(where), name, pin)
                if self.pin_info(pin) is None:
                    self.err("%s: no such pin (unknown part or pin number not on its package)" % tag)
                    continue
                if how not in HOWS:
                    self.err("%s: how=%r is not one of %s" % (tag, how, ", ".join(HOWS)))
                if not ref:
                    self.err("%s: no ref (date or notebook section)" % tag)
                if pin in self.pin_net:
                    if self.pin_net[pin] == name:
                        self.warn("%s: listed twice on the same net" % tag)
                    else:
                        self.err("%s: already on net %s" % (tag, self.pin_net[pin]))
                    continue
                self.pin_net[pin] = name
                net["pins"].append((pin, how, str(ref)))

    def _add_power(self):
        rules = self.doc.get("power") or {}
        for pin in self.all_pins():
            name, direction = self.pin_info(pin)
            target = {"pwr": "VCC", "gnd": "GND"}.get(direction)
            if target and target in rules and pin not in self.pin_net:
                net = self.nets.setdefault(target, {"desc": "", "pins": [], "driver_unknown": False, "complete": False})
                net["pins"].append((pin, rules[target]["how"], rules[target]["ref"]))
                self.pin_net[pin] = target

    # ------------------------------------------------------------- checks
    def _check_pin_notes(self):
        for pin in self.pin_notes:
            if self.pin_info(pin) is None:
                self.err("pin_notes: no such pin %s" % pin)
            elif pin in self.pin_net:
                self.warn("pin_notes: %s is now on net %s; the note may be stale" % (pin, self.pin_net[pin]))

    def _check_drivers(self):
        for name, net in self.nets.items():
            dirs = [(p, self.pin_info(p)[1]) for p, _, _ in net["pins"]]
            kinds = [d for _, d in dirs]
            if len(net["pins"]) < 2:
                self.err("net %s has fewer than two pins" % name)
            if "pwr" in kinds or "gnd" in kinds:
                if "pwr" in kinds and "gnd" in kinds:
                    self.err("net %s joins supply and ground pins" % name)
                bad = [p for p, d in dirs if d in ("out", "oc", "tri")]
                if bad:
                    self.err("net %s is a supply net but has output pins: %s" % (name, " ".join(bad)))
                continue
            hard = [p for p, d in dirs if d in SOURCES]
            shared = [p for p, d in dirs if d in SHARED]
            shared_kinds = {d for _, d in dirs if d in SHARED}
            if len(hard) > 1:
                self.err("net %s has two outputs: %s" % (name, " ".join(hard)))
            if hard and shared:
                self.err("net %s mixes a totem-pole output (%s) with shared outputs (%s)" % (name, " ".join(hard), " ".join(shared)))
            if len(shared_kinds) > 1:
                self.err("net %s mixes open-collector and three-state outputs" % name)
            if not hard and not shared:
                if "pas" in kinds:
                    net["via_passive"] = True
                elif not net["driver_unknown"]:
                    self.err("net %s has no output (add the driver, or driver_unknown: true)" % name)
            elif net["driver_unknown"]:
                self.warn("net %s says driver_unknown but has an output (%s)" % (name, " ".join(hard + shared)))
            if not any(d in LOADS or d == "pas" for d in kinds):
                self.warn("net %s has no input pin" % name)

    def _check_not_connected(self):
        for item in self.not_connected:
            a = item["a"]
            if a not in self.nets:
                self.err("not_connected: net %s does not exist" % a)
                continue
            for pin in item["b"]:
                if self.pin_info(pin) is None:
                    self.err("not_connected: no such pin %s" % pin)
                elif self.pin_net.get(pin) == a:
                    self.err("not_connected: %s is on net %s but the meter said otherwise (%s)" % (pin, a, item.get("ref", "")))

    # ------------------------------------------------------------ reports
    def untraced(self):
        """ref -> list of (num, name, direction, note) for pins on no net."""
        out = {}
        for ref, (kind, typ) in self.components.items():
            if typ not in self.parts:
                continue
            rows = []
            for num, (name, direction) in sorted(self.parts[typ]["pins"].items()):
                pin = "%s-%d" % (ref, num)
                if pin not in self.pin_net and direction != "nc" and pin not in self.no_connect:
                    rows.append((num, name, direction, self.pin_notes.get(pin, "")))
            if rows:
                out[ref] = rows
        return out

    def counts(self):
        c = {"total": 0, "supply": 0, "nc": 0, "untraced": 0, "open_checked": 0}
        c.update({h: 0 for h in HOWS})
        how_of = {p: h for n in self.nets.values() for p, h, _ in n["pins"]}
        for pin in self.all_pins():
            c["total"] += 1
            direction = self.pin_info(pin)[1]
            if pin in self.pin_net:
                if direction in ("pwr", "gnd") and self.pin_net[pin] in ("VCC", "GND"):
                    c["supply"] += 1
                else:
                    c[how_of[pin]] += 1
            elif direction == "nc":
                c["nc"] += 1
            elif pin in self.no_connect:
                c["open_checked"] += 1
            else:
                c["untraced"] += 1
        return c


def print_nets(nl):
    for name in sorted(nl.nets, key=natural):
        net = nl.nets[name]
        if name in ("VCC", "GND"):
            print("%-10s %d pins (supply)" % (name, len(net["pins"])))
            continue
        flags = " [complete]" if net["complete"] else ""
        flags += " [driver unknown]" if net["driver_unknown"] else ""
        flags += " [fed through a passive part]" if net.get("via_passive") else ""
        print("%s%s: %s" % (name, flags, net["desc"]))
        for pin, how, ref in net["pins"]:
            pname, direction = nl.pin_info(pin)
            print("    %-7s %-7s %-4s %-8s %s" % (pin, pname, direction, how, ref))


def describe(nl, ref):
    kind, typ = nl.components[ref]
    part = nl.parts[typ]
    total = sum(1 for d in part["pins"].values() if d[1] not in ("pwr", "gnd", "nc"))
    return typ, part.get("desc", ""), total


def print_untraced(nl, brief=False, out=sys.stdout):
    un = nl.untraced()
    for ref in sorted(un, key=natural):
        typ, desc, total = describe(nl, ref)
        rows = un[ref]
        if brief:
            print("%-4s %-9s %2d of %2d open: %s" % (ref, typ, len(rows), total, " ".join(str(r[0]) for r in rows)), file=out)
            continue
        print("%s  %s  (%s)  %d of %d signal pins open" % (ref, typ, desc, len(rows), total), file=out)
        for num, name, direction, note in rows:
            print("    %3d  %-7s %-4s %s" % (num, name, direction, note), file=out)
    fully = [r for r in sorted(nl.components, key=natural) if r not in un]
    print("\nNothing open on: %s" % (" ".join(fully) or "-"), file=out)


def write_report(nl, path):
    un = nl.untraced()
    c = nl.counts()
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# XCOMP data board: pins not yet traced\n\n")
        f.write("Generated by `check_netlist.py --report` from `netlist.yaml` "
                "(netlist date %s). Do not edit by hand.\n\n" % nl.doc.get("board", {}).get("netlist_date", "?"))
        f.write("%d pins in all: %d on a net by meter, %d by photo only, %d from the vendor drawing, "
                "%d inferred, %d supply pins assumed from the package, %d unused (NC), **%d not traced**.\n\n"
                % (c["total"], c["meter"], c["photo"], c["drawing"], c["inferred"], c["supply"], c["nc"], c["untraced"]))
        f.write("%d more pins were swept with the meter and have nothing on them.\n\n" % c["open_checked"])
        f.write("Pin directions: `in` input, `out` output, `oc` open collector, `tri` three-state, "
                "`pas` passive, `cin`/`cout` connector pin into / out of the board.\n")
        for ref in sorted(un, key=natural):
            typ, desc, total = describe(nl, ref)
            f.write("\n## %s  %s\n\n%s. %d of %d signal pins open.\n\n" % (ref, typ, desc, len(un[ref]), total))
            f.write("| pin | name | dir | what is known |\n|---:|---|---|---|\n")
            for num, name, direction, note in un[ref]:
                f.write("| %d | %s | %s | %s |\n" % (num, name.replace("|", "/"), direction, note))
        fully = [r for r in sorted(nl.components, key=natural) if r not in un]
        f.write("\n## Nothing open\n\n%s\n" % (", ".join(fully) or "-"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("fragments", nargs="*", help="extra YAML files with nets to merge for the check")
    ap.add_argument("--netlist", default=os.path.join(HERE, "netlist.yaml"))
    ap.add_argument("--parts", default=os.path.join(HERE, "parts.yaml"))
    ap.add_argument("--nets", action="store_true", help="print every net")
    ap.add_argument("--brief", action="store_true", help="untraced pins, one line per chip")
    ap.add_argument("--report", metavar="FILE", help="write the untraced-pin list as Markdown")
    args = ap.parse_args()

    nl = Netlist(args.netlist, args.parts, args.fragments)
    if args.nets:
        print_nets(nl)
        print()
    print("UNTRACED PINS (the list to beep next)\n")
    print_untraced(nl, brief=args.brief)
    c = nl.counts()
    signal_nets = [n for n in nl.nets if n not in ("VCC", "GND")]
    print("\nSUMMARY")
    print("  parts: %d chips, %d connectors, %d discrete" % tuple(
        sum(1 for k, _ in nl.components.values() if k == kind) for kind in ("chips", "connectors", "passives")))
    print("  nets:  %d signal nets + VCC + GND" % len(signal_nets))
    print("  pins:  %d in all" % c["total"])
    for h in HOWS:
        print("         %4d on a net, known by %s" % (c[h], h))
    print("         %4d supply pins assumed from the package" % c["supply"])
    print("         %4d unused (NC)" % c["nc"])
    print("         %4d swept with the meter, nothing on them" % c["open_checked"])
    print("         %4d NOT TRACED" % c["untraced"])
    open_drivers = [n for n in signal_nets if nl.nets[n]["driver_unknown"]]
    if open_drivers:
        print("  nets with no driver found yet: %s" % " ".join(sorted(open_drivers)))
    for w in nl.warnings:
        print("warning: " + w)
    for e in nl.errors:
        print("ERROR: " + e)
    if args.report:
        write_report(nl, args.report)
        print("report written to %s" % args.report)
    print("\n%d error(s), %d warning(s)" % (len(nl.errors), len(nl.warnings)))
    return 1 if nl.errors else 0


if __name__ == "__main__":
    sys.exit(main())
