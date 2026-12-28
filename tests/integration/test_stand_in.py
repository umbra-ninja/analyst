"""The stand-in program used by the first release check, run by real provider code."""

import importlib.util
import os
import time
import unittest
from unittest.mock import patch

from tests.package_loader import REPO_ROOT

from axio_analyst.application import analyze
from axio_analyst.core.evidence import classify_evidence
from axio_analyst.core.models import (
    ContextBundle, ContextItem, FunctionContext, ProviderCancelled, ProviderConfig,
)
from axio_analyst.providers import create_provider

STAND_IN = REPO_ROOT / "samples" / "stand-in" / "stand_in.py"


def context_bundle():
    hlil = "0x1000: int32_t x = 1\n0x1010: if (x == 1)\n0x1024: return x"
    primary = FunctionContext("demo", "main", 0x1000, "test", "test", "int main()", hlil)
    return ContextBundle(primary, (
        ContextItem("current-function", "Current function main", hlil, 0x1000),
        ContextItem("callee", "Callee helper", "0x2000: return 0", 0x2000),
    ), 1000)


def load_stand_in():
    spec = importlib.util.spec_from_file_location("stand_in", STAND_IN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@unittest.skipIf(os.name == "nt", "Windows cannot start a script by its first line")
class TestStandIn(unittest.TestCase):
    @staticmethod
    def _provider():
        return create_provider(ProviderConfig("claude-code", str(STAND_IN), "", 60))

    def test_answer_streams_and_holds_everything_the_check_needs(self):
        chunks = []
        with patch.dict(os.environ, {"AXIO_STAND_IN_DELAY": "0"}):
            result = analyze(
                context_bundle(), "What is this?", self._provider(), on_stream=chunks.append
            )

        self.assertGreater(len(chunks), 1)
        self.assertEqual("".join(chunks), result.text)
        self.assertEqual(result.model, "stand-in")
        self.assertIn("made-up text", result.text)
        for label in ("local file", "data address", "web address"):
            self.assertIn(f"![{label}](", result.text)
        evidence, unresolved = classify_evidence(
            result.text, lambda address: 0x1000 <= address < 0x3000
        )
        self.assertEqual(evidence, (0x1024,))
        self.assertEqual(unresolved, (0xFFFFFFFFFFFFFFFF,))

    def test_default_speed_leaves_time_to_cancel_in_the_middle(self):
        stand_in = load_stand_in()
        chunks = len(stand_in.answer("")) / stand_in.CHUNK_CHARS
        self.assertGreater(chunks * stand_in.DEFAULT_DELAY_SECONDS, 12)
        self.assertLess(chunks * stand_in.DEFAULT_DELAY_SECONDS, 30)

        received = []
        started = time.monotonic()
        with self.assertRaises(ProviderCancelled):
            analyze(
                context_bundle(), "What is this?", self._provider(),
                is_cancelled=lambda: len(received) >= 2, on_stream=received.append,
            )
        self.assertTrue("".join(received).startswith("**This is made-up"))
        self.assertLess(time.monotonic() - started, 10)
