#!/usr/bin/env python3
"""Exact SVG labels, explicit style maps and non-target preservation measurements."""
import argparse,copy,hashlib,json,math,re
from pathlib import Path
from xml.etree import ElementTree as ET
from runtime_tools import load,save,sha,render
SVG='http://www.w3.org/2000/svg';ET.register_namespace('',SVG)

def _font(path,family,size):
    from PIL import ImageFont
    if path:return ImageFont.truetype(str(path),max(1,int(round(size))))
    from matplotlib.font_manager import FontProperties,findfont
    actual=findfont(FontProperties(family=family),fallback_to_default=False)
    return ImageFont.truetype(actual,max(1,int(round(size))))

def fit_text(text,width,height,font_path=None,font_family='DejaVu Sans',max_size=18,min_size=10,line_spacing=1.2):
    if not text or width<=0 or height<=0:raise ValueError('Label text and positive available box required')
    from matplotlib.ft2font import FT2Font
    probe=_font(font_path,font_family,max_size);cmap=FT2Font(probe.path).get_charmap()
    missing=sorted(set(c for c in text if not c.isspace() and ord(c) not in cmap))
    if missing:raise ValueError('Selected font has no actual glyphs for '+repr(''.join(missing))+'; choose a case-approved covering font')
    # Keep scientific Latin tokens intact; CJK text can wrap between characters without deleting them.
    tokens=re.findall(r'[\u3400-\u9fff]|[^\s\u3400-\u9fff]+|[ \t]+|\n',text)
    for size in range(int(max_size),int(min_size)-1,-1):
        font=_font(font_path,font_family,size);lines=[];line='';failed=False
        for token in tokens:
            if token=='\n':lines.append(line.rstrip());line='';continue
            candidate=line+token
            if font.getlength(candidate.rstrip())<=width:line=candidate
            elif not token.strip():continue
            elif line.strip():
                lines.append(line.rstrip());line=token.lstrip()
                if font.getlength(line)>width:failed=True;break
            else:failed=True;break
        if line:lines.append(line.rstrip())
        if not failed and len(lines)*size*line_spacing<=height:
            return {'lines':lines,'font_size':size,'line_height':size*line_spacing,'max_measured_line_width':max(font.getlength(x) for x in lines),'measured_height':len(lines)*size*line_spacing}
    raise ValueError('Exact text does not fit at minimum readable font size; enlarge allowed label box or rearrange per case, never delete qualifiers')

def _index(root):
    ids={}
    for node in root.iter():
        key=node.get('id')
        if key:
            if key in ids:raise ValueError('Duplicate SVG id '+key)
            ids[key]=node
    return ids

def _non_target(root,ids):
    root=copy.deepcopy(root)
    for parent in root.iter():
        for child in list(parent):
            if child.get('id') in ids:parent.remove(child)
    return ET.tostring(root,encoding='utf-8')

def _transform(value):
    import numpy as np
    matrix=np.eye(3);parts=list(re.finditer(r'([A-Za-z]+)\s*\(([^)]*)\)',value));tail=re.sub(r'[A-Za-z]+\s*\([^)]*\)','',value)
    if tail.strip(' ,\t\r\n'):raise ValueError('Unrecognized SVG transform syntax')
    for match in parts:
        name=match[1];raw=match[2];numbers=re.findall(r'[+-]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][+-]?\d+)?',raw)
        if re.sub(r'[+-]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][+-]?\d+)?','',raw).strip(' ,\t\r\n'):raise ValueError('Invalid transform arguments')
        vals=list(map(float,numbers));m=np.eye(3)
        if name=='matrix' and len(vals)==6:a,b,c,d,e,f=vals;m=np.array([[a,c,e],[b,d,f],[0,0,1.]])
        elif name=='translate' and len(vals) in {1,2}:m[0,2]=vals[0];m[1,2]=vals[1] if len(vals)==2 else 0
        elif name=='scale' and len(vals) in {1,2}:m[0,0]=vals[0];m[1,1]=vals[-1]
        elif name=='rotate' and len(vals) in {1,3}:
            theta=math.radians(vals[0]);m[:2,:2]=[[math.cos(theta),-math.sin(theta)],[math.sin(theta),math.cos(theta)]]
            if len(vals)==3:cx,cy=vals[1:];m[0,2]=cx-m[0,0]*cx-m[0,1]*cy;m[1,2]=cy-m[1,0]*cx-m[1,1]*cy
        elif name in {'skewX','skewY'} and len(vals)==1:m[0 if name=='skewX' else 1,1 if name=='skewX' else 0]=math.tan(math.radians(vals[0]))
        else:raise ValueError('Unsupported transform '+name)
        matrix=matrix@m
    if not np.isfinite(matrix).all():raise ValueError('Nonfinite SVG transform')
    return matrix

def labels(svg,config,output):
    if Path(svg).resolve()==Path(output).resolve():raise ValueError('Preserve original SVG; source and output must differ')
    tree=ET.parse(svg);root=tree.getroot();original=copy.deepcopy(root);index=_index(root);records=[]
    language=config['language']
    if language not in {'en','zh','bilingual'}:raise ValueError('Language must be explicit en, zh or bilingual')
    targets=[x['id'] for x in config['labels']]
    if len(set(targets))!=len(targets):raise ValueError('Duplicate label targets')
    for item in config['labels']:
        key=item['id']
        if key not in index:raise ValueError('Label target missing: '+key)
        node=index[key]
        if node.tag.split('}')[-1]!='text':raise ValueError('Target must identify the actual text node, not a scientific shape')
        # Configured boxes use root SVG user coordinates. Cancel only the target's inherited
        # transform; scientific parent geometry remains byte-for-byte unchanged in XML.
        import numpy as np
        parents={child:parent for parent in root.iter() for child in parent}
        ancestor=parents.get(node);chain=[]
        while ancestor is not None:
            if ancestor.get('transform'):chain.append(ancestor.get('transform'))
            ancestor=parents.get(ancestor)
        inherited=np.eye(3)
        for transform in reversed(chain):inherited=inherited@_transform(transform)
        if abs(float(np.linalg.det(inherited)))<1e-12:raise ValueError('Singular SVG parent transform')
        inverse=np.linalg.inv(inherited)
        if np.allclose(inverse,np.eye(3)):
            if 'transform' in node.attrib:del node.attrib['transform']
        else:node.set('transform','matrix('+','.join(format(float(v),'.15g') for v in [inverse[0,0],inverse[1,0],inverse[0,1],inverse[1,1],inverse[0,2],inverse[1,2]])+')')
        if language=='bilingual':text=item.get('bilingual') or item['en']+'\n'+item['zh']
        else:text=item[language]
        old=''.join(node.itertext());box=item['box'];x,y,w,h=map(float,box)
        fit=fit_text(text,w,h,font_path=item.get('font_path',config.get('font_path')),font_family=item.get('font_family',config.get('font_family','DejaVu Sans')),
                     max_size=item.get('max_font_size',config.get('max_font_size',18)),min_size=item.get('min_font_size',config.get('min_font_size',10)))
        for child in list(node):node.remove(child)
        node.text=None;node.set('x',str(x));node.set('y',str(y+fit['font_size']));node.set('font-size',str(fit['font_size']));node.set('font-family',item.get('font_family',config.get('font_family','DejaVu Sans')))
        node.set('text-anchor','start')
        # Inline old CSS font properties would otherwise override the new presentation attributes.
        style=node.get('style','');style=';'.join(s for s in style.split(';') if s.strip() and s.split(':',1)[0].strip() not in {'font','font-size','font-family','text-anchor'})
        if style:node.set('style',style)
        elif 'style' in node.attrib:del node.attrib['style']
        for i,line in enumerate(fit['lines']):
            t=ET.SubElement(node,'{'+SVG+'}tspan',{'x':str(x),'y':str(y+fit['font_size']+i*fit['line_height'])});t.text=line
        exact=''.join(text.split());actual=''.join(''.join(node.itertext()).split())
        if exact!=actual:raise ValueError('Replacement lost text or symbols')
        records.append({'id':key,'before':old,'target_text':text,'rendered_text_without_wrap':''.join(node.itertext()),'exact_nonwhitespace_match':exact==actual,'box':box,**fit})
    preserved=_non_target(original,set(targets))==_non_target(root,set(targets))
    if not preserved:raise AssertionError('Non-target SVG content changed')
    tree.write(output,encoding='utf-8',xml_declaration=True)
    report={'language':language,'source_sha256':sha(svg),'output_sha256':sha(output),'labels':records,'non_target_svg_xml_unchanged':preserved,
       'limits':['Measured font advances do not prove final rendered glyph coverage or non-overlap with unrelated graphics; render and inspect actual output.',
                 'This helper edits actual SVG text. Raster inputs require the case-provided image model and exact regional compositing; do not invent an editable source.']}
    return report

def style_series(inputs,config,outdir):
    out=Path(outdir);out.mkdir(parents=True,exist_ok=True);files=[];asset_map=[]
    if len({Path(p).name for p in inputs})!=len(inputs):raise ValueError('Input basenames collide; assign distinct panel names before writing series')
    rules=config.get('objects',{})
    if not rules and not config.get('by_file'):raise ValueError('Explicit SVG object-id -> style mapping required')
    allowed={'fill','stroke','stroke-width','font-family','font-size','stroke-linejoin','stroke-linecap'}
    for source in inputs:
        tree=ET.parse(source);root=tree.getroot();idx=_index(root);before={k:copy.deepcopy(v.attrib) for k,v in idx.items()};applied=[]
        local_rules={**rules,**config.get('by_file',{}).get(Path(source).name,{})}
        specific=config.get('by_file',{}).get(Path(source).name,{})
        if set(specific)-set(idx):raise ValueError('Per-file object mapping contains absent IDs: '+str(set(specific)-set(idx)))
        if any('!important' in (x.text or '') for x in root.iter() if x.tag.split('}')[-1]=='style'):raise ValueError('Important CSS rules need source-aware review before applying a presentation style')
        original=copy.deepcopy(root)
        for key,attrs in local_rules.items():
            if key not in idx:continue
            if set(attrs)-allowed:raise ValueError('Style change would alter geometry/content: '+str(set(attrs)-allowed))
            node=idx[key]
            for name,value in attrs.items():node.set(name,str(value))
            # Remove conflicting inline declarations only for explicitly approved properties.
            css=';'.join(s for s in node.get('style','').split(';') if s.strip() and s.split(':',1)[0].strip() not in attrs)
            node.set('style',';'.join([css,*[name+':'+str(value) for name,value in attrs.items()]]).strip(';'))
            applied.append(key);asset_map.append({'file':Path(source).name,'object_id':key,'before_attributes':before[key],'applied_style':attrs})
        if not applied:raise ValueError('No declared objects matched '+str(source))
        target=out/Path(source).name
        if target.resolve()==Path(source).resolve():raise ValueError('Do not overwrite original figure')
        def scientific(node):
            clone=copy.deepcopy(node)
            for e in clone.iter():
                for key in allowed:e.attrib.pop(key,None)
                if 'style' in e.attrib:
                    keep=';'.join(s for s in e.get('style').split(';') if s.strip() and s.split(':',1)[0].strip() not in allowed)
                    if keep:e.set('style',keep)
                    else:del e.attrib['style']
            return ET.tostring(clone)
        preserved=scientific(original)==scientific(root)
        if not preserved:raise AssertionError('Series style update changed geometry, text, identity or relationships')
        tree.write(target,encoding='utf-8',xml_declaration=True);files.append({'source':str(source),'output':str(target),'source_sha256':sha(source),'sha256':sha(target),'objects':applied,'element_count':sum(1 for _ in root.iter()),'non_style_content_unchanged':preserved})
    report={'files':files,'asset_mapping':asset_map,'style_configuration':config,'image_model_called_by_helper':False,
      'limits':['Explicit vector style edits only. Run the case-provided image model for required generative edits; log actual request, reference assets and output paths separately.']}
    save(out/'asset-style-map.json',report);save(out/'reusable-style.json',config);return report

def compare_outside_masks(before,after,boxes,tolerance=0):
    from PIL import Image
    import numpy as np
    a=np.array(Image.open(before).convert('RGBA'));b=np.array(Image.open(after).convert('RGBA'))
    if a.shape!=b.shape:raise ValueError('Canvas dimensions changed')
    mask=np.zeros(a.shape[:2],dtype=bool)
    for x,y,w,h in boxes:
        x,y,w,h=map(int,(x,y,w,h))
        if x<0 or y<0 or w<1 or h<1 or x+w>a.shape[1] or y+h>a.shape[0]:raise ValueError('Mask outside image')
        mask[y:y+h,x:x+w]=True
    diff=np.max(np.abs(a.astype(int)-b.astype(int)),axis=2);outside=diff[~mask]
    return {'outside_mask_pixels':int(outside.size),'changed_outside_mask':int((outside>tolerance).sum()),'maximum_channel_difference':int(outside.max()) if outside.size else 0,
      'pass':bool((outside<=tolerance).all()) if outside.size else None,'tolerance':tolerance,'verification_scope':'Pixels outside approved masks only; an all-canvas mask provides no preservation evidence.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='command',required=True)
    q=sp.add_parser('labels');q.add_argument('--input',required=True);q.add_argument('--config',required=True);q.add_argument('--output',required=True)
    q=sp.add_parser('series');q.add_argument('--input',action='append',required=True);q.add_argument('--config',required=True);q.add_argument('--out',required=True)
    q=sp.add_parser('outside-diff');q.add_argument('--before',required=True);q.add_argument('--after',required=True);q.add_argument('--config',required=True);q.add_argument('--out',required=True)
    a=p.parse_args()
    if a.command=='labels':
        Path(a.output).parent.mkdir(parents=True,exist_ok=True);d=labels(a.input,load(a.config),a.output);save(Path(a.output).with_suffix('.labels.json'),d)
    elif a.command=='series':d=style_series(a.input,load(a.config),a.out)
    else:d=compare_outside_masks(a.before,a.after,load(a.config)['boxes']);save(a.out,d)
    print(json.dumps(d,ensure_ascii=False))
if __name__=='__main__':main()
