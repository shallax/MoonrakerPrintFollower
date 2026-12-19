#!/usr/bin/env python3
# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
# Licensed under GNU GPLv3 (version 3 only); see LICENSE.
"""Record unittest results inside a test worker; never rerun tests for JUnit."""
from __future__ import annotations

import argparse
import json
import re
import time
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

_INVALID_XML = re.compile(r"[^\x09\x0a\x0d\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def case(test_id, kind=None, message="", seconds=0.0):
    if " (" in test_id and test_id.endswith(")"):
        # unittest describes failures/skips outside a case as `setUpClass (Class)`.
        name, classname = test_id[:-1].split(" (", 1)
    else:
        classname, _, name = test_id.rpartition(".")
    return {"classname": classname, "name": name, "kind": kind,
            "message": message, "seconds": seconds}


class _Result(unittest.TextTestResult):
    def __init__(self, *args):
        super().__init__(*args)
        self.cases = []
        self.active = None
        self.started = 0.0
        self.outcomes = []

    def startTest(self, test):
        super().startTest(test)
        self.active = test
        self.started = time.monotonic()
        self.outcomes = []

    def stopTest(self, test):
        elapsed = time.monotonic() - self.started
        # Fold subtest outcomes into the owning test so the JUnit count
        # agrees with unittest's testsRun. Keep all subtest diagnostics.
        kind, _ = max(self.outcomes, key=lambda outcome: {"skipped": 0, "failure": 1, "error": 2}[outcome[0]],
                      default=(None, ""))
        self.cases.append(case(test.id(), kind, "\n".join(message for _, message in self.outcomes), elapsed))
        self.active = None
        super().stopTest(test)

    def _record(self, test, kind, message):
        if self.active is None:
            self.cases.append(case(test.id(), kind, message))
        else:
            if test is not self.active:
                message = f"{test.id()}: {message}"
            self.outcomes.append((kind, message))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._record(test, "failure", self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self._record(test, "error", self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._record(test, "skipped", reason)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._record(test, "skipped", "expected failure\n" + self._exc_info_to_string(err, test))

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._record(test, "failure", "unexpected success")

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            kind = "failure" if issubclass(err[0], test.failureException) else "error"
            self._record(subtest, kind, self._exc_info_to_string(err, subtest))


def write_junit(path, cases, elapsed):
    root = ET.Element("testsuites")
    suite = ET.SubElement(root, "testsuite", {
        "name": "MoonrakerPrintFollower",
        "tests": str(len(cases)),
        "failures": str(sum(record["kind"] == "failure" for record in cases)),
        "errors": str(sum(record["kind"] == "error" for record in cases)),
        "skipped": str(sum(record["kind"] == "skipped" for record in cases)),
        "time": f"{elapsed:.3f}",
    })
    for record in cases:
        testcase = ET.SubElement(suite, "testcase", {
            "classname": _INVALID_XML.sub("\ufffd", record["classname"]),
            "name": _INVALID_XML.sub("\ufffd", record["name"]),
            "time": f"{record['seconds']:.3f}",
        })
        if record["kind"] is not None:
            message = _INVALID_XML.sub("\ufffd", record["message"])
            ET.SubElement(testcase, record["kind"], {
                "message": message.splitlines()[0] if message else "",
            }).text = message
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    suite = unittest.defaultTestLoader.loadTestsFromName(args.module)
    expected = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=2, resultclass=_Result).run(suite)
    args.output.write_text(json.dumps({"expected": expected, "ran": result.testsRun,
                                      "cases": result.cases}), encoding="utf-8")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
