"""Build final documents from approved snapshots, never from mutable question rows."""
from base64 import b64decode
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image
from django.core.files.storage import default_storage
from django.conf import settings
from paper_builder.pdf import build_pdf
from paper_builder.typography import font_status, require_export_fonts

MAX_ASSET=12_000_000
MAX_ARCHIVE=80_000_000
LEGACY_FILES=('Question_Paper.pdf','Question_Paper.docx','Answer_Key.pdf','Answer_Key.docx','Detailed_Solutions.pdf','Detailed_Solutions.docx')
FILES=('Question_Paper.pdf','Detailed_Solutions.pdf')

class SnapshotImage:
    def __init__(self, payload): self.payload=payload
    def open(self, mode='rb'): return BytesIO(self.payload)


def read_image(path):
    if not path: return None
    if not isinstance(path,str) or path.startswith('/') or '\\' in path or '..' in path.split('/'):
        raise ValueError('Invalid snapshot image path.')
    with default_storage.open(path,'rb') as f: data=f.read(MAX_ASSET+1)
    if len(data)>MAX_ASSET: raise ValueError('Question image exceeds size limit.')
    with Image.open(BytesIO(data)) as im:
        if max(im.size)>10000 or im.width*im.height>40_000_000: raise ValueError('Question image exceeds pixel limit.')
        im.verify()
    return SnapshotImage(data)


def snapshot_rows(section_data):
    result=[]; missing=[]
    for section in section_data:
        rows=[]
        for e in section['selections']:
            content=e.get('structured') or {}
            number=section['start']+e['slot']
            if content:
                if not isinstance(content,dict) or not isinstance(content.get('stem'),str) or not content['stem'].strip() or not isinstance(content.get('options'),list) or len(content['options'])!=4 or any(not isinstance(x,str) or not x.strip() for x in content['options']): raise ValueError(f'Question {number}: invalid structured content.')
                for asset in content.get('diagrams',[]):
                    payload=b64decode(asset['png'],validate=True)
                    if len(payload)>MAX_ASSET: raise ValueError(f'Question {number}: diagram too large.')
                    with Image.open(BytesIO(payload)) as im: im.verify()
                if e.get('visual') and not any(x.get('placement')=='question' and x.get('png') for x in content.get('diagrams',[])): raise ValueError(f'Question {number}: missing required diagram.')
                content={**content,'diagrams':content.get('diagrams',[])}
                if not str(content.get('hint') or '').strip() and not any(x.get('placement')=='hint' for x in content['diagrams']):
                    missing.append(number);content['hint']='Solution unavailable in the question bank.'
                else: content['hint']=content.get('hint') or ''
                artwork=hint=None
            else:
                artwork=read_image(e.get('artwork'));hint=read_image(e.get('hint'))
                if not artwork: raise ValueError(f'Question {number}: question artwork missing.')
                if not hint: missing.append(number)
            rows.append(SimpleNamespace(structured=content,artwork=artwork,hint=hint,correct_option=e['answer']))
        result.append((section['section'].title(),rows))
    return result,missing


def logo_bytes():
    path=Path(settings.BASE_DIR)/'mobile'/'assets'/'icon.png'
    if not path.is_file(): raise ValueError('Existing OJAS ONE logo icon is missing: mobile/assets/icon.png')
    with Image.open(path) as im:
        im.thumbnail((400,400));out=BytesIO();im.convert('RGBA').save(out,'PNG')
    return out.getvalue()


def key_documents(details,sections):
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from paper_builder.typography import word_fonts, finalize_word_fonts
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Spacer
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.enums import TA_CENTER
    from xml.sax.saxutils import escape
    from paper_builder.word import add_picture
    require_export_fonts()
    doc=Document();word_fonts(doc);sec=doc.sections[0]
    sec.page_width,sec.page_height=Pt(595.28),Pt(841.89)
    sec.left_margin=sec.right_margin=sec.top_margin=sec.bottom_margin=Pt(40)
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;add_picture(p,details['logo'],72)
    font_status();style=ParagraphStyle('Key',fontName='PaperSerif',fontSize=11,leading=15)
    title=ParagraphStyle('KeyTitle',parent=style,fontName='PaperSerif-Bold',alignment=TA_CENTER)
    from reportlab.platypus import Image as PDFImage
    logo=PDFImage(BytesIO(details['logo']),width=72,height=72);logo.hAlign='CENTER'
    flow=[logo]
    for text in (details['institution'],details['title']+' | '+details['date'].strftime('%d-%m-%Y'),'Answer Key'):
        p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run(text).bold=True
        flow.append(Paragraph(escape(text),title))
    flow.append(Spacer(1,12))
    for start,(label,rows) in zip(details['section_starts'],sections):
        doc.add_heading(label.upper(),level=2);flow.append(Paragraph(escape(label.upper()),title))
        values=[f'{start+i}. ({q.correct_option})' for i,q in enumerate(rows)]
        grid=[values[i:i+5] for i in range(0,len(values),5)]
        grid[-1]+=['']*(5-len(grid[-1]));table=doc.add_table(rows=0,cols=5);table.style='Table Grid'
        for row in grid:
            cells=table.add_row().cells
            for cell,value in zip(cells,row): cell.text=value
        pdf_table=Table(grid,colWidths=[100]*5)
        pdf_table.setStyle(TableStyle([('FONTNAME',(0,0),(-1,-1),'PaperSerif'),('FONTSIZE',(0,0),(-1,-1),11),('GRID',(0,0),(-1,-1),.35,colors.grey),('BOTTOMPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5)]))
        flow.extend([pdf_table,Spacer(1,12)])
    pdf=BytesIO();SimpleDocTemplate(pdf,pagesize=A4,leftMargin=40,rightMargin=40,topMargin=40,bottomMargin=40).build(flow)
    finalize_word_fonts(doc)
    word=BytesIO();doc.save(word);return pdf.getvalue(),word.getvalue()


def render_archive(paper,section_data):
    status=require_export_fonts()
    sections,missing=snapshot_rows(section_data)
    details={'institution':'OJAS ONE ACADEMY OF EXCELLENCE','continuous_layout':True,'internal_layout':True,'exam_corner':f"{ {'nmt':'NEET MODEL EXAM (NMT)'}.get(paper.template,paper.get_template_display())} – {paper.test_number}",'title':f"{ {'nmt':'NMT (NEET MODEL TEST)'}.get(paper.template,paper.get_template_display())} – {paper.test_number}" + (f' | {paper.batch}' if paper.template not in ('nmt',) else ''),'date':paper.exam_date,'duration':paper.duration,'marks':4*sum(len(q) for _,q in sections),'logo':logo_bytes(),'page_columns':'two','option_layout':'two','start_number':1,'section_starts':[s['start'] for s in section_data],'watermark':'','answer_title':'Detailed Solutions'}
    # Use approved order for every output. A missing explanation is explicit, never invented.
    solution_sections=[]
    for start,(label,rows) in zip(details['section_starts'],sections):
        converted=[]
        for i,q in enumerate(rows):
            if start+i in missing and not q.structured:
                converted.append(SimpleNamespace(structured={'stem':'','options':[],'hint':'Solution unavailable in the question bank.','diagrams':[]},artwork=None,hint=None,correct_option=q.correct_option))
            else: converted.append(q)
        solution_sections.append((label,converted))
    question_pdf=build_pdf(details,sections,mode='question')
    solution_pdf=build_pdf(details,solution_sections,mode='answer')
    out=BytesIO()
    with ZipFile(out,'w',ZIP_DEFLATED) as z:
        for name,blob in zip(FILES,(question_pdf,solution_pdf)):
            if not blob: raise ValueError('Empty generated document.')
            z.writestr(name,blob)
    archive=out.getvalue()
    if len(archive)>MAX_ARCHIVE: raise ValueError('Final archive exceeds 80 MB; reduce oversized artwork before retrying.')
    return archive,{'missing_solutions':missing,'font':status['pdf_font'],'marks':details['marks'],'files':list(FILES)}
