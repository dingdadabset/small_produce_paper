"""PDF text extraction module for the Thesis Review System.

Implements basic PDF text extraction using only the standard library.

LIMITATION: This parser uses regex-based extraction of Tj/TJ text operators
with direct byte-to-UTF-8 decoding. It works for simple Latin-text PDFs but
will NOT correctly extract text from CIDFont-based Chinese PDFs (which use
glyph indices and ToUnicode CMap mappings). Most Chinese academic papers use
CIDFont encoding, so this parser will return empty or garbled text for them.

For production use with Chinese PDFs, consider using an external tool as a
fallback:
  - pdftotext (from poppler-utils): subprocess.run(['pdftotext', filepath, '-'])
  - pdfminer.six (Python library, if third-party packages are allowed)
"""

import logging
import zlib
import re

logger = logging.getLogger(__name__)


class PDFParser:
    """Extracts text content from PDF files."""

    def extract_text(self, filepath):
        """Extract text from a PDF file.

        Args:
            filepath: Path to the PDF file.

        Returns:
            dict with keys:
                - pages: list of {page_num: int, text: str}
                - total_pages: int
        """
        try:
            with open(filepath, "rb") as f:
                data = f.read()
            return self._parse_pdf_binary(data)
        except Exception:
            try:
                return self.extract_text_simple(filepath)
            except Exception:
                return {"pages": [], "total_pages": 0}

    def extract_text_from_bytes(self, data):
        """Extract text from PDF bytes.

        Args:
            data: PDF file content as bytes.

        Returns:
            dict with keys:
                - pages: list of {page_num: int, text: str}
                - total_pages: int
        """
        try:
            return self._parse_pdf_binary(data)
        except Exception:
            try:
                return self._extract_text_simple_from_bytes(data)
            except Exception:
                return {"pages": [], "total_pages": 0}

    def _parse_pdf_binary(self, data):
        """Parse PDF binary data to extract text.

        Looks for text streams between BT/ET markers and attempts
        zlib decompression for FlateDecode streams.
        """
        pages = []
        page_texts = []

        # Find stream objects and attempt to decompress
        stream_pattern = rb"stream\r?\n(.*?)\r?\nendstream"
        streams = re.findall(stream_pattern, data, re.DOTALL)

        all_text = []
        for stream_data in streams:
            text = self._extract_stream_text(stream_data)
            if text.strip():
                all_text.append(text)

        # Also try to extract text directly from BT/ET blocks in raw data
        bt_et_pattern = rb"BT\s*(.*?)\s*ET"
        bt_blocks = re.findall(bt_et_pattern, data, re.DOTALL)
        for block in bt_blocks:
            text = self._extract_text_from_bt_block(block)
            if text.strip():
                all_text.append(text)

        # Count pages by /Type /Page occurrences (not /Pages)
        page_count = len(re.findall(rb"/Type\s*/Page(?!\w)", data))
        if page_count == 0:
            page_count = max(1, len(all_text)) if all_text else 0

        # Distribute text across pages
        if all_text:
            combined = "\n".join(all_text)
            if page_count > 0:
                # Split text evenly across detected pages
                chunk_size = max(1, len(combined) // page_count)
                for i in range(page_count):
                    start = i * chunk_size
                    end = start + chunk_size if i < page_count - 1 else len(combined)
                    page_text = combined[start:end].strip()
                    pages.append({"page_num": i + 1, "text": page_text})
            else:
                pages.append({"page_num": 1, "text": combined})
                page_count = 1
        else:
            # No text found - likely a CIDFont-based Chinese PDF or scanned document.
            # See module docstring for recommended fallbacks (e.g. pdftotext).
            logger.warning(
                "PDF text extraction returned no text. "
                "If this is a Chinese PDF, it likely uses CIDFont encoding "
                "which this parser cannot decode. Consider using pdftotext as a fallback."
            )
            for i in range(max(page_count, 1)):
                pages.append({"page_num": i + 1, "text": ""})
            if page_count == 0:
                page_count = 1

        return {"pages": pages, "total_pages": page_count}

    def _extract_stream_text(self, stream_data):
        """Extract text from a PDF stream, attempting decompression."""
        text = ""
        # Try zlib decompression (FlateDecode)
        try:
            decompressed = zlib.decompress(stream_data)
            text = self._extract_text_operators(decompressed)
        except (zlib.error, Exception):
            # Try without decompression
            text = self._extract_text_operators(stream_data)
        return text

    def _extract_text_operators(self, data):
        """Extract text from PDF text operators (Tj, TJ, ')."""
        texts = []
        # Match text showing operators
        # Tj: (text) Tj
        tj_pattern = rb"\((.*?)\)\s*Tj"
        for match in re.finditer(tj_pattern, data):
            text = match.group(1)
            try:
                texts.append(text.decode("utf-8", errors="replace"))
            except Exception:
                texts.append(text.decode("latin-1", errors="replace"))

        # TJ: [(text)(text)] TJ
        tj_array_pattern = rb"\[(.*?)\]\s*TJ"
        for match in re.finditer(tj_array_pattern, data, re.DOTALL):
            content = match.group(1)
            for text_match in re.finditer(rb"\((.*?)\)", content):
                text = text_match.group(1)
                try:
                    texts.append(text.decode("utf-8", errors="replace"))
                except Exception:
                    texts.append(text.decode("latin-1", errors="replace"))

        return " ".join(texts)

    def _extract_text_from_bt_block(self, block):
        """Extract readable text from a BT/ET text block."""
        return self._extract_text_operators(block)

    def extract_text_simple(self, filepath):
        """Simple fallback text extraction.

        Reads the file and splits on form-feed characters or page markers.
        """
        with open(filepath, "rb") as f:
            data = f.read()
        return self._extract_text_simple_from_bytes(data)

    def _extract_text_simple_from_bytes(self, data):
        """Simple text extraction from bytes."""
        try:
            text = data.decode("utf-8", errors="replace")
        except Exception:
            text = data.decode("latin-1", errors="replace")

        # Split on form-feed characters
        raw_pages = text.split("\f")
        if len(raw_pages) <= 1:
            # Try splitting on common page markers
            raw_pages = re.split(r"(?=%%Page:)", text)

        pages = []
        for i, page_text in enumerate(raw_pages):
            cleaned = page_text.strip()
            if cleaned:
                pages.append({"page_num": i + 1, "text": cleaned})

        if not pages:
            pages.append({"page_num": 1, "text": text.strip()})

        return {"pages": pages, "total_pages": len(pages)}
