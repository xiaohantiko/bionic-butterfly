"""Render the four-page LCEDA workflow from the adjacent Markdown, with public hyperlinks."""
import html
import os
from pathlib import Path
import posixpath
import re
from urllib.parse import quote, urlparse

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

HERE = Path(__file__).resolve().parent
FONT = os.environ.get('CJK_FONT', '/Library/Fonts/Arial Unicode.ttf')
pdfmetrics.registerFont(TTFont('Guide', FONT))
pdfmetrics.registerFontFamily('Guide', normal='Guide', bold='Guide', italic='Guide', boldItalic='Guide')
DARK = '#132E39'
TEAL = '#00665E'
BLUE = '#145A80'
BODY = '#263E48'
PALE = '#E9F2EE'
RULE = '#CCDAD6'
PAGE_TITLE = '怎样在嘉立创验证蝴蝶主板'
ROOT = 'https://github.com/xiaohantiko/bionic-butterfly/blob/main/'
FOLDER = 'verification/2026-12-03-system/howto'


def style(name, size=11, leading=18, color=BODY):
    return ParagraphStyle(name, fontName='Guide', fontSize=size, leading=leading, textColor=color,
                          wordWrap='CJK', spaceAfter=0, splitLongWords=1)


def destination(path):
    if urlparse(path).scheme:
        return path
    normalized=posixpath.normpath(posixpath.join(FOLDER,path))
    return ROOT + quote(normalized, safe='/')


def rich(s):
    s=html.escape(s)
    def link(match):
        label, href=match.groups()
        return '<a href="'+html.escape(destination(html.unescape(href)),quote=True)+'" color="'+BLUE+'"><u>'+label+'</u></a>'
    s=re.sub(r'\[([^\]]+)\]\(([^() ]+)\)',link,s)
    s=re.sub(r'\*\*([^*]+)\*\*',r'<font color="#00665E">\1</font>',s)
    return re.sub(r'`([^`]+)`',r'<font color="#153D64">\1</font>',s)


def decorate(c, doc):
    w,h=A4
    c.saveState();c.setTitle(PAGE_TITLE);c.setAuthor('赵栩晗')
    c.setFillColor(TEAL);c.rect(0,h-9,w,9,stroke=0,fill=1)
    c.setFont('Guide',11);c.drawString(42,h-38,'四翼仿生蝴蝶  /  MB0.5 台架板')
    c.setFillColor(DARK);c.drawRightString(w-42,h-38,'嘉立创 EDA 专业版 3.2.186 · Mac')
    c.setStrokeColor(RULE);c.line(42,42,w-42,42)
    c.setFillColor(BODY);c.setFont('Guide',9);c.drawString(42,26,'赵栩晗  ·  2026-12-03')
    c.drawRightString(w-42,26,f'{doc.page} / 4');c.restoreState()


def build():
    raw=(HERE/'README.md').read_text()
    pages=re.split(r'\n## ',raw)[1:]
    assert len(pages)==4
    out=HERE/'嘉立创EDA主板测试操作指南.pdf'
    doc=SimpleDocTemplate(str(out), pagesize=A4, leftMargin=38, rightMargin=38, topMargin=58,bottomMargin=54,
                          title=PAGE_TITLE,author='赵栩晗')
    body=style('body'); cells=style('cells',10.25,15.9)
    head=style('table-heading',10.5,16,'#FFFFFF')
    flow=[]
    for idx,section in enumerate(pages):
        if idx: flow.append(PageBreak())
        title,txt=section.split('\n',1)
        name=re.sub(r'^\d+\s*','',title)
        flow.extend((Paragraph(PAGE_TITLE,style('doc-name',10,15,TEAL)),Spacer(1,6),
                     Paragraph(name,style('page-name',24,30,DARK)),Spacer(1,16)))
        for block in re.split(r'\n\s*\n',txt.strip()):
            if block.startswith('!['):
                root=Path(os.environ['PROJECT_ROOT']) if 'PROJECT_ROOT' in os.environ else HERE.parents[2]
                preview=root/'hardware/mb05/preview/board-traces.png'
                figure=Image(str(preview),width=163,height=130.4)
                figure.hAlign='LEFT'
                flow.append(figure)
            elif block.startswith('|'):
                data=[]
                for line in block.splitlines():
                    values=[v.strip() for v in line.strip().strip('|').split('|')]
                    if re.fullmatch(r'[-:]+',values[0]):continue
                    fmt=head if not data else cells
                    data.append([Paragraph(rich(v),fmt) for v in values])
                widths=([125,166,204] if idx==0 else [135,147,213]) if len(data[0])==3 else [216,279]
                table=Table(data,colWidths=widths,hAlign='LEFT')
                table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor(TEAL)),
                    ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#F3F7F5'),colors.white]),
                    ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),
                    ('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),6),
                    ('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,-1),(-1,-1),0.65,colors.HexColor(RULE))]))
                flow.append(table)
            elif block.startswith('```'):
                code=block.splitlines()[1:-1]
                para=Paragraph('<br/>'.join(html.escape(line) for line in code),style('command',10.3,15,'#173E53'))
                box=Table([[para]],colWidths=[495],hAlign='LEFT')
                box.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor(PALE)),('LEFTPADDING',(0,0),(-1,-1),9),
                                         ('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
                flow.append(box)
            else:
                flow.append(Paragraph(rich(' '.join(block.splitlines())),body))
            flow.append(Spacer(1,11))
    doc.build(flow,onFirstPage=decorate,onLaterPages=decorate)

if __name__=='__main__':
    build()
