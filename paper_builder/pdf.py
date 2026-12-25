from io import BytesIO
from xml.sax.saxutils import escape

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image as PDFImage
from reportlab.platypus import BaseDocTemplate, Frame, FrameBreak, Flowable, Indenter, KeepTogether, NextPageTemplate, PageBreak, PageTemplate, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


from .structured import body_style, question_blocks
from .watermark import watermark_image


def artwork_image(field, max_width):
    with field.open("rb") as asset, Image.open(asset) as source:
        bitmap = BytesIO()
        source.convert("RGB").save(bitmap, "PNG")
    picture = PDFImage(bitmap)
    scale = min(.52, max_width / picture.imageWidth, 680 / picture.imageHeight)
    picture.drawWidth = picture.imageWidth * scale
    picture.drawHeight = picture.imageHeight * scale
    picture.hAlign = "LEFT"
    return picture


class InternalHeaderLogo(Flowable):
    """Enlarge artwork without changing the original header row footprint."""
    def __init__(self, raw):
        super().__init__()
        self.image = PDFImage(BytesIO(raw))
        scale = min(32 / self.image.imageHeight, 42 / self.image.imageWidth)
        self.width = self.image.imageWidth * scale
        self.height = self.image.imageHeight * scale
        self.image.drawWidth = self.width * 1.25
        self.image.drawHeight = self.height * 1.25

    def draw(self):
        self.image.drawOn(self.canv, 0, 0)


class AdaptiveQuestion(KeepTogether):
    """Avoid discarding substantial column space for unusually long questions."""
    def split(self, aW, aH):
        if getattr(self, "_wrapInfo", None) != (aW, aH):
            self.wrap(aW, aH)
        # For normal questions retain the established whole-question layout.
        # Long entries can continue only when there is room for meaningful text.
        if self._H > aH and self._H >= 300 and aH >= 180:
            return list(self._content)
        return super().split(aW, aH)


def strip_answer_marker(text, correct_option):
    marker = f"({correct_option})"
    text = text.lstrip()
    if text.startswith(marker) and (len(text) == len(marker) or text[len(marker)].isspace()):
        return text[len(marker):].lstrip()
    return text


class QuestionNumber(Flowable):
    """Draw the number in the margin on the first text baseline."""
    _ZEROSIZE = True
    keepWithNext = True

    def __init__(self, number, gutter):
        super().__init__()
        self.number = number
        self.gutter = gutter

    def draw(self):
        self.canv.setFont(body_style().fontName, body_style().fontSize)
        self.canv.drawString(-self.gutter, -body_style().fontSize, f"{self.number}.")


class FlexGap(Spacer):
    """The space after a question; stretched in a second pass to fill columns."""
    def __init__(self, gap_id, part, height):
        super().__init__(1, height)
        self.gap_id = gap_id
        self.part = part


def _gap_plan(probe, cap=40.0):
    """Spread each column's leftover space over the gaps between its questions."""
    gaps, room, last = probe["gaps"], probe["room"], {}
    frames = {}
    for gap_id, part, key, flowables_after in gaps:
        frames.setdefault(key, []).append((gap_id, flowables_after))
        last[part] = key
    plan = {}
    final_frames = set(last.values())
    for key, entries in frames.items():
        if key in final_frames:
            continue
        # The trailing gap of a column is not between two questions.
        inner = [gap_id for gap_id, after in entries if after]
        leftover = room.get(key, 0) - 1.5
        if not inner or leftover < 2:
            continue
        extra = min(cap, leftover / len(inner))
        for gap_id in inner:
            plan[gap_id] = extra
    return plan


def build_pdf(details, sections, *, answer_key=False, preview=False, mode=None):
    probe = {"gaps": [], "room": {}}
    first = _render(details, sections, answer_key=answer_key, preview=preview, mode=mode, probe=probe)
    plan = _gap_plan(probe)
    if not plan:
        return first
    return _render(details, sections, answer_key=answer_key, preview=preview, mode=mode, plan=plan)


def _render(details, sections, *, answer_key=False, preview=False, mode=None, plan=None, probe=None):
    from .typography import require_export_fonts
    if not preview:
        require_export_fonts()
    body_style()
    output = BytesIO()
    compact = bool(details.get("continuous_layout"))
    internal = bool(details.get("internal_layout"))
    two = details.get("page_columns") == "two"
    watermark = details.get("watermark") if not (preview or answer_key or mode == "answer") else ""
    document = (BaseDocTemplate if two or watermark else SimpleDocTemplate)(
        output, pagesize=A4, leftMargin=32 if compact else 40, rightMargin=32 if compact else 40,
        topMargin=30 if compact else 40, bottomMargin=34 if compact else 40,
        title=details["title"] or ("Answer Key" if answer_key else "Question Paper"),
    )
    navy = colors.black
    title = ParagraphStyle("Title", fontName="PaperSerif-Bold", fontSize=11, leading=15, alignment=TA_CENTER)
    subtitle = ParagraphStyle("Subtitle", parent=title, fontSize=11, leading=15)
    label = ParagraphStyle("Label", fontName="PaperSerif-Bold", fontSize=11, leading=14, textColor=navy)
    right_label = ParagraphStyle("RightLabel", parent=label, alignment=TA_RIGHT)
    subject_label = ParagraphStyle("Subject", parent=label, alignment=TA_CENTER)
    gutter = 28 if internal else (30 if compact else 32)
    flow = []
    width = document.width - 12
    branding = []
    if details["institution"]:
        branding.append(Paragraph(escape(details["institution"]), title))
    subtitle_parts = [escape(details["title"])] if details["title"] else []
    if details["date"]:
        subtitle_parts.append(f"({details['date']:%d-%m-%Y})")
    if subtitle_parts:
        branding.append(Paragraph("  ".join(subtitle_parts), subtitle))
    if details["logo"]:
        logo = PDFImage(BytesIO(details["logo"]))
        scale = min((64 if compact else 44) / logo.imageHeight, (80 if compact else 76) / logo.imageWidth)
        logo.drawWidth = logo.imageWidth * scale
        logo.drawHeight = logo.imageHeight * scale
        branding = [Table([[logo, branding or "", ""]], colWidths=[85, width - 170, 85],
                          style=[("VALIGN", (0, 0), (-1, -1), "MIDDLE")])]
    if internal:
        # Full-width title, compact logo and independent right-aligned exam number.
        academy = ParagraphStyle("Academy", parent=title, fontSize=15, leading=18)
        corner = ParagraphStyle("ExamCorner", parent=right_label, fontSize=10, leading=12)
        logo_cell = ""
        if details.get("logo"):
            logo_cell = InternalHeaderLogo(details["logo"])
        flow.extend([Table([[logo_cell, Paragraph(escape(details.get("exam_corner", details["title"])), corner)]],
                           colWidths=[48, width-48], style=[("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0)]),
                     Paragraph(escape(details["institution"].upper()), academy),
                     Paragraph(escape(details["title"]), subtitle)])
        flow.append(Table([[Paragraph(f"Duration: {details['duration']} min", label), Paragraph(f"Max. Marks: {details['marks']}", right_label)],
                           ["", Paragraph(f"Date: {details['date']:%d-%m-%Y}", right_label)]], colWidths=[width/2]*2,
                          style=[("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0)]))
    else:
        flow.extend(branding)
    if not internal and (details["duration"] or details["marks"]):
        duration = f"Duration: {details['duration']} min" if details["duration"] else ""
        marks = f"Max. Marks: {details['marks']}" if details["marks"] else ""
        flow.append(Table([[Paragraph(duration, label), Paragraph(marks, right_label)]],
                          colWidths=[width / 2] * 2))
    def double_rule():
        return Table([[""]], colWidths=[header_width], rowHeights=[4], style=[
            ("LINEABOVE", (0, 0), (-1, -1), .8, colors.black),
            ("LINEBELOW", (0, 0), (-1, -1), .8, colors.black),
        ])

    header_width = width
    standalone_answer = answer_key or mode == "answer"
    if standalone_answer:
        flow.append(Paragraph(escape(details.get("answer_title", "Answer Key")), subtitle))
    if flow:
        flow.extend([double_rule(), Spacer(1, 6 if compact else 12)])
    # OJAS_COVERED_CHAPTERS_PDF
    from .typography import pdf_coverage
    flow.extend(pdf_coverage(details, width))
    header_height = 0
    if two and flow:
        header_height = sum(item.wrap(width, document.height)[1] for item in flow) + (5 if internal else 24)
        flow.append(FrameBreak)
    if two:
        width = (document.width - 18) / 2 - 12

    answer_header = []
    answer_header_height = 0
    if mode == "combined":
        if subtitle_parts:
            answer_header.append(Paragraph("  ".join(subtitle_parts), subtitle))
        answer_header.extend([Paragraph(escape(details.get("answer_title", "Answer Key")), subtitle), double_rule(), Spacer(1, 12)])
        answer_header_height = sum(item.wrap(header_width, document.height)[1] for item in answer_header) + 24

    gap_ids = iter(range(1, 10 ** 9))

    def flex(gap):
        gap_id = next(gap_ids)
        return FlexGap(gap_id, current_part[0], gap + (plan or {}).get(gap_id, 0))

    current_part = [0]

    def append_entry(heading, index, entry, gap):
        if compact:
            # Keep complete ordinary questions together, including all options,
            # and attach a new subject heading to its first complete question.
            # Oversized questions are allowed to flow rather than overflow.
            group = ([heading] if index == 0 else []) + entry + [flex(3)]
            available = width - (0 if preview else gutter)
            # Indenter and QuestionNumber have zero height; measure content at
            # its actual indented width, not the full column width.
            from reportlab.platypus.flowables import _listWrapOn
            measured = [x for x in group if not isinstance(x, (Indenter, QuestionNumber))]
            _, height = _listWrapOn(measured, available, None)
            if internal:
                if index == 0:
                    heading.keepWithNext = True
                # Protect the entire consecutive assertion/reason block, even
                # when the full question must continue to another column.
                assertion = None
                for pos, block in enumerate(group):
                    if isinstance(block, Paragraph):
                        text = block.getPlainText().lstrip().lower()
                        if text.startswith("assertion"):
                            assertion = pos
                        elif text.startswith("reason") and assertion is not None:
                            for previous in group[assertion:pos]:
                                previous.keepWithNext = True
                            assertion = None
            if height <= document.height - 16:
                flow.append((AdaptiveQuestion if internal else KeepTogether)(group))
            else:
                if index == 0:
                    heading.keepWithNext = True
                flow.extend(group)
        else:
            flow.append(KeepTogether(([heading] if index == 0 else []) + entry + [flex(gap)]))

    for is_answer in ([False, True] if mode == "combined" else [standalone_answer]):
        if is_answer and mode == "combined":
            if two or watermark:
                flow.append(NextPageTemplate("AnswerStart"))
            flow.extend([PageBreak(), *answer_header])
            if two:
                flow.append(FrameBreak)
        answer_key = is_answer
        current_part[0] = int(is_answer)
        number = details["start_number"] - 1
        for section_index, (subject, questions) in enumerate(sections):
            if details.get("section_starts"):
                number = details["section_starts"][section_index] - 1
            heading = Paragraph(subject.upper(), subject_label)
            if answer_key and any(question.hint or question.structured for question in questions):
                for index, question in enumerate(questions):
                    number += 1
                    inline_answer = internal and question.structured and bool(str(question.structured.get("hint") or "").strip()) and "|" not in question.structured["hint"] and "\n" not in question.structured["hint"]
                    entry = [] if inline_answer else [Paragraph(f"({question.correct_option})", label)]
                    if question.structured:
                        content = question.structured
                        if answer_key:
                            content = {
                                **content,
                                "hint": strip_answer_marker(
                                    str(content.get("hint") or ""), question.correct_option,
                                ),
                            }
                        entry.extend(question_blocks(content, width if preview else width - gutter, answer_key=True, compact=compact, prefix=f"({question.correct_option})  " if inline_answer else ""))
                    elif question.hint:
                        entry.append(artwork_image(question.hint, width if preview else width - gutter))
                    if not preview:
                        entry = [Indenter(left=gutter), QuestionNumber(number, gutter), *entry, Indenter(left=-gutter)]
                    append_entry(heading, index, entry, 9)
                continue
            if answer_key:
                answers = []
                for question in questions:
                    number += 1
                    answers.append(f"{number}.  ({question.correct_option})")
                rows = [answers[i:i + 5] for i in range(0, len(answers), 5)]
                rows[-1] += [""] * (5 - len(rows[-1]))
                table = Table(rows, colWidths=[width / 5] * 5, hAlign="LEFT")
                table.setStyle(TableStyle([
                    ("FONTNAME", (0, 0), (-1, -1), "PaperSerif"),
                    ("FONTSIZE", (0, 0), (-1, -1), 11),
                    ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#f0f4fa"), colors.white]),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]))
                heading.keepWithNext = True
                flow.extend([heading, table, Spacer(1, 16)])
                continue
            for index, question in enumerate(questions):
                number += 1
                content_width = width if preview else width - gutter
                if question.structured:
                    entry = question_blocks(question.structured, content_width,
                                            option_layout=details.get("option_layout") or "one", compact=compact)
                else:
                    entry = [artwork_image(question.artwork, content_width)]
                if mode == "paired":
                    entry.append(Paragraph(f"Answer: ({question.correct_option})", label))
                    if question.structured:
                        entry.extend(question_blocks(question.structured, content_width, answer_key=True, compact=compact))
                    elif question.hint:
                        entry.append(artwork_image(question.hint, content_width))
                if not preview:
                    entry = [Indenter(left=gutter), QuestionNumber(number, gutter), *entry, Indenter(left=-gutter)]
                append_entry(heading, index, entry, 8)

    def footer(canvas, doc):
        canvas.setFillColor(navy)
        canvas.setFont("PaperSerif-Bold" if internal else "PaperSerif", 11)
        canvas.drawRightString(A4[0] - document.rightMargin, 20 if compact else 23, f"Page {doc.page}")
        if internal:
            canvas.setFont("PaperSerif-Bold", 9)
            canvas.drawString(document.leftMargin, 20, details["institution"].upper())

    if probe is not None:
        pending = []

        def measure(flowable):
            if getattr(document, "frame", None) is None:
                return
            key = (document.page, round(document.frame._x1), round(document.frame._y1))
            frame = document.frame
            probe["room"][key] = frame._y - frame._y1p
            if pending and pending[-1][2] == key and not isinstance(flowable, FlexGap):
                pending[-1][3] = True
            if isinstance(flowable, FlexGap):
                pending.append([flowable.gap_id, flowable.part, key, False])

        document.afterFlowable = measure
        probe["gaps"] = pending

    mark = None
    if watermark:
        payload, mark_width, mark_height = watermark_image(watermark)
        mark = ImageReader(BytesIO(payload))

    def question_mark(canvas, doc):
        if internal:
            canvas.saveState()
            canvas.setFillColor(colors.HexColor("#eeeeee"))
            canvas.setFont("PaperSerif-Bold", 65)
            canvas.translate(A4[0]/2, A4[1]/2)
            canvas.rotate(35)
            canvas.drawCentredString(0, 0, "OJAS ONE")
            canvas.restoreState()
        if mark is not None:
            canvas.drawImage(mark, (A4[0] - mark_width) / 2, (A4[1] - mark_height) / 2,
                             width=mark_width, height=mark_height, mask="auto")

    def page_start(canvas, doc):
        if internal:
            question_mark(canvas, doc)
        footer(canvas, doc)

    def page_end(canvas, doc):
        if not internal:
            question_mark(canvas, doc)

    if two:
        column_width = (document.width - 18) / 2

        def columns(height):
            return [Frame(document.leftMargin + offset, document.bottomMargin, column_width, height)
                    for offset in (0, column_width + 18)]

        def opening_frames(height):
            frames = columns(document.height - height)
            if height:
                frames.insert(0, Frame(document.leftMargin, document.bottomMargin + document.height - height,
                                       document.width, height, topPadding=0, bottomPadding=0))
            return frames

        templates = [
            PageTemplate("First", opening_frames(header_height), onPage=page_start, onPageEnd=page_end,
                         autoNextPageTemplate="Body"),
            PageTemplate("Body", columns(document.height), onPage=page_start, onPageEnd=page_end),
        ]
        if answer_header:
            templates.append(PageTemplate("AnswerStart", opening_frames(answer_header_height),
                                          onPage=footer, autoNextPageTemplate="AnswerBody"))
            templates.append(PageTemplate("AnswerBody", columns(document.height), onPage=footer))
        document.addPageTemplates(templates)
        document.build(flow)
    elif watermark:
        def page_frame():
            return Frame(document.leftMargin, document.bottomMargin, document.width, document.height)

        document.addPageTemplates([
            PageTemplate("Questions", page_frame(), onPage=page_start, onPageEnd=page_end),
            PageTemplate("AnswerStart", page_frame(), onPage=footer),
        ])
        document.build(flow)
    else:
        document.build(flow, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
