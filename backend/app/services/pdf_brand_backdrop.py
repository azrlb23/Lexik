from __future__ import annotations

from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Flowable

TEXT_MAIN = colors.HexColor("#101820")
TEXT_SLATE = colors.HexColor("#354B60")
ICE_BLUE = colors.HexColor("#7394AC")
CONTOUR_STROKE = colors.HexColor("#EEF2F6")
FRAME_STROKE = colors.HexColor("#E2E8F0")


def draw_lexik_mark_on_canvas(canvas: Any, x: float, y: float, size: float) -> None:
    """Menggambar ikon all-rounded 07 Step Dots langsung pada canvas ReportLab."""
    s = size / 84.0
    canvas.saveState()
    canvas.setFillColor(TEXT_MAIN)
    canvas.roundRect(x + 2 * s, y + 30 * s, 22 * s, 50 * s, 11 * s, stroke=0, fill=1)
    canvas.setFillColor(ICE_BLUE)
    canvas.circle(x + 13 * s, y + 14 * s, 11 * s, stroke=0, fill=1)
    canvas.setFillColor(TEXT_SLATE)
    canvas.roundRect(x + 31 * s, y + 4 * s, 22 * s, 57 * s, 11 * s, stroke=0, fill=1)
    canvas.setFillColor(TEXT_MAIN)
    canvas.roundRect(x + 60 * s, y + 4 * s, 22 * s, 34 * s, 11 * s, stroke=0, fill=1)
    canvas.restoreState()


class LexikMarkFlowable(Flowable):
    """Ikon geometris all-rounded 07 Step Dots untuk dokumen PDF."""

    def __init__(self, size: float = 22) -> None:
        super().__init__()
        self.width = size
        self.height = size

    def draw(self) -> None:
        draw_lexik_mark_on_canvas(self.canv, 0.0, 0.0, self.width)


def draw_certificate_backdrop(canvas: Any, _doc: Any) -> None:
    """Latar motif kontur Nordic 4-sudut dan bingkai sudut membulat pada setiap halaman sertifikat."""
    canvas.saveState()
    page_w, page_h = A4
    p = canvas.beginPath()
    p.roundRect(16, 16, page_w - 32, page_h - 32, 14)
    canvas.clipPath(p, stroke=0, fill=0)

    canvas.setStrokeColor(CONTOUR_STROKE)
    canvas.setLineWidth(0.75)
    for cx, cy in ((0, page_h), (page_w, page_h), (0, 0), (page_w, 0)):
        for radius in (72, 118, 164, 210):
            canvas.circle(cx, cy, radius, stroke=1, fill=0)

    seg = (page_w - 32) / 3.0
    for idx, col in enumerate((TEXT_MAIN, TEXT_SLATE, ICE_BLUE)):
        canvas.setFillColor(col)
        canvas.rect(16 + idx * seg, page_h - 19, seg + 0.5, 3, stroke=0, fill=1)
    canvas.restoreState()

    canvas.saveState()
    canvas.setStrokeColor(FRAME_STROKE)
    canvas.setLineWidth(0.7)
    canvas.roundRect(16, 16, page_w - 32, page_h - 32, 14, stroke=1, fill=0)
    canvas.restoreState()
