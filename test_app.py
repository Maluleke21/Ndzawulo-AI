import json
import os
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import app
from engine import analyse

BASE = date(2026, 12, 16)
SAMPLES = json.loads(
    re.sub(r",\s*]", "]", Path("app.js").read_text().split(";")[0].split("=", 1)[1])
)


class Extraction(unittest.TestCase):
    def tasks(self, text):
        return analyse(text, BASE)["tasks"]

    def test_examples(self):
        for (_, text), expected in zip(
            SAMPLES,
            [
                [("Thabo", "2026-12-18"), ("Lerato", "2026-12-17")],
                [("I", "2026-12-16"), ("", "")],
                [("Naledi", "2027-01-08"), ("Sipho", "2027-01-06")],
            ],
            strict=True,
        ):
            report = analyse(text, BASE)
            self.assertTrue(0 < len(report["summary"]) < len(text))
            self.assertEqual(
                [(t["owner"], t["due"]) for t in report["tasks"]], expected
            )
            self.assertTrue(all(t["source"] in text for t in report["tasks"]))
        self.assertEqual(self.tasks(SAMPLES[2][1])[0]["priority"], "High")

    def test_unassigned(self):
        self.assertEqual(self.tasks("Please book transport")[0]["owner"], "")

    def test_two_names(self):
        self.assertEqual(
            self.tasks("Maya Singh must check invoices")[0]["owner"], "Maya Singh"
        )

    def test_negation(self):
        self.assertFalse(self.tasks("Don't call Ben. Jo will not send it."))

    def test_information(self):
        self.assertFalse(
            self.tasks("The office will be closed tomorrow. We finished yesterday.")
        )

    def test_invalid_date(self):
        self.assertFalse(self.tasks("Book a call by 30 February 2027")[0]["due"])

    def test_rollover(self):
        self.assertEqual(self.tasks("Email Mo by 2 January")[0]["due"], "2027-01-02")

    def test_multiline(self):
        self.assertEqual(len(self.tasks("Send notes\nCall Sam\nWe met yesterday")), 2)

    def test_compound(self):
        self.assertEqual(len(self.tasks("Ann will call and Bob will write")), 2)

    def test_direct(self):
        self.assertEqual(self.tasks("Kea, please send it ASAP")[0]["owner"], "Kea")


class API(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, ND_DB=tmp.name + "/db")
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)

    def test_validation(self):
        for raw in ["", "  ", "x" * 12001, "Call Jo\n" * 301]:
            self.assertEqual(
                self.client.post(
                    "/analyse", json=dict(raw=raw, base=str(BASE))
                ).status_code,
                422,
            )

    def test_cross_origin(self):
        self.assertEqual(
            self.client.put(
                "/notebook", json={}, headers={"Origin": "https://example.org"}
            ).status_code,
            403,
        )

    def test_stale_save(self):
        book = self.client.get("/notebook").json()
        note = dict(raw=SAMPLES[0][1], base=str(BASE))
        note.update(self.client.post("/analyse", json=note).json())
        book["notes"].append(note)
        self.assertEqual(self.client.put("/notebook", json=book).status_code, 200)
        self.assertEqual(
            self.client.put("/notebook", json=dict(notes=[], revision=0)).status_code,
            409,
        )
        self.assertEqual(self.client.get("/notebook").json()["notes"], [note])

    def test_bad_priority(self):
        self.assertEqual(
            self.client.put(
                "/notebook",
                json=dict(
                    revision=0,
                    notes=[
                        dict(
                            raw="",
                            base=str(BASE),
                            summary="",
                            tasks=[
                                dict(
                                    priority="Invalid",
                                    owner="",
                                    source="",
                                    due="",
                                    title="Task",
                                    done=False,
                                )
                            ],
                        )
                    ],
                ),
            ).status_code,
            422,
        )
