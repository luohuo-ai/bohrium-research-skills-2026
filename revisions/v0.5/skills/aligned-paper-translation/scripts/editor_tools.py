#!/usr/bin/env python3
"""Alignment, terminology review and actual editable revision artifacts."""
import argparse,collections,hashlib,json,re
from pathlib import Path
from artifact_tools import write_csv,write_docx
from research_tools import audit_text
def glossary_audit(pairs,glossary):
    violations=[];issues=[]
    for term in glossary:
        source=str(term.get('source',''));targets=term.get('targets',[])
        if isinstance(targets,str):targets=[targets]
        if not source or not targets or any(not isinstance(t,str) or not t for t in targets):issues.append('Glossary entries need source and nonempty targets');continue
        pattern=re.compile((r'(?<!\w)' if source.isascii() and source[0].isalnum() else '')+re.escape(source)+(r'(?!\w)' if source.isascii() and source[-1].isalnum() else ''),re.I)
        for pair in pairs:
            if pattern.search(pair.get('before','')) and not any(t.casefold() in pair.get('after','').casefold() for t in targets):violations.append({'id':pair.get('id'),'source_term':source,'accepted_targets':targets,'review':'Source term present but accepted target absent; check context before changing'})
    return {'valid':not (issues or violations),'violations':violations,'issues':issues,'scope':'Literal glossary coverage only, not translation quality or semantic equivalence'}
def review_pairs(pairs,expected_ids=None,mode='polish'):
    if not isinstance(pairs,list) or not pairs:return {'valid':False,'issues':['Nonempty pairs required'],'missing_ids':list(expected_ids or []),'fact_changes':[]}
    counts=collections.Counter(p.get('id') for p in pairs);issues=[];changes=[];reviews=[]
    missing=sorted(set(expected_ids or [])-set(counts));unknown=sorted(set(counts)-set(expected_ids or counts),key=str)
    if expected_ids is not None and [p.get('id') for p in pairs]!=list(expected_ids):issues.append('Pair order differs from authoritative expected_ids; restore source order or document an explicitly authorized regrouping')
    if any(not isinstance(k,str) or not k or v!=1 for k,v in counts.items()):issues.append('Each source segment needs one unique nonempty string id')
    for pair in pairs:
        before=pair.get('before');after=pair.get('after')
        if not isinstance(before,str) or not before.strip() or not isinstance(after,str) or not after.strip():issues.append(str(pair.get('id'))+': before and after text required');continue
        if before!=after and mode=='polish' and not pair.get('reason'):issues.append(str(pair['id'])+': changed text needs a reason')
        audit=audit_text(before,after)
        # Cross-language units/citations may be represented differently. Flag for review, never auto-correct.
        if not audit['valid'] or (mode=='polish' and audit.get('polarity_changes')):changes.append({'id':pair['id'],'audit':audit})
        if audit['semantic_review']:reviews.append({'id':pair['id'],'semantic_review':audit['semantic_review']})
    return {'valid':not (issues or missing or unknown or changes),'missing_ids':missing,'unknown_ids':unknown,'issues':issues,'fact_changes':changes,'semantic_review':reviews,'scope':'Protected tokens, IDs and completeness only; manually verify meaning, modality, antecedents and permitted numeric typography'}
def write_edit_bundle(pairs,output_dir,mode='polish',expected_ids=None,glossary=None):
    review=review_pairs(pairs,expected_ids,mode);out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    if glossary is not None:
        review['glossary']=glossary_audit(pairs,glossary);review['valid']=review['valid'] and review['glossary']['valid']
    # Deliver drafts even with flagged issues, while keeping the machine-readable failed review visible.
    clean=[{'text':p.get('after','')} for p in pairs]
    write_docx(out/'revised.docx','',clean)
    (out/'revised.md').write_text('\n\n'.join(p.get('after','') for p in pairs),encoding='utf-8')
    write_csv(out/'alignment.csv',pairs,['id','before','after','type','reason'])
    if mode=='polish':write_docx(out/'tracked.docx','',[{'before':p.get('before',''),'after':p.get('after','')} for p in pairs])
    else:write_docx(out/'bilingual.docx','',[{'table':[['Source ID','Original','Translation']]+[[p.get('id',''),p.get('before',''),p.get('after','')] for p in pairs]}])
    review['source_text_sha256']=hashlib.sha256('\n\n'.join(p.get('before','') for p in pairs).encode()).hexdigest()
    (out/'review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
    return {**review,'artifacts':sorted(p.name for p in out.iterdir() if p.is_file()),'rendering':'DOCX files created; use artifact_tools render or actual case-provided renderer for real PDF preview'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True);p.add_argument('--out',required=True);p.add_argument('--mode',choices=['polish','translation'],required=True);a=p.parse_args()
    d=json.loads(Path(a.input).read_text(encoding='utf-8-sig'));r=write_edit_bundle(d['pairs'],a.out,a.mode,d.get('expected_ids'),d.get('glossary'));print(json.dumps(r,ensure_ascii=False));return 0 if r['valid'] else 2
if __name__=='__main__':raise SystemExit(main())
