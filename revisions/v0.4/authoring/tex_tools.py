#!/usr/bin/env python3
"""Project-aware TeX audit and bounded real compilation with bibliography passes."""
import argparse,collections,hashlib,json,re,shutil,subprocess,tempfile,time
from pathlib import Path
def _text(path):return re.sub(r'(?<!\\)%[^\n]*','',path.read_text(encoding='utf-8-sig'))
def audit_project(project):
    from knowledge_tools import citation_audit,parse_bibtex
    project=Path(project).resolve();allfiles=sorted(project.rglob('*.tex'));labels=[];refs=[];keys=[];missing=[];missing_bib=[];unchecked=[];files=[];texts=[];bibfiles=set()
    preferred=project/'main.tex'
    roots=[preferred] if preferred.is_file() else [p for p in allfiles if '\\documentclass' in _text(p)]
    if not roots:roots=allfiles;unchecked.append('Main source not identified; entire project scanned, including potentially unused sources')
    if len(roots)>1:unchecked.append('Multiple possible main sources; select and audit actual project scope before claiming full resolution')
    def resolve(name,owner,suffix):
        candidates=[project/name,project/(name+suffix),owner.parent/name,owner.parent/(name+suffix)]
        return next((p.resolve() for p in candidates if p.resolve().is_relative_to(project) and p.is_file()),None)
    pending=list(roots);visited=set()
    while pending:
        file=pending.pop()
        if file in visited:continue
        visited.add(file);files.append(file);text=_text(file);texts.append(text)
        labels+=re.findall(r'\\label\s*\{([^}]+)\}',text);refs+=re.findall(r'\\(?:ref|eqref|autoref|pageref)\s*\{([^}]+)\}',text)
        keys+=re.findall(r'\\bibitem(?:\[[^\]]*\])?\s*\{([^}]+)\}',text)
        for name in re.findall(r'\\(?:input|include)\s*\{([^}]+)\}',text):
            if '\\' in name:unchecked.append('Dynamic include: '+name);continue
            found=resolve(name,file,'.tex')
            if found:pending.append(found)
            else:missing.append({'file':file.relative_to(project).as_posix(),'include':name})
        declarations=[n.strip() for group in re.findall(r'\\bibliography\s*\{([^}]+)\}',text) for n in group.split(',')]
        declarations+=re.findall(r'\\addbibresource(?:\[[^\]]*\])?\s*\{([^}]+)\}',text)
        for name in declarations:
            if '\\' in name:unchecked.append('Dynamic bibliography: '+name);continue
            found=resolve(name,file,'.bib')
            if found:bibfiles.add(found)
            else:missing_bib.append({'file':file.relative_to(project).as_posix(),'bibliography':name})
    if not files:return {'valid':False,'errors':['No TeX source found'],'missing_includes':[],'unmatched_bib_keys':[]}
    for file in bibfiles:
        parsed=parse_bibtex(file.read_text(encoding='utf-8-sig'));keys+=[r['id'] for r in parsed['records']];unchecked.extend(parsed['warnings'])
    citation=citation_audit('\n'.join(texts),[{'id':k} for k in keys]);duplicate=[k for k,n in collections.Counter(labels).items() if n>1];undefined=sorted(set(refs)-set(labels));unmatched=citation['missing_keys']
    return {'valid':not (duplicate or undefined or unmatched or missing or missing_bib or citation['duplicate_keys'] or unchecked),'duplicate_labels':duplicate,'undefined_references':undefined,'unmatched_bib_keys':unmatched,'missing_includes':missing,'missing_bibliographies':missing_bib,'duplicate_bib_keys':citation['duplicate_keys'],'unchecked':unchecked,'sources_scanned':[p.relative_to(project).as_posix() for p in files],'scope':'Literal reachable main-project scan; generated macros, conditional includes, graphics, fonts and actual template compatibility still require compilation.'}
def build_project(project,main,out,engine=None,timeout=150):
    project=Path(project).resolve();out=Path(out).resolve();main_path=(project/main).resolve()
    if not main_path.is_relative_to(project) or not main_path.is_file():return {'status':'failed','reason':'Main source missing or outside project'}
    chosen=engine or next((x for x in ['latexmk','xelatex','pdflatex','lualatex'] if shutil.which(x)),None)
    if chosen not in {'latexmk','xelatex','pdflatex','lualatex'}:return {'status':'unsupported_engine' if chosen else 'missing_tool','reason':'Use a real supported TeX engine; no PDF claimed'}
    exe=shutil.which(chosen)
    if not exe:return {'status':'missing_tool','engine':chosen,'reason':'Requested executable absent; no old PDF reused'}
    out.mkdir(parents=True,exist_ok=True);build=Path(tempfile.mkdtemp(prefix='verified-tex-',dir=out));source=build/'source';products=build/'products';products.mkdir()
    def ignore(directory,names):return [n for n in names if n in {'.git','__pycache__'} or (Path(directory)/n).resolve().is_relative_to(build)]
    shutil.copytree(project,source,ignore=ignore);deadline=time.monotonic()+timeout;runs=[];fail_reason=None
    def invoke(command,cwd):
        remaining=deadline-time.monotonic()
        if remaining<=0:raise subprocess.TimeoutExpired(command,timeout)
        p=subprocess.run(command,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=remaining)
        logfile=build/f'run-{len(runs)+1}.log';logfile.write_text(p.stdout+'\n'+p.stderr,encoding='utf-8');runs.append({'command':command,'cwd':str(cwd),'exit_code':p.returncode,'log':str(logfile)})
        return p.returncode==0
    try:
        if chosen=='latexmk':
            main_text=_text(main_path);mode='-xelatex' if re.search(r'\\usepackage(?:\[[^]]*\])?\{[^}]*fontspec',main_text) else '-pdf'
            ok=invoke([exe,'-norc',mode,'-latexoption=-no-shell-escape','-interaction=nonstopmode','-halt-on-error',f'-outdir={products}',main],source)
        else:
            command=[exe,'-no-shell-escape','-interaction=nonstopmode','-halt-on-error',f'-output-directory={products}',main]
            ok=invoke(command,source);bib_done=False;previous=None
            for iteration in range(4):
                if not ok:break
                stem=Path(main).stem;aux=products/(stem+'.aux');bcf=products/(stem+'.bcf');bib_tool=None
                if not bib_done:
                    if bcf.is_file():bib_tool='biber'
                    elif aux.is_file() and '\\bibdata{' in aux.read_text(encoding='utf-8',errors='replace'):bib_tool='bibtex'
                    if bib_tool:
                        bx=shutil.which(bib_tool)
                        if not bx:fail_reason=f'{bib_tool} required by generated bibliography metadata but executable missing';break
                        # TeX references resolve against the actual copied project, with products as bibliography work dir.
                        envnote=products/'bibliography-source-path.txt';envnote.write_text(str(source),encoding='utf-8')
                        if bib_tool=='biber':bibcommand=[bx,'--input-directory',str(products),'--output-directory',str(products),stem]
                        else:bibcommand=[bx,str(products/stem)]
                        ok=invoke(bibcommand,source);bib_done=True
                        if not ok:break
                signature=hashlib.sha256(b''.join(p.read_bytes() for p in sorted(products.glob('*')) if p.suffix in {'.aux','.toc','.out','.bbl'})).hexdigest()
                if iteration>=1 and signature==previous:break
                previous=signature;ok=invoke(command,source)
        pdf=products/(Path(main).stem+'.pdf')
        final_compile=next((r for r in reversed(runs) if Path(r['command'][0]).stem in {'latexmk','pdflatex','xelatex','lualatex'}),None)
        final_log=Path(final_compile['log']).read_text(encoding='utf-8') if final_compile else ''
        warnings=[line for line in final_log.splitlines() if re.search(r'undefined|Overfull|Missing character|Rerun to get|Citation.+undefined',line,re.I)]
        result={'status':'success' if ok and not warnings and not fail_reason else 'partial' if ok else 'failed','runs':runs,'workspace':str(build),'warnings':warnings,'reason':fail_reason,'review_required':'Render the newly generated PDF and inspect requested formulas, tables, labels and template constraints; command success alone is insufficient'}
        if pdf.is_file() and pdf.stat().st_size>0:result['pdf']=str(pdf)
        else:result['status']='failed';result['reason']=result.get('reason') or 'No new nonempty PDF generated'
        return result
    except subprocess.TimeoutExpired:return {'status':'timeout','runs':runs,'workspace':str(build),'reason':'Total compilation time budget exhausted; no success claimed'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['audit','build']);p.add_argument('--project',required=True);p.add_argument('--main',default='main.tex');p.add_argument('--engine');p.add_argument('--timeout',type=int,default=150);p.add_argument('--output-dir');p.add_argument('--out',required=True);a=p.parse_args()
    if a.command=='build' and not a.output_dir:p.error('--output-dir required for build')
    r=audit_project(a.project) if a.command=='audit' else build_project(a.project,a.main,a.output_dir,a.engine,a.timeout);path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'report':a.out,'status':r.get('status'),'valid':r.get('valid')},ensure_ascii=False));return 2 if r.get('valid') is False or r.get('status') in {'failed','timeout','missing_tool','unsupported_engine'} else 0
if __name__=='__main__':raise SystemExit(main())
