#!/usr/bin/env python3
"""Conservative bibliography parsing, sourced RDF datasets and evidence-preserving graph paths."""
import argparse,collections,copy,hashlib,json,re
from datetime import datetime,timezone
from pathlib import Path
def _split_top(text,delimiter=','):
    parts=[];start=0;depth=0;quoted=False;escape=False
    for i,c in enumerate(text):
        if escape:escape=False;continue
        if c=='\\':escape=True;continue
        if c=='"' and depth==0:quoted=not quoted
        if not quoted:
            if c=='{':depth+=1
            elif c=='}':depth-=1
            elif c==delimiter and depth==0:parts.append(text[start:i]);start=i+1
        if depth<0:raise ValueError('Unbalanced BibTeX braces')
    if depth or quoted:raise ValueError('Unbalanced BibTeX field')
    parts.append(text[start:]);return parts
def parse_bibtex(text):
    records=[];warnings=[];pos=0
    while True:
        m=re.search(r'@(\w+)\s*([\{(])',text[pos:])
        if not m:break
        entry_offset=pos+m.start();line_prefix=text[text.rfind('\n',0,entry_offset)+1:entry_offset]
        if line_prefix.lstrip().startswith('%'):warnings.append('A percent-prefixed @ entry remains an entry under traditional BibTeX; review intended exclusion and use explicit @comment rather than silently deleting the record')
        kind=m[1].lower();start=pos+m.end();opener=m[2];closer='}' if opener=='{' else ')';depth=1;braces=0;quoted=False;escape=False;i=start
        while i<len(text):
            c=text[i]
            if escape:escape=False;i+=1;continue
            if c=='\\':escape=True;i+=1;continue
            if c=='"' and ((opener=='{' and depth==1) or (opener=='(' and braces==0)):quoted=not quoted
            if not quoted:
                if opener=='{':
                    if c=='{':depth+=1
                    elif c=='}':depth-=1
                else:
                    if c=='{':braces+=1
                    elif c=='}':braces-=1
                    elif braces==0 and c=='(':depth+=1
                    elif braces==0 and c==')':depth-=1
            if depth==0:break
            i+=1
        if depth:raise ValueError('Unterminated BibTeX entry at offset '+str(start))
        raw=text[start:i];pos=i+1
        if kind in {'comment','preamble','string'}:
            if kind!='comment':warnings.append('@'+kind+' preserved only in original source; macro expansion is not implemented')
            continue
        pieces=_split_top(raw);key=pieces.pop(0).strip()
        if not key:raise ValueError('BibTeX entry missing key')
        record={'id':key,'entry_type':kind,'raw_entry':text[start-len(m[0]):i+1]}
        for field in pieces:
            if not field.strip():continue
            if '=' not in field:raise ValueError('Malformed field in '+key)
            name,value=field.split('=',1);name=name.strip().lower();value=value.strip()
            if name in record:warnings.append(key+': repeated field '+name+'; original entry retained')
            atoms=_split_top(value,'#');literal=[];resolved=True
            for atom in atoms:
                atom=atom.strip()
                if len(atom)>=2 and ((atom[0]=='{' and atom[-1]=='}') or (atom[0]=='"' and atom[-1]=='"')):literal.append(atom[1:-1])
                elif re.fullmatch(r'\d+',atom):literal.append(atom)
                else:resolved=False
            if resolved:value=''.join(literal)
            else:warnings.append(key+': unresolved macro/expression in '+name+'; original expression retained')
            record[name]=value
        records.append(record)
    return {'records':records,'warnings':warnings,'scope':'Common BibTeX entries, nested braces and quoted values; macro expressions retained unresolved. Raw bibliography is authoritative.'}
def citation_audit(text,records):
    clean=re.sub(r'(?<!\\)%[^\n]*','',text);keys=[]
    common={'nocite','parencite','textcite','autocite','footcite','smartcite','supercite','fullcite','footfullcite','notecite','pnotecite','fnotecite'}
    for m in re.finditer(r'\\([A-Za-z]+)\*?(?:\s*\[[^\]]*\])*\s*\{([^}]+)\}',clean):
        command=m[1].casefold();base=command[:-1] if command.endswith('cites') else command
        if command.startswith('cite') or command in common or base in common:
            keys.extend(k.strip() for k in m[2].split(','))
            if command.endswith('cites'):
                offset=m.end()
                while True:
                    extra=re.match(r'(?:\s*\[[^\]]*\])*\s*\{([^}]+)\}',clean[offset:])
                    if not extra:break
                    keys.extend(k.strip() for k in extra[1].split(','));offset+=extra.end()
    for bracket in re.findall(r'\[[^\]]*@[^\]]*\]',clean):keys.extend(re.findall(r'@([\w:.+-]+)',bracket))
    ids=[r.get('id') for r in records];counts=collections.Counter(ids);known={k for k in ids if isinstance(k,str)};wildcard='*' in keys
    missing=sorted(set(keys)-known-{'*'});duplicates=sorted(str(k) for k,n in counts.items() if not k or n>1)
    return {'valid':not (missing or duplicates),'cited_keys':sorted(set(keys)-{'*'}),'missing_keys':missing,'duplicate_keys':duplicates,'uncited_keys':[] if wildcard else sorted(known-set(keys)),'scope':'Citation-key resolution only; numeric bracket roles, style compliance, DOI existence and scientific support are not certified.'}
def _validate_graph(graph):
    if not isinstance(graph,dict) or not isinstance(graph.get('nodes'),list) or not isinstance(graph.get('edges'),list):raise ValueError('nodes and edges lists required')
    node_ids=[n.get('id') for n in graph['nodes']];edge_ids=[e.get('id') for e in graph['edges']]
    if any(not isinstance(i,str) or not i for i in node_ids+edge_ids) or len(node_ids)!=len(set(node_ids)) or len(edge_ids)!=len(set(edge_ids)):raise ValueError('Unique nonempty node and edge IDs required')
    if not node_ids:raise ValueError('An empty graph is not positive verification')
    for e in graph['edges']:
        if e.get('source') not in node_ids or e.get('target') not in node_ids or not e.get('relation') or not e.get('evidence'):raise ValueError('Every edge needs endpoints, relation and evidence')
def graph_paths(graph,subject,target=None,max_hops=3,max_paths=100,direction='outgoing'):
    _validate_graph(graph)
    if direction not in {'outgoing','incoming','either'}:raise ValueError('direction must be outgoing, incoming or either')
    known={n['id'] for n in graph['nodes']}
    if subject not in known or (target is not None and target not in known):raise ValueError('Query subject/target must resolve to actual graph node IDs')
    if not 1<=max_hops<=6 or not 1<=max_paths<=1000:raise ValueError('max_hops 1..6 and max_paths 1..1000 required')
    adjacency=collections.defaultdict(list)
    for edge in graph['edges']:
        if direction in {'outgoing','either'}:adjacency[edge['source']].append((edge['target'],edge,'forward'))
        if direction in {'incoming','either'}:adjacency[edge['target']].append((edge['source'],edge,'reverse'))
    queue=collections.deque([([subject],[],[])]);paths=[];expansions=0;truncated=False
    while queue:
        nodes,edges,traversal=queue.popleft()
        if len(edges)>=max_hops:continue
        for neighbor,edge,walk in adjacency[nodes[-1]]:
            expansions+=1
            if expansions>20000:truncated=True;queue.clear();break
            if neighbor in nodes:continue
            nn=nodes+[neighbor];ee=edges+[edge];tt=traversal+[{'edge_id':edge['id'],'from':nodes[-1],'to':neighbor,'direction':walk}]
            if target is None or nn[-1]==target:
                evidence=[];seen=set()
                for e in ee:
                    for value in e['evidence'] if isinstance(e['evidence'],list) else [e['evidence']]:
                        key=json.dumps(value,sort_keys=True,ensure_ascii=False)
                        if key not in seen:seen.add(key);evidence.append(value)
                paths.append({'node_ids':nn,'edges':copy.deepcopy(ee),'evidence':evidence,'traversal':tt})
                if len(paths)>=max_paths:truncated=bool(queue or len(adjacency[nodes[-1]])>1 or (len(ee)<max_hops and adjacency[nn[-1]] and (target is None or nn[-1]!=target)));queue.clear();break
            if target is None or nn[-1]!=target:queue.append((nn,ee,tt))
        if len(paths)>=max_paths or expansions>20000:break
    return {'status':'found' if paths else 'not_found','paths':paths,'truncated':truncated,'max_hops':max_hops,'direction':direction,'scope':'Paths retain original edge orientation and evidence. Reverse traversal does not create an inverse scientific relation, transitive conclusion or causality; a path is not a transitive scientific relation. No path means absent in this supplied graph only.'}
def merge_graphs(base,addition):
    _validate_graph(base)
    if not isinstance(addition,dict) or not isinstance(addition.get('nodes'),list) or not isinstance(addition.get('edges'),list):raise ValueError('Delta needs nodes and edges lists')
    # Validate delta endpoints against the union, while retaining conflict checks below.
    union_nodes={n['id']:n for n in base['nodes']}
    incoming_ids=[n.get('id') for n in addition['nodes']]
    if any(not isinstance(i,str) or not i for i in incoming_ids) or len(incoming_ids)!=len(set(incoming_ids)):raise ValueError('Delta node IDs must be unique strings')
    union_nodes.update({n['id']:n for n in addition['nodes']})
    _validate_graph({'nodes':list(union_nodes.values()),'edges':addition['edges']})
    merged=copy.deepcopy(base);conflicts=[]
    for kind in ['nodes','edges']:
        index={x['id']:x for x in merged[kind]}
        for row in addition[kind]:
            if row['id'] not in index:merged[kind].append(copy.deepcopy(row));index[row['id']]=merged[kind][-1]
            elif row!=index[row['id']]:conflicts.append({'kind':kind,'id':row['id'],'existing':index[row['id']],'incoming':row,'resolution':'Preserved existing object; resolve identity/provenance explicitly'})
    return {'valid':not conflicts,'graph':merged,'conflicts':conflicts,'scope':'Stable-ID union only. No fuzzy entity merge or automatic conflict overwrite.'}
def _iri(value):
    if not isinstance(value,str) or not re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:',value) or re.search(r'[\s<>"{}|^`\\\x00-\x20]',value):raise ValueError('Explicit absolute IRI required: '+str(value))
    return '<'+value+'>'
def _literal(value,language=None,datatype=None):
    if language and datatype:raise ValueError('Choose a language or a datatype, not both')
    if value is None or isinstance(value,(dict,list,tuple)):raise ValueError('Literal needs an explicit scalar value; use a supplied serialization/datatype for structured data')
    lexical='true' if value is True else 'false' if value is False else str(value)
    text=json.dumps(lexical,ensure_ascii=False)
    if language:
        if not re.fullmatch(r'[A-Za-z]+(?:-[A-Za-z0-9]+)*',language):raise ValueError('Invalid language tag')
        text+='@'+language
    elif datatype:text+='^^'+_iri(datatype)
    return text
def build_nanopubs(assertions,output_dir):
    errors=[];ready=[];seen=set()
    for a in assertions:
        try:
            if not a.get('id') or a['id'] in seen:raise ValueError('Unique nonempty assertion IDs required')
            seen.add(a['id']);s=_iri(a['subject']);p=_iri(a['predicate']);obj=a['object']
            if not isinstance(obj,dict):raise ValueError('object must explicitly contain iri or value')
            if ('iri' in obj)==('value' in obj):raise ValueError('object needs exactly one of iri/value')
            o=_iri(obj['iri']) if 'iri' in obj else _literal(obj['value'],obj.get('language'),obj.get('datatype'))
            if not a.get('evidence'):raise ValueError('Assertion evidence is required')
            for e in a['evidence']:
                _iri(e['source'])
                if not e.get('quote') or not e.get('locator'):raise ValueError('Each evidence needs exact quote and locator')
            ready.append((a,s,p,o))
        except (ValueError,KeyError,TypeError) as exc:errors.append({'id':a.get('id'),'error':str(exc)})
    if errors or not ready:return {'valid':False,'errors':errors or ['Nonempty assertions required'],'trig_files':[]}
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True);files=[];records=[]
    for a,s,p,o in ready:
        sha=hashlib.sha256(json.dumps(a,sort_keys=True,ensure_ascii=False).encode()).hexdigest();base='urn:np:sha256:'+sha
        head=base+':head';assertion=base+':assertion';provenance=base+':provenance';pubinfo=base+':pubinfo'
        lines=['@prefix np: <http://www.nanopub.org/nschema#> .','@prefix prov: <http://www.w3.org/ns/prov#> .','@prefix dct: <http://purl.org/dc/terms/> .','@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .']
        lines += [_iri(head)+' {',f'{_iri(base)} a np:Nanopublication ; np:hasAssertion {_iri(assertion)} ; np:hasProvenance {_iri(provenance)} ; np:hasPublicationInfo {_iri(pubinfo)} .','}',_iri(assertion)+' {',f'{s} {p} {o} .']
        if a.get('conditions'):
            conditions=a['conditions'] if isinstance(a['conditions'],str) else json.dumps(a['conditions'],ensure_ascii=False,sort_keys=True)
            lines.append(f'{_iri(assertion)} dct:description {_literal(conditions)} .')
        lines += ['}',_iri(provenance)+' {']
        for i,e in enumerate(a['evidence']):
            ev=base+':evidence:'+str(i)
            lines.extend([f'{_iri(assertion)} prov:wasDerivedFrom {_iri(ev)} .',f'{_iri(ev)} prov:wasQuotedFrom {_iri(e["source"])} ; rdf:value {_literal(e["quote"])} ; dct:description {_literal(e["locator"])} .'])
        stamp=datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
        lines+=['}',_iri(pubinfo)+' {',f'{_iri(base)} dct:created {_literal(stamp,datatype="http://www.w3.org/2001/XMLSchema#dateTime")} .','}']
        file=out/(sha[:16]+'.trig');file.write_text('\n'.join(lines)+'\n',encoding='utf-8');files.append(str(file));records.append({'id':a['id'],'nanopub_iri':base,'trig':str(file),'input_sha256':sha})
    validation='not_run'
    try:
        import rdflib
        for file in files:
            dataset=rdflib.Dataset();dataset.parse(file,format='trig')
            if len([g for g in dataset.graphs() if len(g)])!=4:raise ValueError('Four nonempty named graphs required')
            ill_typed=[str(value) for _,_,value,_ in dataset.quads((None,None,None,None)) if isinstance(value,rdflib.Literal) and getattr(value,'ill_typed',False)]
            if ill_typed:return {'valid':False,'records':records,'trig_files':files,'errors':[{'file':file,'error':'Ill-typed RDF literal; check actual value/datatype against the source','values':ill_typed}],'syntax_check':'RDF parsed but datatype validation failed'}
        validation='RDFLib parsed all datasets with four nonempty named graphs'
    except ImportError:validation='RDFLib unavailable; real RDF syntax check still required'
    return {'valid':True,'records':records,'trig_files':files,'syntax_check':validation,'scope':'Four-graph local export; quotes still need original-source verification. No signature, trusty URI, network publication or scientific truth certification claimed.'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['bibliography','citations','nanopub','paths','merge']);p.add_argument('--input',required=True);p.add_argument('--out',required=True);p.add_argument('--subject');p.add_argument('--target');p.add_argument('--max-hops',type=int,default=3);p.add_argument('--direction',choices=['outgoing','incoming','either'],default='outgoing');a=p.parse_args()
    if a.command=='bibliography':r=parse_bibtex(Path(a.input).read_text(encoding='utf-8-sig'))
    else:
        obj=json.loads(Path(a.input).read_text(encoding='utf-8-sig'))
        if a.command=='citations':r=citation_audit(obj['text'],obj['records'])
        elif a.command=='nanopub':r=build_nanopubs(obj['assertions'],Path(a.out).parent/'nanopubs')
        elif a.command=='paths':r=graph_paths(obj,a.subject,a.target,a.max_hops,direction=a.direction)
        else:r=merge_graphs(obj['base'],obj['addition'])
    target=Path(a.out);target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'report':a.out,'valid':r.get('valid'),'status':r.get('status')},ensure_ascii=False));return 2 if r.get('valid') is False else 0
if __name__=='__main__':raise SystemExit(main())
