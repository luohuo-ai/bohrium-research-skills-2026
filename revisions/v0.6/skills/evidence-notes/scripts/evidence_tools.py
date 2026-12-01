#!/usr/bin/env python3
"""Coverage, claim-to-source matrices and parameters from actual data/config files."""
import argparse,collections,hashlib,json,re
from pathlib import Path
def coverage_matrix(notes,required_fields):
    fields=collections.defaultdict(list);unanchored=[];ids=[];issues=[]
    for note in notes:
        ids.append(note.get('id'));field=note.get('field');fields[field].append(note.get('id'))
        if note.get('status') not in {'not_reported','conflicting','unassessable'} and (not note.get('claim') or not note.get('evidence_ids')):unanchored.append(note.get('id'))
        if note.get('status') in {'not_reported','unassessable'} and not note.get('search_scope'):issues.append(str(note.get('id'))+': absence/unassessable status needs the actual inspected/unreadable material scope')
        anchors=note.get('evidence_ids')
        if note.get('status')=='conflicting' and (not isinstance(anchors,list) or any(not isinstance(x,str) or not x.strip() for x in anchors) or len(set(anchors))<2):issues.append(str(note.get('id'))+': conflict needs a list of both distinct evidence anchors')
    missing=[f for f in required_fields if f not in fields]
    if not notes or any(not isinstance(i,str) or not i for i in ids) or len(ids)!=len(set(ids)):issues.append('Nonempty notes with unique string IDs required')
    return {'valid':not (missing or unanchored or issues),'coverage':[{'field':f,'note_ids':fields.get(f,[])} for f in required_fields],'missing_fields':missing,'unanchored':unanchored,'issues':issues,'scope':'Coverage and evidence-ID presence only. Verify IDs against original extraction with check-evidence; not_reported needs a documented search scope.'}
def claim_matrix(claims,evidence,comparisons=None):
    counts=collections.Counter(e.get('id') for e in evidence);index={e.get('id'):e for e in evidence};errors=[];rows=[];flags=[]
    if any(not isinstance(k,str) or not k or n!=1 for k,n in counts.items()):errors.append('Evidence IDs must be unique nonempty strings')
    comparison_ids=[x.get('id') for x in (comparisons or [])]
    if any(not isinstance(x,str) or not x for x in comparison_ids) or len(comparison_ids)!=len(set(comparison_ids)):errors.append('Comparison IDs must be unique nonempty strings')
    comparison_index={x.get('id'):x for x in (comparisons or [])};seen=set()
    for claim in claims:
        ident=claim.get('id');links=claim.get('evidence_ids') or []
        if not ident or ident in seen:errors.append('Claim IDs must be unique and nonempty')
        seen.add(ident)
        if not claim.get('text') or not links:errors.append(str(ident)+': claim text and actual evidence links required')
        selected=[]
        for eid in links:
            e=index.get(eid)
            if not e or not all(e.get(k) for k in ['source_id','locator','quote']):errors.append(str(ident)+': unresolved or incomplete evidence '+str(eid))
            else:selected.append(e)
        resolved_comparisons=[]
        for comp_id in claim.get('comparison_ids') or []:
            comp=comparison_index.get(comp_id)
            links=comp.get('evidence_ids') if comp else None
            if not comp or not comp.get('scope') or not links or any(eid not in index or not all(index[eid].get(k) for k in ['source_id','locator','quote']) for eid in links):errors.append(str(ident)+': unresolved or unanchored comparison '+str(comp_id))
            else:resolved_comparisons.append({'id':comp_id,'scope':comp['scope'],'evidence':[index[eid] for eid in links]})
        if re.search(r'\bfirst\b|state.of.the.art|unprecedented|首次|首个|最先进',claim.get('text',''),re.I) and not resolved_comparisons:flags.append({'id':ident,'review':'Priority or best-performance claim needs scoped comparator evidence; weaken or substantiate, never infer novelty from missing papers'})
        rows.append({'id':ident,'kind':claim.get('kind','unspecified'),'claim':claim.get('text',''),'sources':sorted({e['source_id'] for e in selected}),'evidence':selected,'comparison_ids':claim.get('comparison_ids',[]),'comparisons':resolved_comparisons})
    return {'valid':bool(claims) and not errors,'rows':rows,'errors':errors,'review_flags':flags,'scope':'Claim-source linkage only; exact-quote verification and semantic entailment require original documents'}
def _flatten(value,path='',_ancestors=None):
    ancestors=set(_ancestors or ())
    if isinstance(value,(dict,list)):
        if id(value) in ancestors:raise ValueError('Cyclic configuration at '+(path or '/'))
        if len(ancestors)>100:raise ValueError('Configuration nesting exceeds bounded inspection depth at '+path)
        ancestors.add(id(value))
    if isinstance(value,dict):
        for k,v in value.items():yield from _flatten(v,path+'/'+str(k).replace('~','~0').replace('/','~1'),ancestors)
    elif isinstance(value,list):
        for i,v in enumerate(value):yield from _flatten(v,path+'/'+str(i),ancestors)
    else:yield path or '/',value
def parameter_matrix(paths):
    sources=[];params=[];warnings=[]
    for item in paths:
        p=Path(item);data=p.read_bytes();sha=hashlib.sha256(data).hexdigest();text=data.decode('utf-8-sig');source_id=p.name+':'+sha[:12]
        sources.append({'source_id':source_id,'path':str(p),'sha256':sha})
        if p.suffix.lower()=='.json':pairs=list(_flatten(json.loads(text)))
        elif p.suffix.lower()=='.toml':
            import tomllib
            pairs=list(_flatten(tomllib.loads(text)))
        elif p.suffix.lower() in {'.yaml','.yml'}:
            import yaml
            pairs=list(_flatten(yaml.safe_load(text)))
        elif p.suffix.lower() in {'.log','.txt','.ini','.cfg'}:
            pairs=[]
            for n,line in enumerate(text.splitlines(),1):
                m=re.match(r'^\s*([A-Za-z_][\w.-]*)\s*[:=]\s*(.*?)\s*$',line)
                if m:
                    raw=m[2]
                    try:v=json.loads(raw)
                    except json.JSONDecodeError:v=raw
                    pairs.append((f'line:{n}:{m[1]}',v))
        else:warnings.append(p.name+': unsupported parameter format; not executed');continue
        for locator,value in pairs:
            key=locator.rsplit(':',1)[-1] if locator.startswith('line:') else locator.lstrip('/')
            params.append({'key':key,'value':value,'source_id':source_id,'locator':locator})
    grouped=collections.defaultdict(list)
    for row in params:grouped[row['key']].append(row)
    conflicts=[]
    for key,items in grouped.items():
        unique=[];encoded=set()
        for x in items:
            signature=json.dumps(x['value'],ensure_ascii=False,sort_keys=True)
            if signature not in encoded:encoded.add(signature);unique.append(x['value'])
        if len(unique)>1:conflicts.append({'key':key,'values':unique,'sources':items,'resolution':'unresolved; use actual run association and supplied evidence, not majority vote'})
    return {'status':'partial' if conflicts or warnings else 'collected','sources':sources,'parameters':params,'conflicts':conflicts,'warnings':warnings,'scope':'Literal supplied-file extraction; key aliases, run identity, parameter precedence and reproducibility require review. No missing settings are invented.'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['notes','claims','parameters']);p.add_argument('--input');p.add_argument('--sources',nargs='+');p.add_argument('--out',required=True);a=p.parse_args()
    if a.command=='parameters':
        if not a.sources:p.error('--sources required')
        result=parameter_matrix(a.sources)
    else:
        if not a.input:p.error('--input required')
        obj=json.loads(Path(a.input).read_text(encoding='utf-8-sig'));result=coverage_matrix(obj['notes'],obj['required_fields']) if a.command=='notes' else claim_matrix(obj['claims'],obj['evidence'],obj.get('comparisons'))
    target=Path(a.out);target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'report':a.out,'valid':result.get('valid'),'status':result.get('status')},ensure_ascii=False));return 2 if result.get('valid') is False else 0
if __name__=='__main__':raise SystemExit(main())
