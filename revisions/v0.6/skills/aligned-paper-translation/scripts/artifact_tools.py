#!/usr/bin/env python3
"""Create editable OOXML from supplied content; actual rendering is a separate step."""
import argparse,csv,difflib,hashlib,json,shutil,subprocess,tempfile,zipfile
from datetime import datetime,timezone
from pathlib import Path
from xml.etree import ElementTree as ET
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
ET.register_namespace('w',W)
def el(name,attrs=None,text=None):
    e=ET.Element('{'+W+'}'+name,{'{'+W+'}'+k:str(v) for k,v in (attrs or {}).items()})
    if text is not None:e.text=str(text)
    return e
def run(text,deleted=False):
    r=el('r')
    for i,line in enumerate(str(text).split('\n')):
        if i:r.append(el('br'))
        t=el('delText' if deleted else 't',text=line);t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');r.append(t)
    return r
def paragraph(text='',heading=None):
    p=el('p')
    if heading:
        prop=el('pPr');prop.append(el('pStyle',{'val':'Heading1'}));p.append(prop)
    p.append(run(text));return p
def write_docx(path,title,blocks):
    """Blocks: text, heading, table rows, or before/after revision. No source layout claim."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    doc=el('document');body=el('body');doc.append(body)
    if title:body.append(paragraph(title,True))
    revision=0;stamp=datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    for block in blocks:
        if isinstance(block,str):body.append(paragraph(block));continue
        if 'table' in block:
            table=el('tbl');prop=el('tblPr');prop.append(el('tblW',{'w':'0','type':'auto'}));table.append(prop)
            for row in block['table']:
                tr=el('tr')
                for value in row:
                    cell=el('tc');cell.append(paragraph(value));tr.append(cell)
                table.append(tr)
            body.append(table)
        elif 'before' in block and 'after' in block:
            p=el('p');before=str(block['before']);after=str(block['after'])
            a=before.split(keepends=True) if '\n' in before else before.split(' ')
            b=after.split(keepends=True) if '\n' in after else after.split(' ')
            # Character spans retain exact whitespace and punctuation in accepted/rejected views.
            for tag,i,j,k,l in difflib.SequenceMatcher(None,before,after,autojunk=False).get_opcodes():
                if tag=='equal':p.append(run(before[i:j]));continue
                if tag in {'replace','delete'}:
                    revision+=1;node=el('del',{'id':revision,'author':'Skill revision','date':stamp});node.append(run(before[i:j],True));p.append(node)
                if tag in {'replace','insert'}:
                    revision+=1;node=el('ins',{'id':revision,'author':'Skill revision','date':stamp});node.append(run(after[k:l]));p.append(node)
            body.append(p)
        elif 'heading' in block:body.append(paragraph(block['heading'],True))
        else:body.append(paragraph(block.get('text','')))
    section=el('sectPr');section.append(el('pgSz',{'w':11906,'h':16838}));section.append(el('pgMar',{'top':1134,'right':1134,'bottom':1134,'left':1134}));body.append(section)
    styles=el('styles');normal=el('style',{'type':'paragraph','default':'1','styleId':'Normal'});normal.append(el('name',{'val':'Normal'}));rp=el('rPr');rp.append(el('rFonts',{'ascii':'Times New Roman','hAnsi':'Times New Roman','eastAsia':'SimSun'}));rp.append(el('sz',{'val':22}));normal.append(rp);styles.append(normal)
    heading=el('style',{'type':'paragraph','styleId':'Heading1'});heading.append(el('name',{'val':'heading 1'}));heading.append(el('basedOn',{'val':'Normal'}));hr=el('rPr');hr.append(el('b'));hr.append(el('sz',{'val':28}));heading.append(hr);styles.append(heading)
    content='''<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>'''
    rootrels='''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'''
    docrels='''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'''
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',content);z.writestr('_rels/.rels',rootrels);z.writestr('word/_rels/document.xml.rels',docrels)
        z.writestr('word/document.xml',ET.tostring(doc,encoding='utf-8',xml_declaration=True));z.writestr('word/styles.xml',ET.tostring(styles,encoding='utf-8',xml_declaration=True))
    return str(path)
def write_csv(path,rows,columns):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore');writer.writeheader();writer.writerows(rows)
def read_docx(path):
    path=Path(path);sha=hashlib.sha256(path.read_bytes()).hexdigest();sid=path.stem+':'+sha[:12];ns={'w':W}
    with zipfile.ZipFile(path) as z:root=ET.fromstring(z.read('word/document.xml'))
    body=root.find('w:body',ns);segments=[];paragraph_index=0;table_index=0
    def content(node):
        parts=[]
        for e in node.iter():
            if e.tag=='{'+W+'}t':parts.append(e.text or '')
            elif e.tag=='{'+W+'}tab':parts.append('\t')
            elif e.tag in {'{'+W+'}br','{'+W+'}cr'}:parts.append('\n')
        return ''.join(parts)
    for block in body:
        if block.tag=='{'+W+'}p':
            paragraph_index+=1;text=content(block)
            if text.strip():segments.append({'id':f'{sid}:p{paragraph_index}','paragraph':paragraph_index,'text':text,'locator':f'body/paragraph/{paragraph_index}'})
        elif block.tag=='{'+W+'}tbl':
            table_index+=1
            for row_index,row in enumerate(block.findall('w:tr',ns),1):
                column=1
                for cell_index,cell in enumerate(row.findall('w:tc',ns),1):
                    span=cell.find('w:tcPr/w:gridSpan',ns);width=int(span.get('{'+W+'}val','1')) if span is not None else 1
                    merge=cell.find('w:tcPr/w:vMerge',ns)
                    text='\n'.join(content(p) for p in cell.findall('w:p',ns))
                    segments.append({'id':f'{sid}:t{table_index}:r{row_index}:c{column}','text':text,'table':table_index,'row':row_index,'column':column,'column_span':width,'vertical_merge':None if merge is None else merge.get('{'+W+'}val','continue'),'locator':f'table/{table_index}/row/{row_index}/cell/{cell_index}'})
                    column+=width
    return {'source_id':sid,'path':str(path),'sha256':sha,'segments':segments,'parser':'OOXML paragraph/table cells','limitations':['Positions are OOXML locators, not rendered page numbers. Insertions included and deleted-text runs excluded; inspect revision state if original/rejected view is required.','Nested tables, text boxes, headers, footers, equations and layout need original-file inspection.']}
def render_docx(path,out,timeout=60):
    exe=shutil.which('libreoffice') or shutil.which('soffice')
    if not exe:return {'status':'missing_tool','reason':'No LibreOffice found; no rendered DOCX preview claimed'}
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    # Fresh directory prevents a stale PDF from being claimed after a failed conversion.
    fresh=Path(tempfile.mkdtemp(prefix='preview-',dir=out));profile=fresh/'profile'
    command=[exe,'-env:UserInstallation='+profile.resolve().as_uri(),'--headless','--convert-to','pdf','--outdir',str(fresh),str(Path(path).resolve())]
    try:p=subprocess.run(command,capture_output=True,text=True,timeout=timeout)
    except subprocess.TimeoutExpired:return {'status':'timeout','command':command}
    pdf=fresh/(Path(path).stem+'.pdf')
    return {'status':'success' if p.returncode==0 and pdf.is_file() and pdf.stat().st_size else 'failed','pdf':str(pdf) if pdf.is_file() and pdf.stat().st_size else None,'command':command,'exit_code':p.returncode,'log':p.stdout+'\n'+p.stderr}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['docx','render','extract']);p.add_argument('--input',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    if a.command=='docx':
        obj=json.loads(Path(a.input).read_text(encoding='utf-8-sig'));result={'status':'created','docx':write_docx(a.out,obj.get('title',''),obj['blocks']),'scope':'New editable document from supplied blocks; original template/layout not preserved automatically'}
    elif a.command=='extract':
        result=read_docx(a.input);Path(a.out).parent.mkdir(parents=True,exist_ok=True);Path(a.out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');result={'status':'extracted','report':a.out}
    else:result=render_docx(a.input,a.out)
    print(json.dumps(result,ensure_ascii=False));return 0 if result['status'] in {'created','success','extracted'} else 2
if __name__=='__main__':raise SystemExit(main())
