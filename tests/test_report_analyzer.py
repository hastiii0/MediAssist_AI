"""Focused tests for PDF report extraction, summaries, and private persistence."""

import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from database.db import get_connection, init_db
from database.report_queries import save_user_report
from database.dashboard_queries import get_user_reports
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from services.report_analyzer import (
    extract_medical_parameters,
    extract_pdf_text,
    format_report_summary,
    generate_report_summary,
)


class ReportAnalyzerTests(unittest.TestCase):
    def test_extract_pdf_rejects_non_pdf_and_oversize_uploads(self):
        with self.assertRaisesRegex(ValueError, "not a valid PDF"):
            extract_pdf_text(b"not a pdf")

        with patch("services.report_analyzer.MAX_PDF_SIZE_BYTES", 4):
            with self.assertRaisesRegex(ValueError, "10 MB or smaller"):
                extract_pdf_text(b"%PDF-oversize")

    def test_extract_pdf_extracts_text_from_validated_document(self):
        class FakePage:
            @staticmethod
            def extract_text():
                return "Hemoglobin 13.2 g/dL (12.0 - 16.0)"

        class FakeReader:
            is_encrypted = False
            pages = [FakePage()]

        with patch("services.report_analyzer.PdfReader", return_value=FakeReader()):
            self.assertEqual(
                extract_pdf_text(b"%PDF-1.7 test"),
                "Hemoglobin 13.2 g/dL (12.0 - 16.0)",
            )

    def test_extract_pdf_rejects_image_only_or_empty_text_document(self):
        output = BytesIO()
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        writer.write(output)

        with self.assertRaisesRegex(ValueError, "No selectable text"):
            extract_pdf_text(output.getvalue())

    def test_extract_pdf_reads_text_from_a_real_pdf(self):
        writer = PdfWriter()
        page = writer.add_blank_page(width=200, height=200)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {
                NameObject("/Font"): DictionaryObject(
                    {NameObject("/F1"): font}
                )
            }
        )
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 20 100 Td (Hemoglobin 13.2 g/dL) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(stream)
        output = BytesIO()
        writer.write(output)

        self.assertEqual(
            extract_pdf_text(output.getvalue()),
            "Hemoglobin 13.2 g/dL",
        )

    def test_parameter_status_requires_range_from_report(self):
        parameters = extract_medical_parameters(
            "\n".join(
                [
                    "Hemoglobin 10.1 g/dL (12.0 - 16.0)",
                    "WBC 8.0 x10^9/L",
                    "Glucose 110 mg/dL Reference: 70 to 99",
                ]
            )
        )
        by_name = {item["parameter"]: item for item in parameters}

        self.assertEqual(by_name["Hemoglobin"]["status"], "Low")
        self.assertEqual(by_name["WBC"]["status"], "Not assessed")
        self.assertIsNone(by_name["WBC"]["reference_range"])
        self.assertEqual(by_name["Glucose"]["status"], "High")
        self.assertEqual(by_name["Hemoglobin"]["unit"], "g/dL")

    def test_values_at_report_range_boundaries_are_normal(self):
        parameters = extract_medical_parameters("Platelets 150 x10^9/L range 150-400")
        self.assertEqual(parameters[0]["status"], "Normal")

    def test_summary_adds_exact_values_and_disclaimer(self):
        parameter = extract_medical_parameters("RBC 5.0 x10^12/L")[0]
        summary = format_report_summary("## Overall summary\nA brief explanation.", [parameter])
        self.assertIn("RBC", summary)
        self.assertIn("Not assessed", summary)
        self.assertIn("not a medical diagnosis", summary)

    def test_groq_summary_uses_report_safety_prompt(self):
        class FakeMessage:
            content = "## Overall summary\nEducational summary."

        class FakeChoice:
            message = FakeMessage()

        class FakeCompletion:
            choices = [FakeChoice()]

        client = type("FakeClient", (), {})()
        client.chat = type("FakeChat", (), {})()
        client.chat.completions = type("FakeCompletions", (), {})()
        client.chat.completions.create = lambda **kwargs: self._capture_completion(
            kwargs, FakeCompletion()
        )

        with patch("services.report_analyzer.Groq", return_value=client):
            result = generate_report_summary("Hemoglobin 13 g/dL", api_key="test-key")

        self.assertTrue(result["ok"])
        self.assertIn("Never diagnose", self.captured_messages[0]["content"])
        self.assertIn("Hemoglobin 13 g/dL", self.captured_messages[1]["content"])

    def _capture_completion(self, kwargs, completion):
        self.captured_messages = kwargs["messages"]
        return completion

    def test_saved_reports_are_scoped_to_user_id(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "reports.sqlite3"
            init_db(db_path)
            with get_connection(db_path) as conn:
                conn.executemany(
                    """
                    INSERT INTO users (full_name, email, password_hash)
                    VALUES (?, ?, ?)
                    """,
                    [
                        ("User One", "one@example.test", "hash"),
                        ("User Two", "two@example.test", "hash"),
                    ],
                )
                conn.commit()

            save_user_report(
                user_id=1,
                file_name="report.pdf",
                extracted_text="private report",
                ai_output="private summary",
                db_path=db_path,
            )

            self.assertEqual(len(get_user_reports(1, db_path=db_path)), 1)
            self.assertEqual(get_user_reports(2, db_path=db_path), [])


if __name__ == "__main__":
    unittest.main()
