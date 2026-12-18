"""Generate deterministic, artificial marks on the first page of the blank 200q form."""

import argparse
import logging
from pathlib import Path
from random import Random

import cv2
import pymupdf

from backend_api.worker import DEFAULT_DPI, load_template, render_pdf_page
from src.utils.parsing import get_concatenated_response

NPAGES = 20
ANG = 3
LIGHT = 110
TEMPLATE = Path(__file__).resolve().parent / 'templates' / 'pragathi_200q' / 'template.json'


def synthetic_pages(blank, template):
    rng = Random(200)
    with pymupdf.open(blank) as doc:
        image = render_pdf_page(doc[0], DEFAULT_DPI)
    ops = template.image_instance_ops
    aligned = ops.apply_preprocessors('blank.png', image, template)
    if aligned is None:
        raise ValueError('Could not align the blank form')
    width, height = template.page_dimensions
    base = cv2.resize(aligned, (width, height))

    for _ in range(NPAGES):
        sheet = base.copy()
        truth = {}
        for block in template.field_blocks:
            w, h = block.bubble_dimensions
            for bubbles in block.traverse_bubbles:
                chosen = rng.choice(bubbles)
                cv2.circle(sheet, (chosen.x + w // 2, chosen.y + h // 2),
                           round(min(w, h) * 0.40), LIGHT, -1, cv2.LINE_AA)
                truth[chosen.field_label] = chosen.field_value
        matrix = cv2.getRotationMatrix2D((width / 2, height / 2), rng.uniform(-ANG, ANG), 1)
        sheet = cv2.warpAffine(sheet, matrix, (width, height), borderValue=255)
        yield sheet, get_concatenated_response(truth, template)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('blank', type=Path)
    parser.add_argument('output', type=Path, help='Output PDF containing artificial pages')
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    with pymupdf.open() as pdf:
        for image, _ in synthetic_pages(args.blank, load_template(TEMPLATE)):
            height, width = image.shape
            page = pdf.new_page(width=595.276, height=595.276 * height / width)
            ok, png = cv2.imencode('.png', image)
            if not ok:
                raise ValueError('Could not encode a synthetic page')
            page.insert_image(page.rect, stream=png.tobytes())
        pdf.save(args.output, deflate=True)
        print(f'Generated {len(pdf)} synthetic pages')


if __name__ == '__main__':
    main()
