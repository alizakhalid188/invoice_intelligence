"""Extract a single invoice record from a text-based PDF.

PDFs do not carry a schema, so this module reads the document text with
``pypdf`` and uses label-based heuristics for the fields the risk model needs:
vendor, invoice number, invoice/due dates, amount and tax. The returned dict
uses the same keys as a CSV/XLSX row, which lets ``process_invoices`` validate
and score PDF uploads through exactly the same pipeline.

Only text-based PDFs are supported. Scanned/image-only PDFs contain no text
layer and must be run through OCR before upload; we raise a clear error instead
of silently scoring an empty invoice.
"""

from __future__ import annotations

import re
from datetime import datetime
from io import BytesIO

from dateutil import parser as date_parser
from pypdf import PasswordType, PdfReader


_CURRENCY = (
    r"(?:US\$|USD|EUR|GBP|INR|PKR|AED|SAR|CAD|AUD|CHF|JPY|CNY|RMB|"
    r"[$€£₹¥])"
)

# Currency symbols/codes and a number that keeps thousands separators and
# either decimal-comma or decimal-dot notation.
_NUMBER = (
    r"(?<![\w])"
    rf"(?:{_CURRENCY}\s*)?"
    r"(?:\(?-?(?:\d{1,3}(?:[,\s]\d{3})+|\d+)(?:[.,]\d{1,2})?\)?)"
    r"(?![\w%])"
)

_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
    r"dec(?:ember)?)"
)

_DATE_TOKEN = (
    r"(?:"
    rf"\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTH}\.?\s+\d{{2,4}}"
    r"|"
    rf"{_MONTH}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{2,4}}"
    r"|"
    r"\d{4}[-/.]\d{1,2}[-/.]\d{1,2}"
    r"|"
    r"\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}"
    r")"
)

_INVOICE_NUMBER_VALUE = (
    r"(?=[A-Za-z0-9._/\-]*\d)"
    r"[A-Za-z0-9][A-Za-z0-9._/\-]{1,39}"
)

_EMAIL = r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"

_INVOICE_NUMBER_LABELS = (
    r"\b(?:invoice|inv)\s*(?:number|no\.?|num(?:ber)?|#|id)",
    r"\b(?:document|bill|reference|ref)\s*(?:number|no\.?|#|id)",
)

_INVOICE_DATE_LABELS = (
    r"\binvoice\s*date",
    r"\bdate\s*of\s*issue",
    r"\b(?:issue|issued|billing)\s*(?:date|on)",
    r"\bdate\b",
)

_DUE_DATE_LABELS = (
    r"\bdue\s*date",
    r"\bdate\s*due",
    r"\bpayment\s*due(?:\s*date)?",
    r"\bdue\s*(?:on|by)",
    r"\bpay\s*by",
)

# Ordered from most specific to most generic. The first label that yields a
# value wins, and within a label the bottom-most occurrence wins (invoice
# totals sit at the end of the document).
_AMOUNT_LABELS = (
    r"(?:total\s*amount\s*due|amount\s*due|balance\s*due|"
    r"invoice\s*amount\s*due|net\s*amount\s*due)",
    r"(?:grand\s*total|invoice\s*grand\s*total)",
    r"(?:invoice\s*total|total\s*invoice\s*amount|total\s*payable|"
    r"amount\s*payable|total\s*due|amount\s*to\s*pay)",
    r"total\s*amount",
    r"(?<!sub)(?<!sub\s)total"
    r"(?!\s*(?:tax|vat|gst|discount|qty|quantity|items|units))",
)

_AMOUNT_SKIP = (
    r"\b(?:sub\s*-?\s*total|tax|vat|gst|discount|shipping|freight|"
    r"deposit|previous|outstanding|late\s*fee|interest)\b"
)

_TAX_LABELS = (
    r"(?:sales\s*tax|vat|gst|total\s*tax|tax\s*amount)\b",
    r"\btax\b",
)

_TAX_SKIP = (
    r"\b(?:tax|vat|gst)\s*(?:id|number|no\.?|registration|rate|invoice)\b"
)

_VENDOR_LABELS = (
    r"\b(?:bill(?:ed)?\s*from|sold\s*by|issued\s*by)\b",
    r"\b(?:vendor|supplier|seller|merchant)(?:\s*name)?\b",
    r"\bfrom\b\s*:",
)

_TAX_NUMBER_LABELS = (
    r"\b(?:vat|gst|tax|abn|ntn|ein|tin|pan)\s*(?:registration\s*)?"
    r"(?:number|no\.?|id|#)",
    r"\btax\s*id\b",
)

_TEXT_VALUE = r"[A-Za-z0-9][^\n]{0,120}"

_DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%Y.%m.%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d.%m.%Y",
    "%d/%m/%y",
    "%d-%m-%y",
    "%d.%m.%y",
    "%d %b %Y",
    "%d %B %Y",
    "%d-%b-%Y",
    "%d-%B-%Y",
    "%b %d, %Y",
    "%B %d, %Y",
    "%b %d %Y",
    "%B %d %Y",
)


def extract_invoice_record(content: bytes) -> dict:
    """Return one canonical invoice record from PDF ``content``.

    Raises:
        ValueError: the PDF cannot be read, has no text layer, or does not
            expose enough invoice fields to score safely.
    """

    text = _extract_text(content)
    lines = _clean_lines(text)

    if not lines:
        raise ValueError(
            "The PDF contains no selectable text. Scanned PDFs need OCR "
            "before they can be uploaded."
        )

    record = {
        "vendor_name": _extract_vendor_name(lines),
        "invoice_number": _extract_invoice_number(lines),
        "invoice_date": _extract_invoice_date(lines),
        "due_date": _extract_due_date(lines),
        "amount": _extract_total_amount(lines),
        "tax_amount": 0.0,
        "vendor_email": _extract_email(text),
        "tax_number": _extract_tax_number(lines),
    }

    tax_amount = _extract_tax_amount(lines)

    if tax_amount is not None and (
        record["amount"] is None or tax_amount <= record["amount"]
    ):
        record["tax_amount"] = tax_amount

    missing = [
        label
        for key, label in (
            ("vendor_name", "vendor name"),
            ("invoice_number", "invoice number"),
            ("invoice_date", "invoice date"),
            ("amount", "invoice amount"),
        )
        if record[key] is None
    ]

    if missing:
        raise ValueError(
            "Could not read the following fields from the PDF: "
            f"{', '.join(missing)}. Upload a text-based invoice PDF or use "
            "the CSV/XLSX template."
        )

    return record


def _extract_text(content: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(content))
    except Exception as error:  # noqa: BLE001 - malformed user upload
        raise ValueError(
            "The uploaded file could not be read as a PDF."
        ) from error

    if reader.is_encrypted:
        # Many invoices are encrypted with an empty password, which pypdf can
        # still open. Anything else needs the password before upload.
        try:
            password_type = reader.decrypt("")
        except Exception as error:  # noqa: BLE001 - pypdf raises several types
            raise ValueError(
                "The PDF is password-protected and cannot be read."
            ) from error

        if password_type == PasswordType.NOT_DECRYPTED:
            raise ValueError(
                "The PDF is password-protected and cannot be read."
            )

    chunks = []

    for page in reader.pages:
        try:
            page_text = page.extract_text() or ""
        except Exception as error:  # noqa: BLE001 - malformed content streams
            raise ValueError(
                "The PDF contains a page that could not be read."
            ) from error

        if not page_text.strip():
            # Layout mode can recover text from some producer-generated PDFs
            # where the default extraction order returns nothing.
            try:
                page_text = page.extract_text(extraction_mode="layout") or ""
            except Exception:  # noqa: BLE001 - optional fallback only
                page_text = ""

        chunks.append(page_text)

    return "\n".join(chunks)


def _clean_lines(text: str) -> list[str]:
    lines = []

    for raw_line in text.replace("\x00", " ").splitlines():
        # Collapse runs of spaces but keep at least one so word boundaries are
        # preserved when labels and values share a line.
        line = re.sub(r"[ \t]+", " ", raw_line).strip()

        if line:
            lines.append(line)

    return lines


def _iter_label_values(
    lines: list[str],
    label_pattern: str,
    value_pattern: str = _NUMBER,
    skip_pattern: str | None = None,
):
    """Yield ``(line_index, value)`` for a label and the value beside it.

    A value is only taken from the next line when the label occupies the whole
    line. This prevents a label such as ``Tax (10%)`` from accidentally
    borrowing the amount on the following row.
    """

    label_re = re.compile(label_pattern, re.IGNORECASE)

    for index, line in enumerate(lines):
        match = label_re.search(line)

        if not match:
            continue

        if skip_pattern and re.search(skip_pattern, line, re.IGNORECASE):
            continue

        tail = line[match.end():].strip(" \t:：#-–—")
        value_match = re.search(value_pattern, tail, re.IGNORECASE)

        if value_match:
            yield index, value_match.group(0)
            continue

        if tail:
            continue

        if index + 1 < len(lines):
            next_line = lines[index + 1].strip()
            value_match = re.search(value_pattern, next_line, re.IGNORECASE)

            if value_match:
                yield index, value_match.group(0)


def _parse_amount(raw_value: str) -> float | None:
    text = raw_value.strip()

    if not text or "%" in text:
        return None

    negative = text.startswith("(") and text.endswith(")")
    text = re.sub(r"[^\d.,]", "", text)

    if not text:
        return None

    has_dot = "." in text
    has_comma = "," in text

    if has_dot and has_comma:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif has_comma:
        if re.fullmatch(r"\d{1,3}(?:,\d{3})+", text):
            text = text.replace(",", "")
        else:
            text = text.replace(",", ".")
    elif has_dot and re.fullmatch(r"\d{1,3}(?:\.\d{3})+", text):
        # European thousands separators, e.g. ``1.250.000``.
        text = text.replace(".", "")

    try:
        value = float(text)
    except ValueError:
        return None

    return -value if negative else value


def _extract_total_amount(lines: list[str]) -> float | None:
    for position, label in enumerate(_AMOUNT_LABELS):
        # The generic "total" label is the one most likely to catch a tax or
        # subtotal row, so only it gets the extra exclusion filter.
        skip = _AMOUNT_SKIP if position == len(_AMOUNT_LABELS) - 1 else None
        candidates = [
            value
            for _, value in _iter_label_values(lines, label, skip_pattern=skip)
        ]

        for raw_value in reversed(candidates):
            amount = _parse_amount(raw_value)

            if amount is not None and amount > 0:
                return amount

    # Last resort for unlabelled totals: take the largest decimal amount at
    # the bottom of the document, ignoring date/tax/percentage rows.
    for line in reversed(lines):
        if re.search(_AMOUNT_SKIP, line, re.IGNORECASE):
            continue

        if re.search(_DATE_TOKEN, line, re.IGNORECASE):
            continue

        values = []

        for match in re.finditer(_NUMBER, line):
            raw_value = match.group(0)

            if not re.search(r"[.,]\d{2}|\d[,\s]\d{3}", raw_value):
                continue

            amount = _parse_amount(raw_value)

            if amount is not None and amount > 0:
                values.append(amount)

        if values:
            return max(values)

    return None


def _extract_tax_amount(lines: list[str]) -> float | None:
    for label in _TAX_LABELS:
        candidates = [
            value
            for _, value in _iter_label_values(
                lines,
                label,
                skip_pattern=_TAX_SKIP,
            )
        ]

        for raw_value in reversed(candidates):
            amount = _parse_amount(raw_value)

            if amount is not None and amount >= 0:
                return amount

    return None


def _extract_invoice_number(lines: list[str]) -> str | None:
    for label in _INVOICE_NUMBER_LABELS:
        candidates = [
            _clean_invoice_number(value)
            for _, value in _iter_label_values(
                lines,
                label,
                value_pattern=_INVOICE_NUMBER_VALUE,
            )
        ]

        for value in reversed(candidates):
            if value:
                return value

    # Unlabelled fallback for documents such as "INVOICE INV-1001".
    for line in lines:
        match = re.search(
            r"\b(?:inv|invoice)[\s#:./-]*([A-Za-z0-9][A-Za-z0-9._/-]*\d"
            r"[A-Za-z0-9._/-]*)",
            line,
            re.IGNORECASE,
        )

        if match:
            value = _clean_invoice_number(match.group(1))

            if value:
                return value

    return None


def _clean_invoice_number(value: str) -> str | None:
    value = value.strip(" \t:：#-–—.")

    if len(value) < 2 or not re.search(r"\d", value):
        return None

    # Reject values that are actually dates.
    if re.fullmatch(r"\d{4}[-/.]\d{1,2}[-/.]\d{1,2}", value):
        return None

    return value


def _extract_invoice_date(lines: list[str]):
    for label in _INVOICE_DATE_LABELS:
        skip = None if label != r"\bdate\b" else r"\bdue\b|payment\s*due"
        candidates = [
            value
            for _, value in _iter_label_values(
                lines,
                label,
                value_pattern=_DATE_TOKEN,
                skip_pattern=skip,
            )
        ]

        for raw_value in reversed(candidates):
            parsed = _parse_date(raw_value)

            if parsed:
                return parsed

    # Fall back to the first date in the document when no label is present,
    # but never borrow a due date: that would change the payment-terms feature
    # and therefore the model's reasoning.
    for line in lines:
        if re.search(r"\bdue\b|payment\s*due", line, re.IGNORECASE):
            continue

        match = re.search(_DATE_TOKEN, line, re.IGNORECASE)

        if match:
            parsed = _parse_date(match.group(0))

            if parsed:
                return parsed

    return None


def _extract_due_date(lines: list[str]):
    for label in _DUE_DATE_LABELS:
        candidates = [
            value
            for _, value in _iter_label_values(
                lines,
                label,
                value_pattern=_DATE_TOKEN,
            )
        ]

        for raw_value in reversed(candidates):
            parsed = _parse_date(raw_value)

            if parsed:
                return parsed

    return None


def _parse_date(raw_value: str):
    value = raw_value.strip(" \t.,;:")
    value = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", value, flags=re.IGNORECASE)

    for date_format in _DATE_FORMATS:
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            continue

    try:
        # Ambiguous numeric dates are read day-first, which matches the
        # majority of non-US invoice formats. Month names avoid the ambiguity
        # entirely.
        return date_parser.parse(value, dayfirst=True, fuzzy=False).date()
    except (ValueError, OverflowError):
        return None


def _extract_vendor_name(lines: list[str]) -> str | None:
    for label in _VENDOR_LABELS:
        candidates = [
            _clean_text_value(value)
            for _, value in _iter_label_values(
                lines,
                label,
                value_pattern=_TEXT_VALUE,
            )
        ]

        for value in reversed(candidates):
            if value:
                return value

    return _guess_vendor_from_header(lines)


def _guess_vendor_from_header(lines: list[str]) -> str | None:
    ignored = {
        "invoice",
        "tax invoice",
        "commercial invoice",
        "proforma invoice",
        "receipt",
        "bill to",
        "ship to",
        "purchase order",
    }

    for line in lines[:12]:
        candidate = _clean_text_value(line)

        if not candidate:
            continue

        lowered = candidate.casefold()

        if lowered in ignored:
            continue

        if len(candidate) > 80 or not re.search(r"[A-Za-z]{2,}", candidate):
            continue

        if re.search(
            r"@|https?://|www\.|\b(?:invoice|receipt|page|date|due|amount|"
            r"total|tax|vat|gst|bill\s*to|ship\s*to|po\s*(?:number|no)|"
            r"purchase\s*order)\b",
            candidate,
            re.IGNORECASE,
        ):
            continue

        if re.fullmatch(r"[\d\s\-–—.,:/()]+", candidate):
            continue

        return candidate

    return None


def _clean_text_value(value: str) -> str | None:
    value = value.strip(" \t:：#-–—.;,")
    value = re.sub(r"\s{2,}", " ", value)

    if not value:
        return None

    return value[:120]


def _extract_email(text: str) -> str | None:
    match = re.search(_EMAIL, text, re.IGNORECASE)

    return match.group(0) if match else None


def _extract_tax_number(lines: list[str]) -> str | None:
    for label in _TAX_NUMBER_LABELS:
        candidates = [
            value
            for _, value in _iter_label_values(
                lines,
                label,
                value_pattern=r"[A-Za-z0-9][A-Za-z0-9 .\-/]{2,29}",
            )
        ]

        for value in reversed(candidates):
            cleaned = value.strip(" \t:：#-–—.")

            if cleaned and re.search(r"\d", cleaned):
                return cleaned[:40]

    return None
