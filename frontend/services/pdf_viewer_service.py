import pymupdf
import re
from difflib import SequenceMatcher


def normalize_word(word):
    return re.sub(r"[^\w]", "", word.casefold())


def render_pdf_page(pdf_path, page_number, source_text=None):
    with pymupdf.open(pdf_path) as document:

        total_pages = len(document)

        page_number = max(
            1, min(page_number, total_pages)
        )

        page = document[page_number - 1]
        highlighted = False

        if source_text:
            # Extract words and their PDF coordinates
            words = page.get_text("words")

            page_words = []
            rectangles = []

            for word in words:
                normalized = normalize_word(word[4])

                if normalized:
                    page_words.append(normalized)
                    rectangles.append(
                        pymupdf.Rect(word[:4])
                    )

            source_words = [
                normalize_word(word)
                for word in source_text.split()
            ]

            source_words = [
                word for word in source_words if word
            ]

            # Match retrieved text against original PDF
            matcher = SequenceMatcher(
                None,
                source_words,
                page_words,
                autojunk=False
            )

            blocks = [
                block
                for block in matcher.get_matching_blocks()
                if block.size >= 5
            ]

            matched_words = sum(
                block.size for block in blocks
            )

            coverage = (
                matched_words / len(source_words)
                if source_words else 0
            )

            # Avoid highlighting unreliable matches
            if coverage >= 0.65:
                for block in blocks:
                    for index in range(
                        block.b,
                        block.b + block.size
                    ):
                        annotation = page.add_highlight_annot(
                            rectangles[index]
                        )

                        annotation.set_colors(
                            stroke=(1, 1, 0)
                        )

                        annotation.update(opacity=0.4)

                highlighted = True

        # Render the annotated PDF page
        pixmap = page.get_pixmap(
            matrix=pymupdf.Matrix(1.8, 1.8),
            alpha=False
        )

        return {
            "image": pixmap.tobytes("png"),
            "page_number": page_number,
            "total_pages": total_pages,
            "highlighted": highlighted
        }