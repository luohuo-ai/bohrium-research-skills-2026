#!/usr/bin/env python3
"""Run an explicitly synthetic interface example; never an official case/score."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import artifact_tools as at
import research_tools as rt
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out).resolve()
    if out==ROOT or out.is_relative_to(ROOT):raise ValueError('Example outputs must stay outside Skill sources')
    out.mkdir(parents=True,exist_ok=True);data=json.loads((Path(__file__).parent/'input.json').read_text(encoding='utf-8'));kind=data['kind'];checks={};sources=[]
    raw=out/'synthetic-source.md';raw.write_text(data['source'],encoding='utf-8');doc=rt.extract_document(raw);sources.append(doc)
    ev=[]
    for i,quote in enumerate(data.get('quotes',[]),1):
        segment=next(s for s in doc['segments'] if quote in s['text'])
        ev.append({'id':'e'+str(i),'source_id':doc['source_id'],'source_sha256':doc['sha256'],'segment_id':segment['id'],'quote':quote,'locator':segment['id']})
    if kind in {'academic-polish','aligned-paper-translation'}:
        import editor_tools as et
        r=et.write_edit_bundle(data['pairs'],out/'edits','polish' if kind=='academic-polish' else 'translation',data['expected_ids'],data.get('glossary'))
        checks['aligned_complete_and_protected']=r['valid'];checks['editable_docx_exists']=(out/'edits/revised.docx').is_file();main_result={'artifacts':r['artifacts'],'review':r}
    elif kind=='evidence-notes':
        import evidence_tools as et
        r=et.coverage_matrix(data['notes'],data['required_fields']);save(out/'coverage.json',r)
        at.write_docx(out/'notes.docx','Synthetic study notes',[{'text':n.get('claim','Not reported in the synthetic source')} for n in data['notes']]);checks['required_fields_covered']=r['valid'];main_result={'coverage':'coverage.json','notes':'notes.docx'}
    elif kind=='evidence-first-introduction':
        import evidence_tools as et
        r=et.claim_matrix(data['claims'],ev);save(out/'claim-matrix.json',r);at.write_docx(out/'introduction.docx','Synthetic demonstration',[{'text':c['text']} for c in data['claims']]);checks['claim_source_links']=r['valid'];main_result={'draft':'introduction.docx','claim_matrix':'claim-matrix.json','review_flags':r['review_flags']}
    elif kind=='source-locked-methods':
        import evidence_tools as et
        cfg=out/'config.json';log=out/'run.log';save(cfg,data['configuration']);log.write_text(data['log'],encoding='utf-8');r=et.parameter_matrix([cfg,log]);save(out/'parameter-matrix.json',r)
        table=[['Parameter','Value','Source','Location']]+[[x['key'],str(x['value']),x['source_id'],x['locator']] for x in r['parameters']]
        at.write_docx(out/'methods.docx','Synthetic run settings',[{'text':'Seed conflict remains unresolved; no actual experiment is claimed.'},{'table':table}]);checks['seed_conflict_retained']=any(c['key']=='seed' and c['values']==[7,11] for c in r['conflicts']);main_result={'parameters':'parameter-matrix.json','draft':'methods.docx','unresolved_conflicts':r['conflicts']}
    elif kind=='auditable-citations':
        import knowledge_tools as kt
        (out/'refs.bib').write_text(data['bibtex'],encoding='utf-8');r=kt.parse_bibtex(data['bibtex']);audit=kt.citation_audit(data['manuscript'],r['records']);save(out/'bibliography.json',r);save(out/'citation-audit.json',audit)
        checks['missing_key_detected']=audit['missing_keys']==['missing'];checks['nested_title_preserved']='{Nested}' in r['records'][0]['title'];main_result={'bibliography':'bibliography.json','citation_audit':'citation-audit.json','scope':'Intentional missing reference is flagged, never guessed'}
    elif kind=='sourced-nanopublications':
        import knowledge_tools as kt
        r=kt.build_nanopubs(data['assertions'],out/'nanopubs');save(out/'nanopub-index.json',r);checks['twenty_real_trig_files']=r['valid'] and len(r['trig_files'])==20
        from rdflib import Dataset
        for file in r['trig_files']:
            ds=Dataset();ds.parse(file,format='trig');assert len([g for g in ds.graphs() if len(g)])==4
        checks['rdf_datasets_parsed']=True;main_result={'index':'nanopub-index.json','files':len(r['trig_files']),'scope':r['scope']}
    elif kind=='provenance-literature-graph':
        import knowledge_tools as kt
        merged=kt.merge_graphs(data['graph'],data['addition']);r=kt.graph_paths(merged['graph'],'A','C',3);save(out/'graph.json',merged['graph']);save(out/'paths.json',r)
        checks['incremental_update']=merged['valid'];checks['two_hop_evidence']=r['paths'][0]['evidence']==['e1','e2'];main_result={'graph':'graph.json','query':'paths.json','scope':r['scope']}
    elif kind=='traceable-pdf-structure':
        from reportlab.pdfgen import canvas
        import pdf_tools as pt
        source=out/'three-columns.pdf';c=canvas.Canvas(str(source),pagesize=(600,800));c.setFont('Helvetica',9)
        for page in range(2):
            c.setFont('Helvetica',9)
            c.drawString(30,780,'Synthetic journal header')
            for col,x in enumerate([30,220,410]):
                for row in range(6):c.drawString(x,720-row*18,f'Column {col+1} row {row+1} sample text')
            c.drawString(280,20,str(page+1));c.showPage()
        c.save();r=pt.extract_pdf(source,out,render=True);save(out/'layout.json',r)
        checks['three_columns']=all(p['reading_order']['columns']==3 for p in r['pages']);checks['retained_margin_candidates']=len(r['margin_candidates'])>=2;checks['actual_previews']=all(p['status']=='rendered' for p in r['previews']);main_result={'pdf':'three-columns.pdf','layout':'layout.json','previews':r['previews'],'scope':'Actual synthetic PDF and rendering; layout remains heuristic'}
    else:
        import tex_tools as tt
        project=out/'project';project.mkdir(exist_ok=True);(project/'main.tex').write_text(data['tex'],encoding='utf-8');before=tt.audit_project(project);fixed=data['tex'].replace('eq:missing','eq:known');(project/'main.tex').write_text(fixed,encoding='utf-8');after=tt.audit_project(project);build=tt.build_project(project,'main.tex',out/'build',timeout=45)
        save(out/'static-before.json',before);save(out/'static-after.json',after);save(out/'build.json',build);checks['specific_reference_error_detected']=before['undefined_references']==['eq:missing'];checks['repaired_static_reference']=after['valid'];checks['honest_build_state']=build['status'] in {'missing_tool','success','partial'};main_result={'source':'project/main.tex','build':'build.json','status':build['status'],'scope':'Actual compiler invoked only if installed; missing_tool is not compilation success'}
    evidence=rt.check_evidence(sources,ev);checks['actual_quote_and_source_hash_check']=evidence['valid'];save(out/'evidence.json',ev);save(out/'source-index.json',sources)
    result={'case_id':'v04-synthetic-'+kind,'status':'partial' if kind in {'source-locked-methods','auditable-citations','verified-latex-repair'} else 'success','main_result':main_result,'sources':[{'source_id':d['source_id'],'sha256':d['sha256']} for d in sources],'uncertainty':['Scripted synthetic demonstration, not a model benchmark or an official case result.'],'changes':['Actual v0.4 deterministic helper demonstration only.']}
    save(out/'result.json',result);save(out/'selfcheck.json',{'valid':all(checks.values()),'checks':checks,'evidence':evidence,'scope':'Checks cover this synthetic fixture and do not measure official score gains.'});print(json.dumps({'topic':kind,'valid':all(checks.values()),'checks':checks},ensure_ascii=False));return 0 if all(checks.values()) else 2
if __name__=='__main__':raise SystemExit(main())
