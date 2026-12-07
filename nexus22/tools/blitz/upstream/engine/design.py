"""Word design tokens adapted from static/style.css (print-friendly)."""
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT

NAVY='102B49'; BLUE='1761AD'; INK='384E65'; MUTED='607286'; LINE='DCE5EE'
PALE='F3F6FA'; SUMMARY='EDF3FA'; GOLD='D4AE36'
BADGES={'C00000':('F9E4E7','AD2737'),'E36C09':('FCECD9','A95811'),
        '2878B5':('E1EDF9','2466A2'),'00A050':('E5F3EA','24744E')}

def element(parent,tag,**attrs):
    old=parent.find(qn('w:'+tag))
    if old is not None: parent.remove(old)
    e=OxmlElement('w:'+tag)
    for k,v in attrs.items(): e.set(qn('w:'+k),str(v))
    parent.append(e); return e

def remove(parent,*tags):
    for tag in tags:
        for e in parent.findall(qn('w:'+tag)): parent.remove(e)

def border(parent,tag,**edges):
    b=element(parent,tag)
    for edge,spec in edges.items():
        if spec is None: element(b,edge,val='nil')
        else: element(b,edge,val='single',sz=spec[0],color=spec[1],space=0)

def cell_style(c,fill='FFFFFF',pad=(70,120,70,120),edges=None,top=False):
    pr=c._tc.get_or_add_tcPr()
    element(pr,'shd',val='clear',color='auto',fill=fill)
    m=element(pr,'tcMar')
    for k,v in zip(('top','left','bottom','right'),pad): element(m,k,w=v,type='dxa')
    border(pr,'tcBorders',**(edges or dict(top=None,left=None,bottom=(4,LINE),right=None)))
    c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP if top else WD_CELL_VERTICAL_ALIGNMENT.CENTER

def table_style(t):
    t.autofit=False
    border(t._tbl.tblPr,'tblBorders',**dict(top=None,left=None,bottom=None,right=None,insideH=None,insideV=None))
    for row in t.rows:
        trpr=row._tr.get_or_add_trPr()
        remove(trpr,'trHeight')
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_before=Pt(0)
                p.paragraph_format.space_after=Pt(0)
                p.paragraph_format.line_spacing=1.05
                p.paragraph_format.keep_with_next=False

def style_para(p, before=0,after=0,line=1.12,keep=False):
    f=p.paragraph_format; f.space_before=Pt(before); f.space_after=Pt(after); f.line_spacing=line; f.keep_with_next=keep
    f.widow_control=True
    return p

def recolor(p,size,color,bold=None):
    for r in p.runs:
        r.font.name='Calibri'; r.font.size=Pt(size); r.font.color.rgb=RGBColor.from_string(color)
        if bold is not None: r.bold=bold

def style_master(d):
    """Restyle the existing 33-node master, preserving all branding parts."""
    from docx.text.paragraph import Paragraph
    from docx.table import Table
    b=list(d.element.body)
    assert len(b)==33
    for i in (1,3,6,24):
        p=Paragraph(b[i],d); element(p._p.get_or_add_pPr(),'shd',val='clear',color='auto',fill=BLUE)
        style_para(p,6 if i in (1,3) else 0,7,1.28,True); recolor(p,11,'FFFFFF',True)
    p=Paragraph(b[0],d); style_para(p,0,8,1.1,True); recolor(p,10,MUTED,True)
    p=Paragraph(b[5],d); style_para(p,8,0,1.15); recolor(p,9,MUTED)
    for i in (7,8,10,12,14,16,18,20,22,25,27):
        p=Paragraph(b[i],d); remove(p._p.get_or_add_pPr(),'pBdr','shd')
        style_para(p,4 if i not in (7,8) else 0,2 if i!=8 else 5,1.05,True)
        recolor(p,17 if i==8 else 11,NAVY,True)
    for i in (11,13,15,19,23,28):
        p=Paragraph(b[i],d); style_para(p,0,1.5,1.05); recolor(p,10.5,INK)
    for i in (2,9):
        t=Table(b[i],d); table_style(t)
        for j,row in enumerate(t.rows):
            for k,c in enumerate(row.cells):
                if i==2:
                    cell_style(c,PALE,(100,145,100,145),dict(top=(18,GOLD) if j==0 else None,left=(20,'FFFFFF'),right=(20,'FFFFFF'),bottom=None),top=True)
                elif i==9:
                    cell_style(c,SUMMARY,(65,160,65,160),dict(top=None,bottom=None,left=(20,BLUE),right=None),top=True)
                for p in c.paragraphs:
                    recolor(p,10 if i==2 else 9.5,NAVY if (j==0 or k==0) else INK)

    # Data tables 4, 17, 21, 26 and 29 retain the classic master styling.
    p=Paragraph(b[30],d)
    for r in p.runs:
        pr=r._r.get_or_add_rPr(); sh=pr.find(qn('w:shd'))
        if sh is not None:
            key=sh.get(qn('w:fill'))
            if key in BADGES:
                bg,fg=BADGES[key]; sh.set(qn('w:fill'),bg); r.font.color.rgb=RGBColor.from_string(fg)
        r.font.name='Calibri'
