"""Report aggregate recognition counts for the blank and synthetic 200q forms."""

import argparse
import logging
from pathlib import Path

import pymupdf

from backend_api.worker import DEFAULT_DPI, load_template, read_page, render_pdf_page
from s200_synth import TEMPLATE, synthetic_pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('blank', type=Path)
    parser.add_argument('--template', type=Path, default=TEMPLATE,
                        help='Recognition template, including the original kit template for comparison')
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    template = load_template(args.template)
    blank_count = blank_total = blank_pages = blank_aligned = 0
    with pymupdf.open(args.blank) as doc:
        for page in doc:
            blank_pages += 1
            try:
                row, _ = read_page(template, render_pdf_page(page, DEFAULT_DPI), 'blank.png')
            except (RuntimeError, ValueError):
                continue
            fields = row['responses']
            blank_aligned += 1
            blank_count += sum(value == '' for value in fields.values())
            blank_total += len(fields)
    print(f'Blank alignment {blank_aligned}/{blank_pages}, empty fields {blank_count}/{blank_total}')

    pages = aligned = matches = aligned_answers = id_matches = 0
    for image, expected in synthetic_pages(args.blank, load_template(TEMPLATE)):
        pages += 1
        try:
            row, _ = read_page(template, image, f'synthetic_{pages}.png')
        except (RuntimeError, ValueError):
            continue
        responses = row['responses']
        aligned += 1
        questions = [name for name in expected if name.startswith('q')]
        aligned_answers += len(questions)
        matches += sum(responses[name] == expected[name] for name in questions)
        id_matches += sum(responses[name] == expected[name] for name in expected.keys() - questions)
    print(f'Synthetic alignment {aligned}/{pages}, answers {matches}/{aligned_answers} on aligned pages, '
          f'{matches}/{pages * 200} over all pages, other fields {id_matches}/{aligned * 3}')
    return int(blank_aligned != blank_pages or blank_count != blank_total or aligned != pages or matches != pages * 200)


if __name__ == '__main__':
    raise SystemExit(main())
