"""
Build script v2: Merge report + appendix markdown files into a Word document.

    Input  : reports/report_draft.md
             reports/appendix_agent_log.md
    Output : reports/MSIN0097_submission.docx
             reports/_reference.docx  (auto-generated style template)

Changes v2 (2026-03-02):
    - Cover page: Module code/name, title, date, candidate number, word count
    - TOC on its own page (\\newpage before §1)
    - Justified text for Normal style
    - Times New Roman 12pt font throughout
    - Reference document created via python-docx + pandoc's default template

Dependencies:
    pypandoc    — wraps the pandoc binary; auto-downloads pandoc on first run
    python-docx — reference doc creation; auto-installed if missing

Usage:
    python scripts/build_docx.py

The script is idempotent: running it again overwrites the existing docx.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pypandoc

# ---------------------------------------------------------------------------
# Ensure python-docx is available
# ---------------------------------------------------------------------------

try:
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    print("python-docx not found — installing…")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

ROOT           = Path(__file__).parent.parent
REPORT_MD      = ROOT / "reports" / "report_draft.md"
APPENDIX_MD    = ROOT / "reports" / "appendix_agent_log.md"
OUTPUT_DOCX    = ROOT / "reports" / "MSIN0097_submission.docx"
# Write reference.docx to temp dir to avoid OneDrive/Word file-lock issues
REFERENCE_DOCX = Path(tempfile.gettempdir()) / "_msin0097_reference.docx"

# ---------------------------------------------------------------------------
# Cover page — explicit markdown (H1 renders as centred title via reference.docx)
# ---------------------------------------------------------------------------

# Raw OpenXML page break — reliably interpreted by pandoc when targeting .docx
_PAGEBREAK = (
    '\n\n```{=openxml}\n'
    '<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n'
    '```\n\n'
)

COVER_PAGE = (
    "# Predicting Road Collision Severity in the United Kingdom:"
    " A Multiclass Classification Approach Using STATS19 2024\n\n"
    "**Module:** MSIN0097 Predictive Analytics\n\n"
    "**Date:** 2 March 2026\n\n"
    "**Candidate Number:**\n\n"
    "**Word Count:**\n"
    + _PAGEBREAK
)

# Raw OpenXML block that replaces the manual markdown TOC list.
# Produces a Word auto-TOC field spanning Heading 2 (sections) and
# Heading 3 (subsections); "Table of Contents" label is a plain bold
# paragraph (not a heading style) so it does not appear inside the TOC.
_TOC_OPENXML_BLOCK = (
    '```{=openxml}\n'
    # ---- "Table of Contents" title (bold, centred, Normal style — not Heading 2)
    '<w:p>'
    '<w:pPr><w:jc w:val="center"/>'
    '<w:rPr><w:b/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>'
    '</w:pPr>'
    '<w:r>'
    '<w:rPr><w:b/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>'
    '<w:t>Table of Contents</w:t>'
    '</w:r>'
    '</w:p>\n'
    # ---- Word TOC field: Heading 2–3, with hyperlinks (\\h), hide in Web view (\\z)
    '<w:p>'
    '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
    '<w:r><w:instrText xml:space="preserve"> TOC \\o "2-3" \\h \\z </w:instrText></w:r>'
    '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
    '<w:r><w:t>[Right-click and select \u201cUpdate Field\u201d to populate the table of contents]</w:t></w:r>'
    '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
    '</w:p>\n'
    '```'
)

# ---------------------------------------------------------------------------
# Helper: create reference.docx with TNR 12pt justified styles
# ---------------------------------------------------------------------------

def _set_style_font(style, name: str = "Times New Roman", size_pt: int = 12) -> None:
    """Apply a named font + size to a docx style for all Unicode script ranges.

    Also clears the 'theme font' attributes (asciiTheme, hAnsiTheme, cstheme)
    so that Word's theme heading font cannot override the explicit TNR setting.
    """
    style.font.name = name
    style.font.size = Pt(size_pt)
    # Set font for all four script ranges so the setting takes effect in Word
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), name)
    # Clear theme-font attributes that would override the explicit font in Word
    for theme_attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        theme_qn = qn(theme_attr)
        if rFonts.get(theme_qn) is not None:
            del rFonts.attrib[theme_qn]


def create_reference_doc(path: Path, pandoc_binary: str) -> None:
    """Build a Word reference document based on pandoc's default template.

    1. Extract pandoc's built-in reference.docx (preserves all pandoc styles).
    2. Override Normal/Heading 1-3 with Times New Roman and justified alignment.
    """
    # Extract pandoc's built-in default reference.docx
    result = subprocess.run(
        [pandoc_binary, "--print-default-data-file", "reference.docx"],
        capture_output=True,
    )
    if result.returncode != 0 or not result.stdout:
        raise RuntimeError(
            f"Could not extract pandoc default reference.docx:\n{result.stderr.decode()}"
        )
    path.write_bytes(result.stdout)

    # Customise styles with python-docx
    doc = Document(str(path))

    style_specs = {
        "Normal":    ("Times New Roman", 12, False, False, WD_ALIGN_PARAGRAPH.JUSTIFY),
        "Heading 1": ("Times New Roman", 18, True,  False, WD_ALIGN_PARAGRAPH.CENTER),
        "Heading 2": ("Times New Roman", 14, True,  False, WD_ALIGN_PARAGRAPH.LEFT),
        "Heading 3": ("Times New Roman", 12, True,  True,  WD_ALIGN_PARAGRAPH.LEFT),
    }

    for style_name, (font, size, bold, italic, align) in style_specs.items():
        try:
            s = doc.styles[style_name]
            _set_style_font(s, font, size)
            s.font.bold   = bold
            s.font.italic = italic
            s.paragraph_format.alignment = align
        except KeyError:
            print(f"  Warning: style '{style_name}' not found in reference doc — skipped.")

    doc.save(str(path))
    print(f"Reference document written: {path.name}")


# ---------------------------------------------------------------------------
# Helper: fix image paths (relative → absolute forward-slash)
# ---------------------------------------------------------------------------

def fix_image_paths(md_text: str, md_file: Path) -> str:
    """Replace ../relative/image.png references with absolute paths.

    Pandoc needs to be able to locate images by path; converting to absolute
    removes any dependency on the current working directory.
    """
    base = md_file.parent

    def _replace(match: re.Match) -> str:
        alt  = match.group(1)
        path = match.group(2)
        if not path.startswith("http"):
            abs_path = (base / path).resolve()
            path = str(abs_path).replace("\\", "/")
        return f"![{alt}]({path})"

    return re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _replace, md_text)


# ---------------------------------------------------------------------------
# Helper: strip the opening title block from the report markdown
# ---------------------------------------------------------------------------

def strip_title_block(md_text: str) -> str:
    """Remove the H1 title + metadata lines at the top of report_draft.md.

    The report starts with:
        # Predicting Road Collision Severity…
        **Module:** MSIN0097 …
        **Submission deadline:** …
        ---

    These are replaced by the COVER_PAGE block so the title is not duplicated.
    Everything from the first '## ' heading (Table of Contents) onwards is kept.
    """
    lines = md_text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith("## "):
            return "".join(lines[i:])
    return md_text  # fallback: return as-is if no H2 found


# ---------------------------------------------------------------------------
# Helper: insert a page break after the TOC, before §1
# ---------------------------------------------------------------------------

def insert_toc_pagebreak(md_text: str) -> str:
    """Insert a hard page break before '## 1.' to put the TOC on its own page."""
    return md_text.replace("\n## 1.", _PAGEBREAK + "## 1.", 1)


# ---------------------------------------------------------------------------
# Helper: replace manual markdown TOC with a Word auto-TOC field
# ---------------------------------------------------------------------------

def replace_manual_toc(md_text: str) -> str:
    """Replace the hand-written numbered TOC list with a Word auto-TOC field.

    The '## Table of Contents' heading and all its numbered hyperlink lines
    (plus any trailing '---' separator) are replaced with a raw OpenXML block
    that Word resolves into a full TOC with page numbers on open/field update.
    The 'Table of Contents' label in the OpenXML is a plain bold paragraph,
    not a heading style, so it does not appear inside the generated TOC.
    """
    marker = "## Table of Contents\n"
    start = md_text.find(marker)
    if start == -1:
        return md_text  # nothing to replace

    # Find the next ## section heading (start of §1)
    next_section = md_text.find("\n## ", start + len(marker))
    if next_section == -1:
        return md_text

    # Replace everything from the TOC heading up to (but not including) the
    # next section, and emit the raw OpenXML TOC block in its place.
    return md_text[:start] + _TOC_OPENXML_BLOCK + "\n\n" + md_text[next_section + 1:]


# ---------------------------------------------------------------------------
# Helper: post-process — set all table cell text to a given font size
# ---------------------------------------------------------------------------

def set_table_font_size(docx_path: Path, size_pt: int = 10) -> None:
    """Open the output docx and set every run inside every table cell to size_pt.

    This is done as a post-processing step rather than via the reference.docx
    because pandoc does not propagate a custom table-paragraph style reliably.
    """
    doc = Document(str(docx_path))
    run_count = 0
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    # Set size on existing runs
                    for run in para.runs:
                        run.font.size = Pt(size_pt)
                        run_count += 1
                    # Also set the paragraph-level rPr default so empty runs inherit it
                    pPr = para._p.get_or_add_pPr()
                    rPr = pPr.find(qn("w:rPr"))
                    if rPr is None:
                        rPr = OxmlElement("w:rPr")
                        pPr.append(rPr)
                    for tag in ("w:sz", "w:szCs"):
                        el = rPr.find(qn(tag))
                        if el is None:
                            el = OxmlElement(tag)
                            rPr.append(el)
                        el.set(qn("w:val"), str(size_pt * 2))  # half-points
    doc.save(str(docx_path))
    print(f"  Table font size set to {size_pt}pt ({run_count} runs updated).")


# ---------------------------------------------------------------------------
# Helper: post-process — add page-number footer, blank on first (cover) page
# ---------------------------------------------------------------------------

def add_page_numbers_footer(docx_path: Path) -> None:
    """Post-process output docx: centred page numbers in footer, cover page excluded.

    Sets 'different first page header/footer' on every section so the cover
    page (page 1) displays no footer.  All subsequent pages get a centred
    PAGE field.  Page numbering begins at 2 (the TOC page).
    """
    doc = Document(str(docx_path))
    for section in doc.sections:
        # Blank first-page footer → cover page shows no page number
        section.different_first_page_header_footer = True

        # ---- Build default footer with centred PAGE field ----
        footer = section.footer
        para = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()

        # Clear any pre-existing runs while preserving paragraph properties (pPr)
        p_elem = para._p
        for child in list(p_elem):
            if child.tag != qn("w:pPr"):
                p_elem.remove(child)
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Single run that wraps the PAGE field characters
        run = para.add_run()

        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        run._r.append(fld_begin)

        instr = OxmlElement("w:instrText")
        instr.attrib["{http://www.w3.org/XML/1998/namespace}space"] = "preserve"
        instr.text = " PAGE "
        run._r.append(instr)

        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        run._r.append(fld_end)

        # First-page footer: leave empty so the cover page has no page number

    doc.save(str(docx_path))
    print("  Footer with page numbers added (cover page excluded).")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    # --- Validate inputs
    for path in (REPORT_MD, APPENDIX_MD):
        if not path.exists():
            sys.exit(f"ERROR: file not found: {path}")

    # --- Ensure pandoc binary is available
    try:
        version = pypandoc.get_pandoc_version()
        print(f"Pandoc {version} found.")
    except OSError:
        print("Pandoc binary not found — downloading (~30 MB, one-time)…")
        pypandoc.download_pandoc()
        version = pypandoc.get_pandoc_version()
        print(f"Pandoc {version} downloaded.")

    pandoc_binary = pypandoc.get_pandoc_path()

    # --- Create reference.docx (TNR 12pt, justified, correct heading styles)
    print("Creating reference document…")
    create_reference_doc(REFERENCE_DOCX, pandoc_binary)

    # --- Read markdown files
    print("Reading markdown files…")
    report_text   = REPORT_MD.read_text(encoding="utf-8")
    appendix_text = APPENDIX_MD.read_text(encoding="utf-8")

    # --- Fix image paths
    print("Resolving image paths…")
    report_text   = fix_image_paths(report_text, REPORT_MD)
    appendix_text = fix_image_paths(appendix_text, APPENDIX_MD)  # no-op; no images

    # --- Strip H1 title block (replaced by COVER_PAGE)
    print("Stripping title block…")
    report_body = strip_title_block(report_text)

    # --- Replace manual markdown TOC with a Word auto-TOC field
    print("Replacing manual TOC with Word auto-TOC field…")
    report_body = replace_manual_toc(report_body)

    # --- Insert page break after TOC, before §1
    print("Inserting TOC page break…")
    report_body = insert_toc_pagebreak(report_body)

    # --- Combine: cover page + report + page break + appendix
    print("Combining documents…")
    combined = (
        COVER_PAGE
        + report_body
        + _PAGEBREAK            # hard page break between report and appendix
        + appendix_text
    )

    # --- Convert to docx via pandoc with custom reference document
    # Write to a temp file first, then move, to avoid permission errors when
    # the output docx is already open in Word.
    import shutil
    print("Converting to Word document…")
    OUTPUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    tmp_docx = Path(tempfile.gettempdir()) / "MSIN0097_submission_tmp.docx"
    pypandoc.convert_text(
        combined,
        to="docx",
        format="markdown",
        outputfile=str(tmp_docx),
        extra_args=[
            "--standalone",
            f"--reference-doc={REFERENCE_DOCX}",
        ],
    )
    dest = OUTPUT_DOCX
    try:
        shutil.move(str(tmp_docx), str(dest))
    except PermissionError:
        # Destination locked (e.g. open in Word / OneDrive syncing).
        # Write to a sibling file instead; user can close the original and swap.
        dest = OUTPUT_DOCX.with_stem(OUTPUT_DOCX.stem + "_new")
        shutil.move(str(tmp_docx), str(dest))
        print(f"WARNING: {OUTPUT_DOCX.name} is locked — wrote to {dest.name} instead.")
        print("Close the original in Word, then rename the _new file.")

    # --- Post-process: set all table text to 10pt
    print("Post-processing table font sizes…")
    set_table_font_size(dest, size_pt=10)

    # --- Post-process: add page-number footer (blank on cover page)
    print("Adding page-number footer…")
    add_page_numbers_footer(dest)

    size_kb = dest.stat().st_size // 1024
    print(f"\nDone. Written: {dest}")
    print(f"File size : {size_kb} KB")


if __name__ == "__main__":
    main()
