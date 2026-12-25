"""OMR answer sheet and one-page answer grid for a paper (or one set of it).

The OMR sheet has a bubble row (1)–(4) per question, numbered exactly like the
paper, with name, roll number and signature boxes. The answer grid is the same
layout with the correct bubble filled, so a teacher can check a sheet by
laying it over, or read the key at a glance.
"""
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROWS = 25          # questions per column
COLUMNS = 4        # columns per page
INK = colors.HexColor("#17243b")
MUTED = colors.HexColor("#6b7686")
LINE = colors.HexColor("#c9d1dc")
TINT = colors.HexColor("#f3f5f9")


def numbered(sections, start):
    """[(number, correct_option, section_label)] in paper order."""
    out, n = [], start
    for label, questions in sections:
        for q in questions:
            out.append((n, q.correct_option, label))
            n += 1
    return out


def build_omr(details, sections, *, answers=False):
    rows = numbered(sections, details.get("start_number") or 1)
    output = BytesIO()
    width, height = A4
    c = canvas.Canvas(output, pagesize=A4)
    title = details.get("title") or "Question Paper"
    c.setTitle(("Answer Grid · " if answers else "OMR Sheet · ") + title)
    per_page = ROWS * COLUMNS
    pages = max(1, -(-len(rows) // per_page))
    margin = 34
    for page in range(pages):
        top = height - margin
        c.setFillColor(INK)
        if details.get("institution"):
            c.setFont("Helvetica-Bold", 13)
            c.drawCentredString(width / 2, top - 4, details["institution"][:90])
            top -= 18
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(width / 2, top - 4, title[:110])
        top -= 18
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(colors.HexColor("#147f7b") if answers else INK)
        c.drawCentredString(width / 2, top - 4, "ANSWER GRID (TEACHER COPY)" if answers else "OMR ANSWER SHEET")
        c.setFillColor(INK)
        top -= 16
        if page == 0 and not answers:
            box_w = (width - 2 * margin - 16) / 3
            for i, name in enumerate(("Name", "Roll No.", "Signature")):
                x = margin + i * (box_w + 8)
                c.setStrokeColor(LINE)
                c.roundRect(x, top - 34, box_w, 30, 4, stroke=1, fill=0)
                c.setFont("Helvetica", 7.5)
                c.setFillColor(MUTED)
                c.drawString(x + 6, top - 12, name.upper())
                c.setFillColor(INK)
            top -= 44
            c.setFont("Helvetica", 7.5)
            c.setFillColor(MUTED)
            c.drawCentredString(width / 2, top - 2, "Darken one circle completely for each question with a blue or black ball pen. Do not use pencil or whitener.")
            c.setFillColor(INK)
            top -= 14
        elif page == 0:
            total = len(rows)
            c.setFont("Helvetica", 8)
            c.setFillColor(MUTED)
            c.drawCentredString(width / 2, top - 2, f"{total} questions · Q{rows[0][0]}–{rows[-1][0]}" if rows else "")
            c.setFillColor(INK)
            top -= 14
        chunk = rows[page * per_page:(page + 1) * per_page]
        col_w = (width - 2 * margin) / COLUMNS
        row_h = min(24, (top - margin - 24) / ROWS)
        for col in range(COLUMNS):
            items = chunk[col * ROWS:(col + 1) * ROWS]
            if not items:
                continue
            x0 = margin + col * col_w
            c.setFillColor(TINT)
            c.roundRect(x0 + 3, top - row_h * len(items) - 18, col_w - 6, row_h * len(items) + 16, 6, stroke=0, fill=1)
            c.setFillColor(MUTED)
            c.setFont("Helvetica-Bold", 7)
            for k in range(4):
                c.drawCentredString(x0 + 44 + k * 22, top - 10, str(k + 1))
            for r, (number, correct, _label) in enumerate(items):
                y = top - 22 - r * row_h - row_h / 2 + 6
                c.setFillColor(INK)
                c.setFont("Helvetica-Bold", 8.5)
                c.drawRightString(x0 + 28, y - 3, str(number))
                for k in range(4):
                    cx = x0 + 44 + k * 22
                    filled = answers and correct == k + 1
                    c.setStrokeColor(INK if filled else MUTED)
                    c.setLineWidth(0.8)
                    c.setFillColor(INK if filled else colors.white)
                    c.circle(cx, y, 6.3, stroke=1, fill=1)
                    if not filled:
                        c.setFillColor(MUTED)
                        c.setFont("Helvetica", 6)
                        c.drawCentredString(cx, y - 2, str(k + 1))
        c.setFont("Helvetica", 7)
        c.setFillColor(MUTED)
        c.drawCentredString(width / 2, margin - 14, f"Page {page + 1} of {pages}")
        c.showPage()
    c.save()
    return output.getvalue()
