#!/usr/bin/env python3
"""Inspect actual task-declared deliverables and the unchanged original result contract."""
import argparse,csv,hashlib,json,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from research_tools import check_contract

def _strict_json(data):
    def invalid(value):raise ValueError('Non-finite JSON value: '+value)
    return json.loads(data,parse_constant=invalid)

def _inspect(path,format_name):
    data=path.read_bytes()
    if not data:raise ValueError('Empty artifact')
    info={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'format':format_name};unchecked=[]
    if format_name=='pdf':
        try:
            import fitz
            with fitz.open(str(path)) as doc:
                if not doc.is_pdf:raise ValueError('Actual file is not a PDF; automatic image/document decoding is not PDF validation')
                if doc.needs_pass:raise ValueError('Delivered PDF requires an unavailable password')
                if len(doc)<1:raise ValueError('PDF has no pages')
                info['pages']=len(doc)
        except ImportError:
            try:
                from pypdf import PdfReader
                doc=PdfReader(str(path))
                if doc.is_encrypted and not doc.decrypt(''):raise ValueError('Delivered PDF requires an unavailable password')
                info['pages']=len(doc.pages)
                if info['pages']<1:raise ValueError('PDF has no pages')
            except ImportError:unchecked.append('No actual PDF parser available; file extension/header cannot certify a valid PDF')
    elif format_name in {'docx','xlsx','pptx'}:
        main={'docx':('word/document.xml','{http://schemas.openxmlformats.org/wordprocessingml/2006/main}document'),'xlsx':('xl/workbook.xml','{http://schemas.openxmlformats.org/spreadsheetml/2006/main}workbook'),'pptx':('ppt/presentation.xml','{http://schemas.openxmlformats.org/presentationml/2006/main}presentation')}[format_name]
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None:raise ValueError('Corrupt Office ZIP')
            for name in ['[Content_Types].xml',main[0]]:
                ET.fromstring(z.read(name))
            root=ET.fromstring(z.read(main[0]))
            if root.tag!=main[1]:raise ValueError('Office main document type differs from requested format')
        info['check']='OOXML package and main document XML parsed; content/layout still need inspection'
    elif format_name=='zip':
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None or not z.namelist():raise ValueError('Corrupt or empty source archive')
            info['members']=len(z.namelist());info['check']='ZIP CRC/member presence only; source completeness/build needs separate verification'
    elif format_name in {'png','jpg','jpeg','webp'}:
        try:
            from PIL import Image
            with Image.open(path) as im:
                expected='JPEG' if format_name in {'jpg','jpeg'} else format_name.upper()
                if im.format!=expected:raise ValueError('Actual image format differs from the requested file type')
                info['pixels']=list(im.size);im.verify()
        except ImportError:unchecked.append('No image decoder available; inspect actual preview separately')
    else:
        try:text=data.decode('utf-8-sig')
        except UnicodeDecodeError:
            if format_name in {'txt','md','tex','bib','trig','ttl','csv','tsv','json','jsonl','xml','svg','html','yaml','yml'}:raise
            unchecked.append('Unknown binary output format; use the actual case-specific tool to inspect it')
            return info,unchecked
        if not text.strip():raise ValueError('Artifact has no non-whitespace content')
        if format_name=='json':_strict_json(text)
        elif format_name=='jsonl':
            records=[_strict_json(line) for line in text.splitlines() if line.strip()];info['records']=len(records)
        elif format_name in {'csv','tsv'}:
            rows=list(csv.reader(text.splitlines(),delimiter='\t' if format_name=='tsv' else ','));info['rows']=len(rows)
        elif format_name in {'xml','svg'}:
            node=ET.fromstring(text)
            if format_name=='svg' and node.tag not in {'svg','{http://www.w3.org/2000/svg}svg'}:raise ValueError('XML root is not an SVG drawing')
            if format_name=='svg' and node.tag=='svg':unchecked.append('SVG root has no namespace; verify with the actual requested viewer')
        else:info['check']='Nonempty UTF-8 text; task-specific syntax/content not certified'
    return info,unchecked

def check_delivery(case,result,output_root,requirements):
    root=Path(output_root).resolve();errors=[];warnings=[];unchecked=[];artifacts=[]
    if not isinstance(case,dict) or not isinstance(result,dict):return {'valid':False,'status':'failed','errors':['Actual case and result must be JSON objects'],'artifacts':[],'unchecked':[]}
    contract=check_contract(case.get('output_contract'),result)
    errors.extend(contract['errors']);unchecked.extend(contract['unchecked'])
    if 'case_id' not in case or 'case_id' not in result or json.dumps(case['case_id'],sort_keys=True)!=json.dumps(result['case_id'],sort_keys=True):errors.append('case_id type/value differs from the original case')
    if not isinstance(requirements,list) or not requirements:errors.append('Provide a nonempty deliverable checklist derived from the actual task');requirements=[]
    ids=set()
    for item in requirements:
        if not isinstance(item,dict):errors.append('Every deliverable needs an object with id/path');continue
        ident=item.get('id');relative=item.get('path');required=item.get('required',True)
        if not isinstance(ident,str) or not ident or ident in ids:errors.append('Requirement IDs must be unique nonempty strings')
        if not isinstance(required,bool):errors.append(str(ident)+': required must be a boolean');continue
        ids.add(ident if isinstance(ident,str) else str(ident))
        if not isinstance(relative,str) or not relative.strip():errors.append(str(ident)+': actual output path required');continue
        path=(root/relative).resolve()
        if not path.is_relative_to(root):errors.append(str(ident)+': artifact resolves outside output root');continue
        if not path.is_file():
            message=str(ident)+': requested artifact missing: '+relative
            (errors if required else warnings).append(message);continue
        try:
            format_name=item.get('format') or path.suffix.lstrip('.').casefold()
            info,pending=_inspect(path,format_name)
            artifacts.append({'id':ident,'path':str(path.relative_to(root)),**info})
            unchecked.extend(str(ident)+': '+x for x in pending)
        except Exception as exc:errors.append(str(ident)+': '+type(exc).__name__+': '+str(exc))
    return {'valid':not errors and not unchecked,'status':'failed' if errors else 'needs_review' if unchecked else 'checked','errors':errors,'warnings':warnings,'unchecked':unchecked,'artifacts':artifacts,'contract':contract,'scope':'Original case structure and actual declared file readability only. The checklist must cover the actual task; file existence/parsing does not establish complete scientific content, correctness, source support, layout or a successful fresh build.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--case',required=True);p.add_argument('--result',required=True);p.add_argument('--requirements',required=True);p.add_argument('--output-root',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    load=lambda path:_strict_json(Path(path).read_text(encoding='utf-8-sig'))
    try:
        req=load(a.requirements)
        r=check_delivery(load(a.case),load(a.result),a.output_root,req.get('deliverables',[]) if isinstance(req,dict) else req)
    except Exception as exc:r={'valid':False,'status':'failed','errors':[type(exc).__name__+': '+str(exc)],'unchecked':[],'artifacts':[]}
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'report':str(out),'status':r['status'],'errors':r['errors'],'unchecked':r['unchecked']},ensure_ascii=False))
    return 2 if r['errors'] else 3 if r['unchecked'] else 0
if __name__=='__main__':raise SystemExit(main())
