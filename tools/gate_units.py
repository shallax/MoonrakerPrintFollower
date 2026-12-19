# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
"""Resolve the common required/diagnostic Cura gate unit inventory."""
import argparse
import json
from pathlib import Path
import re


def load():
    return json.loads(Path(__file__).with_name("gate_units.json").read_text(encoding="utf-8"))


def select(unit, *, diagnostic=False, mode="", group="", cura="", budget=0):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", unit):
        raise ValueError("invalid gate unit name")
    units = load()
    if unit not in units and not diagnostic:
        raise ValueError(f"unknown required gate unit: {unit}")
    spec = units.get(unit, {"mode": "suite", "budget": 15, "cura": "5.14.0", "group": "preview"})
    if mode:
        spec["mode"] = mode
        if mode != "suite":
            spec.pop("group", None)
    if group:
        spec["group"] = group
    if cura:
        spec["cura"] = cura
    if budget:
        spec["budget"] = budget
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", spec["cura"]):
        raise ValueError("Cura version must be a numeric release such as 5.14.0")
    if spec["budget"] < 1:
        raise ValueError("gate budget must be positive")
    for field in ("mode", "group"):
        if field in spec and not re.fullmatch(r"[a-zA-Z0-9_-]+", spec[field]):
            raise ValueError(f"invalid gate {field}")
    return {unit: spec}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("unit")
    parser.add_argument("--diagnostic", action="store_true")
    parser.add_argument("--mode", default="")
    parser.add_argument("--group", default="")
    parser.add_argument("--cura", default="")
    parser.add_argument("--budget", type=int, default=0)
    try:
        print(json.dumps(select(**vars(parser.parse_args()))))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
