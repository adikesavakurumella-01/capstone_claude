#!/usr/bin/env python3
"""End-to-end pipeline: ingest .docx → transform → generate YAML."""

import argparse
import sys

from src.ingestion import DocxReader, IngestionError
from src.transformer import transform
from src.generator import generate


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert a process .docx into per-process YAML files."
    )
    parser.add_argument("--source-doc", required=True, metavar="PATH",
                        help="Path to the source .docx file")
    parser.add_argument("--output-dir", required=True, metavar="PATH",
                        help="Directory to write generated YAML files into")
    args = parser.parse_args()

    try:
        print("Reading source document…")
        raw = DocxReader(args.source_doc).extract()

        print("Transforming…")
        library = transform(raw)

        print("Generating YAML…")
        written = generate(library, args.output_dir)

        print(f"Done. {len(written)} file(s) written.")
    except IngestionError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        # Catch-all for unexpected failures (e.g. missing/corrupt source file
        # raised by python-docx) so no stack trace or internal file path is
        # ever leaked to stderr.
        print(f"Error: failed to process source document ({type(exc).__name__}: {exc})",
              file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
