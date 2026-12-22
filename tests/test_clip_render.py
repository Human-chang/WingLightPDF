# -*- coding: utf-8 -*-
"""圈選截圖不會把 CAD 圖面的細線畫成淡灰色（看起來像被修掉）。
執行：python -m unittest discover -s tests -t .
"""

from __future__ import annotations
import unittest

import fitz

from core.pdf_engine import PDFEngine

THIN = [0.03, 0.05, 0.1, 0.15]


def _engine_with_lines() -> PDFEngine:
    doc = fitz.open()
    page = doc.new_page(width=200, height=120)
    for i, w in enumerate(THIN):
        y = 20 + 20 * i + 0.37  # 不對齊像素，跟實際圖面一樣
        page.draw_line((10.3, y), (190.3, y + 3), color=(0, 0, 0), width=w)
    engine = PDFEngine()
    engine.doc = doc
    return engine


def _darkest_per_line(png: bytes, dpi: int) -> list[float]:
    pix = fitz.Pixmap(png)
    s = dpi / 72
    out = []
    for i in range(len(THIN)):
        y0, y1 = int((12 + 20 * i) * s), int((28 + 20 * i + 3) * s)
        darks = [min(pix.pixel(x, y)[0] for y in range(y0, y1)) for x in range(int(30 * s), int(170 * s), 3)]
        out.append(sum(darks) / len(darks))
    return out


class ClipThinLineTest(unittest.TestCase):
    def test_thin_lines_stay_dark(self) -> None:
        engine = _engine_with_lines()
        rect = engine.doc[0].rect
        for dpi in (300, 450, 600):
            png = engine.render_clip_high_dpi(0, rect, dpi=dpi)
            for w, v in zip(THIN, _darkest_per_line(png, dpi)):
                # 以前 0.03 pt 的線在 300 DPI 平均只有 207（接近白色 255）
                self.assertLess(v, 60, f"{dpi} DPI、{w} pt 的線太淡：{v:.0f}")

    def test_setting_is_restored_for_screen_rendering(self) -> None:
        engine = _engine_with_lines()
        before = fitz.TOOLS.show_aa_level()["graphics_min_line_width"]
        engine.render_clip_high_dpi(0, engine.doc[0].rect, dpi=300)
        self.assertEqual(fitz.TOOLS.show_aa_level()["graphics_min_line_width"], before)


if __name__ == "__main__":
    unittest.main()
