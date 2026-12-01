#!/usr/bin/env python3
"""Actual scripted synthetic artifacts and delivery checks; not official cases or model scores."""
import argparse,json,runpy,shutil,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import delivery_tools as delivery

def save(p,value):p.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out).resolve()
    if out==ROOT or out.is_relative_to(ROOT):raise ValueError('Synthetic outputs must be outside source files')
    out.mkdir(parents=True,exist_ok=True)
    old_argv=sys.argv;sys.argv=[str(ROOT/'examples/v04/demo.py'),'--out',str(out)]
    try:
        try:runpy.run_path(str(ROOT/'examples/v04/demo.py'),run_name='__main__')
        except SystemExit as exc:
            if exc.code not in {None,0}:raise
    finally:sys.argv=old_argv
    software=json.loads((out/'selfcheck.json').read_text(encoding='utf-8'));assert software['valid']
    result=json.loads((out/'result.json').read_text(encoding='utf-8'));kind=ROOT.name;checks={'previous_synthetic_behavior':True}
    outputs={
    'academic-polish':['edits/revised.md','edits/revised.docx','edits/tracked.docx','edits/alignment.csv'],
    'aligned-paper-translation':['edits/revised.md','edits/revised.docx','edits/bilingual.docx','edits/alignment.csv'],
    'evidence-notes':['notes.docx','coverage.json'],
    'evidence-first-introduction':['introduction.docx','claim-matrix.json'],
    'source-locked-methods':['methods.docx','parameter-matrix.json'],
    'auditable-citations':['refs.bib','bibliography.json','citation-audit.json'],
    'traceable-pdf-structure':['layout.json','previews/page-1.png','previews/page-2.png'],
    'sourced-nanopublications':['nanopub-index.json'],
    'provenance-literature-graph':['graph.json','paths.json'],
    'verified-latex-repair':['project/main.tex','build.json','static-after.json']
    }[kind]
    if kind in {'academic-polish','aligned-paper-translation'}:
        import editor_tools as e
        quantity=e.quantity_correspondence('0.001','g','1','mg');save(out/'quantity-review.json',quantity);checks['explicit_quantity_correspondence']=quantity['equivalent'];outputs.append('quantity-review.json')
    if kind=='traceable-pdf-structure':
        import pdf_tools as pdf
        coverage=pdf.check_layout(out/'three-columns.pdf',json.loads((out/'layout.json').read_text(encoding='utf-8')));save(out/'page-coverage.json',coverage);checks['actual_source_page_coverage']=coverage['valid'];outputs.append('page-coverage.json')
    if kind=='provenance-literature-graph':
        import knowledge_tools as k
        graph=json.loads((out/'graph.json').read_text(encoding='utf-8'));edge=graph['edges'][0];query=k.graph_paths(graph,edge['target'],edge['source'],direction='incoming');save(out/'incoming-query.json',query);checks['actual_reverse_traversal_preserves_evidence']=query['status']=='found' and query['paths'][0]['traversal'][0]['direction']=='reverse';outputs.append('incoming-query.json')
    if kind=='sourced-nanopublications':outputs.extend(p.relative_to(out).as_posix() for p in sorted((out/'nanopubs').glob('*.trig')))
    if kind=='verified-latex-repair':
        with zipfile.ZipFile(out/'source.zip','w',zipfile.ZIP_DEFLATED) as z:
            for source in (out/'project').rglob('*'):
                if source.is_file():z.write(source,source.relative_to(out/'project'))
        outputs.append('source.zip')
    limitations=list(result.get('uncertainty',[]))
    if any(x.endswith('.docx') for x in outputs) and not (shutil.which('libreoffice') or shutil.which('soffice')):
        result['status']='partial';limitations.append('This local synthetic fixture created actual editable DOCX but no Office renderer was installed. No rendered preview or full official-contract completion is claimed.')
    result.update(case_id='v06-synthetic-'+kind,main_result={'files':outputs,'software_demonstration':result['main_result']},uncertainty=limitations,changes=['Actual synthetic artifacts and v0.6 delivery review; not an official case or model comparison.'])
    case={'case_id':result['case_id'],'notice':'Synthetic software fixture only; no official test data or score.','output_contract':{'type':'object','required':['case_id','status','main_result','sources','uncertainty','changes'],'properties':{'case_id':{'const':result['case_id']},'main_result':{'type':'object'},'status':{'enum':['success','partial']}}}}
    requirements=[{'id':'artifact-'+str(i),'path':name,'required':True} for i,name in enumerate(outputs)]
    save(out/'case.json',case);save(out/'result.json',result);save(out/'deliverables.json',{'deliverables':requirements})
    report=delivery.check_delivery(case,result,out,requirements);save(out/'delivery-review.json',report);checks['declared_artifacts_parsed_and_contract_checked']=report['valid']
    negative=delivery.check_delivery(case,result,out,[*requirements,{'id':'missing-required','path':'intentionally-missing.md'}]);save(out/'delivery-negative.json',negative);checks['missing_required_artifact_rejected']=not negative['valid']
    valid=all(checks.values());save(out/'selfcheck.json',{'valid':valid,'checks':checks,'scope':'Deterministic actual synthetic file checks only; not an Agent benchmark or proof of passing any official scientific case.'});print(json.dumps({'topic':kind,'valid':valid,'checks':checks},ensure_ascii=False));return 0 if valid else 2
if __name__=='__main__':raise SystemExit(main())
