"""
_bump_fontsizes.py — Increment all explicit fontsize / labelsize values by +2.

Applies to:
  - scripts/regenerate_eda_plots.py     (all fontsize values — global)
  - notebooks/01_eda.ipynb              (cells: bwsxeps0bpq, p3b5nj5e4rj)
  - notebooks/02_preparation.ipynb      (cell:  1mkzyyg6m0g)
  - notebooks/03_modelling.ipynb        (cells: nb03-18, nb03-24, fp4m8a3k35c,
                                                d1bravruulk, yanbvkoedl, ea4zokpqa0i)

Run from project root:
    python scripts/_bump_fontsizes.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent

# Patterns: match keyword = number (int or float)
_KW_PATTERN  = re.compile(r'((?:fontsize|labelsize|title_fontsize)\s*=\s*)(\d+(?:\.\d+)?)')
_SET_PATTERN = re.compile(r'(set_fontsize\s*\()(\d+(?:\.\d+)?)')


def _inc(match: re.Match) -> str:
    prefix  = match.group(1)
    val_str = match.group(2)
    new_val = float(val_str) + 2
    # Preserve decimal vs integer representation
    if '.' in val_str:
        return f"{prefix}{new_val:.1f}"
    else:
        return f"{prefix}{int(new_val)}"


def bump_text(text: str) -> str:
    text = _KW_PATTERN.sub(_inc, text)
    text = _SET_PATTERN.sub(_inc, text)
    return text


def bump_py_file(path: Path) -> None:
    original = path.read_text(encoding='utf-8')
    updated  = bump_text(original)
    n_changed = sum(
        1 for a, b in zip(original.splitlines(), updated.splitlines()) if a != b
    )
    path.write_text(updated, encoding='utf-8')
    print(f"  {path.name}: {n_changed} lines changed")


def bump_notebook_cells(nb_path: Path, target_ids: list[str]) -> None:
    nb = json.loads(nb_path.read_text(encoding='utf-8'))
    changed = 0
    found   = []
    for cell in nb['cells']:
        cid = cell.get('id', '')
        if cid in target_ids:
            found.append(cid)
            source = cell.get('source', [])
            if isinstance(source, list):
                new_source = [bump_text(line) for line in source]
            else:
                new_source = bump_text(source)
            if new_source != source:
                cell['source'] = new_source
                changed += 1
    # Write back with 1-space indent (standard nbformat)
    nb_path.write_text(
        json.dumps(nb, ensure_ascii=False, indent=1),
        encoding='utf-8',
    )
    missing = set(target_ids) - set(found)
    if missing:
        print(f"  WARNING: cells not found in {nb_path.name}: {missing}")
    print(f"  {nb_path.name}: {changed} cells modified (found: {found})")


def main() -> None:
    print("Bumping fontsize values by +2 across all figure-generating files...\n")

    # 1. regenerate_eda_plots.py (Figures 1 & 2, and prep charts)
    bump_py_file(ROOT / "scripts" / "regenerate_eda_plots.py")

    # 2. 01_eda.ipynb — Figure 1 (eda_split_class_distribution) &
    #                    Figure 2 (eda_numeric_distributions)
    bump_notebook_cells(
        ROOT / "notebooks" / "01_eda.ipynb",
        ["bwsxeps0bpq", "p3b5nj5e4rj"],
    )

    # 3. 02_preparation.ipynb — Figure 3 (prep_binary_flags_fatal)
    bump_notebook_cells(
        ROOT / "notebooks" / "02_preparation.ipynb",
        ["1mkzyyg6m0g"],
    )

    # 4. 03_modelling.ipynb — Figures 4-9
    bump_notebook_cells(
        ROOT / "notebooks" / "03_modelling.ipynb",
        ["nb03-18", "nb03-24", "fp4m8a3k35c", "d1bravruulk", "yanbvkoedl", "ea4zokpqa0i"],
    )

    print("\nFontsize bump complete.")
    print("Next steps — regenerate PNGs:")
    print("  1. python scripts/regenerate_eda_plots.py")
    print("  2. Re-execute cell 1mkzyyg6m0g in 02_preparation.ipynb")
    print("  3. Re-execute figure cells in 03_modelling.ipynb")


if __name__ == "__main__":
    main()
