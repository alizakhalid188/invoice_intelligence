from datetime import date

import pytest

from app.utils.pdf_extractor import (
    _parse_amount,
    _parse_date,
    extract_invoice_record,
)


PDF_LINES = [
    "TAX INVOICE",
    "ABC Suppliers Ltd",
    "123 Market Street",
    "Invoice Number: INV-1001",
    "Invoice Date: 01 Nov 2026",
    "Due Date: 01 Dec 2026",
    "Subtotal: $20,000.00",
    "VAT (20%): $4,000.00",
    "Total Amount Due: $24,000.00",
    "Email: accounts@abcsuppliers.com",
    "VAT Number: GB123456789",
]


def make_pdf(lines: list[str]) -> bytes:
    """Build a minimal text-based PDF without extra test dependencies."""

    def escape(value: str) -> str:
        return (
            value.replace("\\", "\\\\")
            .replace("(", "\\(")
            .replace(")", "\\)")
        )

    content = ["BT", "/F1 12 Tf", "50 760 Td", "18 TL"]
    content.extend(f"({escape(line)}) Tj T*" for line in lines)
    content.append("ET")
    stream = "\n".join(content).encode("latin-1")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
        ),
        (
            b"<< /Length "
            + str(len(stream)).encode()
            + b" >>\nstream\n"
            + stream
            + b"\nendstream"
        ),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []

    for number, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{number} 0 obj\n".encode() + obj + b"\nendobj\n"

    xref_position = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n".encode()
    pdf += b"0000000000 65535 f \n"

    for offset in offsets:
        pdf += f"{offset:010d} 00000 n \n".encode()

    pdf += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_position}\n%%EOF\n"
    ).encode()

    return bytes(pdf)


def test_extracts_invoice_fields_from_text_pdf():
    record = extract_invoice_record(make_pdf(PDF_LINES))

    assert record["vendor_name"] == "ABC Suppliers Ltd"
    assert record["invoice_number"] == "INV-1001"
    assert record["invoice_date"] == date(2026, 11, 1)
    assert record["due_date"] == date(2026, 12, 1)
    assert record["amount"] == 24000.0
    assert record["tax_amount"] == 4000.0
    assert record["vendor_email"] == "accounts@abcsuppliers.com"
    assert record["tax_number"] == "GB123456789"


def test_extracts_compact_currency_amount():
    lines = [
        line.replace("Total Amount Due: $24,000.00", "Total Amount Due: USD24000.00")
        for line in PDF_LINES
    ]

    record = extract_invoice_record(make_pdf(lines))

    assert record["amount"] == 24000.0


def test_rejects_pdf_without_text_layer():
    with pytest.raises(ValueError, match="no selectable text"):
        extract_invoice_record(make_pdf([]))


def test_pdf_upload_is_scored_through_the_normal_pipeline(
    client,
    onboarded_company,
):
    response = client.post(
        "/api/invoices/upload",
        files={
            "file": (
                "invoice.pdf",
                make_pdf(PDF_LINES),
                "application/pdf",
            )
        },
        headers={
            "Authorization": f"Bearer {onboarded_company['access_token']}"
        },
    )

    assert response.status_code == 200

    body = response.json()["data"]

    assert body["total_records"] == 1
    assert body["imported"] == 1
    assert body["invalid_count"] == 0
    assert len(body["predictions"]) == 1

    prediction = body["predictions"][0]

    assert prediction["vendor_name"] == "ABC Suppliers Ltd"
    assert prediction["invoice_number"] == "INV-1001"
    assert prediction["invoice_date"] == "2026-11-01"
    assert prediction["due_date"] == "2026-12-01"
    assert prediction["amount"] == 24000.0
    assert prediction["tax_amount"] == 4000.0
    assert prediction["risk_level"] in {"Low", "Medium", "High"}
    assert "model_used" in prediction


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1,234.56", 1234.56),
        ("1.234,56", 1234.56),
        ("1.250.000", 1250000.0),
        ("(25.00)", -25.0),
        ("USD 25,000.00", 25000.0),
        ("USD25,000.00", 25000.0),
    ],
)
def test_parses_international_amount_formats(raw, expected):
    assert _parse_amount(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2026-11-01", date(2026, 11, 1)),
        ("01 Nov 2026", date(2026, 11, 1)),
        ("November 1, 2026", date(2026, 11, 1)),
        ("11/01/2026", date(2026, 1, 11)),
    ],
)
def test_parses_common_invoice_date_formats(raw, expected):
    assert _parse_date(raw) == expected
