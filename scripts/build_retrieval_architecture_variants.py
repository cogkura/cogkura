"""Build isolated, disposable scoring variants for the M2.1-AR review.

The output directory must not already exist. These variants are experiments;
they are not accepted production implementations.
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

_VARIANTS = ("baseline", "activation_only", "ranking_only", "neither", "inverse_frequency")


def _replace_once(source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        raise RuntimeError(f"Expected exactly one experimental anchor: {old!r}")
    return source.replace(old, new)


def build(output: Path, *, source: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    for variant in _VARIANTS:
        destination = output / variant / "src" / "cogkura"
        shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        if variant == "baseline":
            continue
        path = destination / "algorithms" / "activation.py"
        text = path.read_text()
        if variant in ("activation_only", "inverse_frequency"):
            anchor = "    accessibility_partial = (\n        _calculate_partial_match("
            match = (
                "    accessibility_match = _text_match_metrics(\n"
                "        cue.text, candidate.text, idf_weights=None,\n"
                "        precision_enabled=config.enable_text_precision_matching,\n"
                "    )\n"
            )
            text = _replace_once(text, anchor, match + anchor)
            text = _replace_once(
                text,
                "text_similarity=lambda _query, _text: text_match.coverage,",
                "text_similarity=lambda _query, _text: accessibility_match.coverage,",
            )
        if variant == "ranking_only":
            anchor = "    ranking_partial = accessibility_partial\n"
            match = (
                "    ranking_match = _text_match_metrics(\n"
                "        cue.text, candidate.text, idf_weights=None,\n"
                "        precision_enabled=config.enable_text_precision_matching,\n"
                "    )\n"
            )
            text = _replace_once(text, anchor, anchor + match)
            text = _replace_once(
                text,
                "text_similarity=lambda _query, _text: text_match.cue_fit,",
                "text_similarity=lambda _query, _text: ranking_match.cue_fit,",
            )
        if variant == "neither":
            text = _replace_once(
                text,
                "        candidate.text,\n        idf_weights=idf_weights,\n"
                "        precision_enabled=config.enable_text_precision_matching,",
                "        candidate.text,\n        idf_weights=None,\n"
                "        precision_enabled=config.enable_text_precision_matching,",
            )
        if variant == "inverse_frequency":
            text = _replace_once(
                text,
                "token: math.log((document_count + 1) / (count + 1)) + 1.0",
                "token: 1.0 + 1.0 / count",
            )
        path.write_text(text)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "src" / "cogkura"
    build(args.output, source=source)


if __name__ == "__main__":
    main()
