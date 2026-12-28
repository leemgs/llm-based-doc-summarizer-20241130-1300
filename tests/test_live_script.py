"""Offline checks against the same MLX package users open in MATLAB."""
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "malab-doc-summarizer-hf-api.mlx"


class LiveScriptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(NOTEBOOK) as archive:
            cls.invalid_member = archive.testzip()
            cls.xml = {
                name: archive.read(name)
                for name in archive.namelist()
                if name.endswith((".xml", ".rels"))
            }
        cls.source = "\n".join(
            element.text or ""
            for element in ET.fromstring(cls.xml["matlab/document.xml"]).iter()
            if element.tag.endswith("}t")
        )

    def test_package_and_xml_integrity(self):
        self.assertIsNone(self.invalid_member)
        self.assertIn("matlab/document.xml", self.xml)
        self.assertIn("matlab/output.xml", self.xml)
        for name, content in self.xml.items():
            with self.subTest(name=name):
                self.assertIsNotNone(ET.fromstring(content))

    def test_no_tokens_or_unsafe_token_logging(self):
        # Do not print the matching value in the event of a future regression.
        for name, content in self.xml.items():
            with self.subTest(name=name):
                self.assertFalse(bool(re.search(rb"hf_[A-Za-z0-9]{20,}", content)))
        self.assertNotIn("API Key successfully loaded:", self.source)
        self.assertNotRegex(self.source, r"disp\([^\n]*apiKey")
        self.assertIn("isempty(strtrim(keyLine))", self.source)
        self.assertIn("API_KEY.txt", (ROOT / ".gitignore").read_text().splitlines())
        self.assertFalse((ROOT / "matlab-doc-summarizer-demo.gif").exists(),
                         "Do not redistribute the historical credential-bearing recording")

    def test_json_summarization_endpoint(self):
        self.assertIn(
            "https://router.huggingface.co/hf-inference/models/facebook/bart-large-cnn",
            self.source,
        )
        self.assertNotIn("https://api-inference.huggingface.co", self.source)
        self.assertIn("'MediaType', 'application/json'", self.source)
        self.assertIn("struct('inputs', text)", self.source)
        self.assertIn("response(1).summary_text", self.source)

    def test_empty_inputs_and_retry_failures_are_guarded(self):
        self.assertIn("if isempty(chunks)", self.source)
        self.assertIn("if sentenceSize > chunkSize", self.source)
        self.assertGreaterEqual(
            self.source.count("strlength(strtrim(currentChunk)) > 0"), 2
        )
        self.assertIn("maxRetries = 3", self.source)
        self.assertIn("error('Summarization failed after three attempts.", self.source)
        self.assertNotIn("Summary failed: API call error", self.source)


if __name__ == "__main__":
    unittest.main()
