#!/usr/bin/env python3
"""Discover actual inputs, inspect actual files, validate original output contracts."""
import argparse,hashlib,json,math,os,platform,shutil,subprocess,sys,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

def load(path):
    def fail(x):raise ValueError('Non-finite JSON token: '+x)
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),parse_constant=fail)

def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    data=json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)
    tmp=path.with_name(path.name+'.tmp');tmp.write_text(data,encoding='utf-8');tmp.replace(path)

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def file_info(path):
    p=Path(path);d={'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)}
    if not d['bytes']:raise ValueError('Empty artifact: '+str(p))
    ext=p.suffix.lower()
    if ext in {'.json','.jsonl'}:
        if ext=='.json':load(p)
        else:
            for line in p.read_text(encoding='utf-8').splitlines():json.loads(line)
    elif ext=='.pdf':
        import fitz
        with fitz.open(p) as doc:
            if not doc.is_pdf or doc.needs_pass or not len(doc):raise ValueError('Not a readable PDF')
            d.update(pages=len(doc),page_sizes_pt=[[float(x.rect.width),float(x.rect.height)] for x in doc])
    elif ext in {'.png','.tiff','.tif','.jpg','.jpeg'}:
        from PIL import Image
        with Image.open(p) as im:
            im.load();dpi=im.info.get('dpi');d.update(format=im.format,size=list(im.size),mode=im.mode,dpi=[float(x) for x in dpi] if dpi else None)
    elif ext in {'.pptx','.xlsx','.docx'}:
        main={'.pptx':'ppt/presentation.xml','.xlsx':'xl/workbook.xml','.docx':'word/document.xml'}[ext]
        with zipfile.ZipFile(p) as z:
            if z.testzip():raise ValueError('Corrupt Office archive')
            ET.fromstring(z.read('[Content_Types].xml'));ET.fromstring(z.read(main))
            d['structural_check']='OOXML parsed; rendering and semantic correctness require separate checks'
    elif ext=='.svg':
        root=ET.parse(p).getroot()
        if root.tag.split('}')[-1]!='svg':raise ValueError('Not an SVG root')
        d['viewBox']=root.get('viewBox')
    return d

def inspect(case_path):
    case_path=Path(case_path);case=load(case_path);base=case_path.parent
    return {'case_id':case.get('case_id'),'case_keys':list(case),'output_contract':case.get('output_contract'),
      'input_files':[{'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(base.rglob('*')) if p.is_file() and not p.is_symlink()],
      'runtime':{'python':platform.python_version(),'tools':{x:shutil.which(x) for x in ['soffice','libreoffice','gs','inkscape','rsvg-convert','pdftoppm','fc-match']}}}

def check_result(case_path,result_path,artifacts=None):
    case=load(case_path);result=load(result_path);errors=[];unchecked=[];contract=case.get('output_contract')
    if 'case_id' not in case:unchecked.append('Input does not declare case_id; inspect actual task')
    elif type(result.get('case_id')) is not type(case['case_id']) or result.get('case_id')!=case['case_id']:errors.append('case_id must preserve original value and type')
    if isinstance(contract,dict) and any(k in contract for k in ['$schema','properties','type','$ref','allOf']):
        try:
            import jsonschema
            validator=jsonschema.validators.validator_for(contract);validator.check_schema(contract)
            # Formal case schemas are data. External network schema resolution is not needed for local case schemas.
            for err in validator(contract).iter_errors(result):errors.append('/'.join(map(str,err.path))+': '+err.message)
        except ImportError:unchecked.append('jsonschema unavailable: inspect all original schema fields manually')
    elif isinstance(contract,list) and all(isinstance(x,str) for x in contract):
        errors.extend('Missing '+x for x in contract if x not in result)
    elif isinstance(contract,dict) and contract:
        keys=contract.get('required_fields') or contract.get('required')
        if isinstance(keys,list):errors.extend('Missing '+x for x in keys if isinstance(x,str) and x not in result)
        else:errors.extend('Missing '+x for x in contract if x not in result)
        unchecked.append('Descriptive contract: review field meanings and any nested requirements manually')
    else:unchecked.append('Absent/unrecognized contract: read case.json and task.md')
    checked=[]
    for name in artifacts or []:
        try:checked.append(file_info(name))
        except Exception as exc:errors.append(str(name)+': '+str(exc))
    return {'valid':not errors and not unchecked,'structural_pass':not errors,'errors':errors,'manual_review':unchecked,'artifacts':checked,
            'limitation':'Checks do not certify science, completeness, layout, or unlisted output paths.'}

def render(path,outdir):
    path=Path(path).resolve();out=Path(outdir).resolve();out.mkdir(parents=True,exist_ok=True);ext=path.suffix.lower();record={'source':file_info(path)}
    if ext in {'.pptx','.docx','.xlsx'}:
        exe=shutil.which('soffice') or shutil.which('libreoffice')
        import tempfile
        exportdir=Path(tempfile.mkdtemp(prefix='office-export-',dir=out));profile=exportdir/'profile'
        if exe:cmd=[exe,'-env:UserInstallation='+profile.as_uri(),'--headless','--convert-to','pdf','--outdir',str(exportdir),str(path)]
        elif os.name=='nt' and ext=='.pptx' and Path(__file__).with_name('render_office.py').exists():
            cmd=[sys.executable,str(Path(__file__).with_name('render_office.py')),'--input',str(path),'--output',str(exportdir/(path.stem+'.pdf'))]
        else:raise RuntimeError('No actual Office renderer found; do not replace with a schematic preview')
        p=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
        record.update(command=cmd,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)
        exported=exportdir/(path.stem+'.pdf')
        if p.returncode or not exported.exists():raise RuntimeError('Office export failed: '+p.stderr[-2000:])
        path=out/(path.stem+'.pdf');exported.replace(path)
        record['pdf']=file_info(path);ext='.pdf'
    if ext=='.svg':
        try:
            import cairosvg
            target=out/(path.stem+'.png');cairosvg.svg2png(url=str(path),write_to=str(target));record['previews']=[file_info(target)];return record
        except (ImportError,OSError):
            try:
                import fitz
                with fitz.open(path) as doc:
                    pdf=doc.convert_to_pdf()
                with fitz.open('pdf',pdf) as doc:
                    target=out/(path.stem+'.png');doc[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(target)
                record['renderer']='MuPDF SVG interpretation';record['previews']=[file_info(target)];return record
            except Exception:pass
            exe=shutil.which('inkscape')
            if not exe:raise RuntimeError('SVG renderer unavailable; use the case-provided image tool or install a declared renderer')
            target=out/(path.stem+'.png');p=subprocess.run([exe,str(path),'--export-type=png','--export-filename='+str(target)],capture_output=True,text=True,timeout=60)
            if p.returncode:raise RuntimeError(p.stderr)
            record['previews']=[file_info(target)];return record
    if ext=='.pdf':
        import fitz
        previews=[]
        with fitz.open(path) as doc:
            for i,page in enumerate(doc):
                target=out/(path.stem+f'-{i+1:03}.png');page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(target);previews.append(file_info(target))
        record['previews']=previews;return record
    raise ValueError('Unsupported rendering source '+ext)

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='cmd',required=True)
    q=sp.add_parser('inspect');q.add_argument('--case',required=True);q.add_argument('--out',required=True)
    q=sp.add_parser('check-result');q.add_argument('--case',required=True);q.add_argument('--result',required=True);q.add_argument('--artifact',action='append',default=[]);q.add_argument('--out',required=True)
    q=sp.add_parser('render');q.add_argument('--path',required=True);q.add_argument('--out',required=True)
    a=p.parse_args()
    if a.cmd=='inspect':d=inspect(a.case);save(a.out,d)
    elif a.cmd=='check-result':d=check_result(a.case,a.result,a.artifact);save(a.out,d)
    else:d=render(a.path,a.out);save(Path(a.out)/'render-record.json',d)
    print(json.dumps(d,ensure_ascii=False,allow_nan=False))
    return 1 if a.cmd=='check-result' and d['errors'] else 0
if __name__=='__main__':raise SystemExit(main())
