#!/usr/bin/env python3
"""Generate Life & Health process-library YAMLs from the source value-chain .docx."""

import argparse
import shutil
import sys
from pathlib import Path

from src.lh_extractor import parse_and_generate

REFERENCE_FILENAME = "product-development-and-pricing.yaml"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Parse the L&H value-chain .docx and write one YAML per "
            "value-chain function into the output directory."
        )
    )
    parser.add_argument(
        "--source-doc",
        required=True,
        metavar="PATH",
        help="Path to 'Life & Health Insurance Value Chain…docx'",
    )
    parser.add_argument(
        "--reference-yaml",
        metavar="PATH",
        help=(
            f"Path to {REFERENCE_FILENAME} — copied unchanged as the first "
            "entry in the library"
        ),
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        metavar="PATH",
        help="Directory to write generated YAML files into",
    )
    args = parser.parse_args()

    out = Path(args.output_dir)

    # Copy reference YAML first so it is the first entry
    if args.reference_yaml:
        ref_src = Path(args.reference_yaml)
        ref_dest = out / REFERENCE_FILENAME
        if ref_dest.exists():
            print(f"Skipping reference YAML copy — {ref_dest} already exists.")
        else:
            out.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ref_src, ref_dest)
            print(f"Copied reference YAML -> {ref_dest.name}")

    try:
        print("Parsing source document…")
        written = parse_and_generate(args.source_doc, args.output_dir)
        print(f"Done. {len(written)} file(s) written:")
        for p in written:
            print(f"  {p.name}")
    except (ValueError, Exception) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
