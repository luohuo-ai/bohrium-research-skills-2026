#!/usr/bin/env python3
"""Template-based editable slide creation, targeted edits, adaptation and inspection."""
import argparse,copy,hashlib,json,math,re,zipfile
from pathlib import Path
from runtime_tools import load,save,sha

def inventory(path):
    from pptx import Presentation
    prs=Presentation(path);slides=[]
    for i,slide in enumerate(prs.slides,1):
        shapes=[]
        for sh in slide.shapes:
            d={'id':sh.shape_id,'name':sh.name,'type':str(sh.shape_type),'box_emu':[sh.left,sh.top,sh.width,sh.height],'is_placeholder':sh.is_placeholder,
              'text':sh.text if sh.has_text_frame else None,'has_chart':sh.has_chart,'has_table':sh.has_table}
            if sh.is_placeholder:d['placeholder_idx']=sh.placeholder_format.idx
            shapes.append(d)
        slides.append({'number':i,'layout':slide.slide_layout.name,'shapes':shapes,'notes':slide.notes_slide.notes_text_frame.text if slide.has_notes_slide and slide.notes_slide.notes_text_frame else ''})
    return {'source_sha256':sha(path),'size_emu':[prs.slide_width,prs.slide_height],'masters':len(prs.slide_masters),
      'layouts':[{'index':i,'name':l.name,'placeholders':[{'idx':p.placeholder_format.idx,'type':str(p.placeholder_format.type),'box_emu':[p.left,p.top,p.width,p.height]} for p in l.placeholders]} for i,l in enumerate(prs.slide_layouts)],'slides':slides}

def _remove_slides(prs):
    for sid in list(prs.slides._sldIdLst):prs.part.drop_rel(sid.rId);prs.slides._sldIdLst.remove(sid)

def _layout(prs,value):
    if isinstance(value,str):
        for layout in prs.slide_layouts:
            if layout.name==value:return layout
        raise ValueError('Requested template layout not found: '+value)
    if not isinstance(value,int) or not 0<=value<len(prs.slide_layouts):raise ValueError('Invalid layout index')
    return prs.slide_layouts[value]

def _text(shape,lines,size=None,font=None,color=None):
    from pptx.util import Pt
    from pptx.dml.color import RGBColor
    from pptx.oxml.xmlchemy import OxmlElement
    from pptx.enum.text import MSO_AUTO_SIZE
    if isinstance(lines,str):lines=lines.split('\n')
    tf=shape.text_frame;tf.clear();tf.word_wrap=True;tf.auto_size=MSO_AUTO_SIZE.NONE
    for i,line in enumerate(lines):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=str(line);p.space_after=Pt(8)
        if size is not None:p.font.size=Pt(size)
        for run in p.runs:
            if font:
                run.font.name=font;rpr=run._r.get_or_add_rPr();ea=rpr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}ea')
                if ea is None:ea=OxmlElement('a:ea');rpr.append(ea)
                ea.set('typeface',font)
            if color:run.font.color.rgb=RGBColor.from_string(color.lstrip('#'))

def _box(shape,values):
    from pptx.util import Inches
    shape.left,shape.top,shape.width,shape.height=[Inches(float(x)) for x in values]

def _picture(slide,path,box):
    from PIL import Image
    from pptx.util import Inches
    path=Path(path);left,top,w,h=map(float,box)
    with Image.open(path) as im:iw,ih=im.size
    if iw/ih>w/h:actualw=w;actualh=w*ih/iw
    else:actualh=h;actualw=h*iw/ih
    return slide.shapes.add_picture(str(path),Inches(left+(w-actualw)/2),Inches(top+(h-actualh)/2),width=Inches(actualw),height=Inches(actualh))

def _chart(slide,spec):
    from pptx.chart.data import CategoryChartData,XyChartData
    from pptx.enum.chart import XL_CHART_TYPE,XL_LEGEND_POSITION
    from pptx.util import Inches
    kind=spec.get('kind','column')
    if kind=='scatter':
        data=XyChartData()
        for s in spec['series']:
            series=data.add_series(s['name'])
            for x,y in s['points']:series.add_data_point(float(x),float(y))
        typ=XL_CHART_TYPE.XY_SCATTER
    else:
        data=CategoryChartData();data.categories=spec['categories']
        for series in spec['series']:
            if len(series['values'])!=len(spec['categories']):raise ValueError('Chart categories/values mismatch')
            data.add_series(series['name'],[float(x) for x in series['values']])
        typ={'column':XL_CHART_TYPE.COLUMN_CLUSTERED,'bar':XL_CHART_TYPE.BAR_CLUSTERED,'line':XL_CHART_TYPE.LINE_MARKERS}[kind]
    l,t,w,h=[Inches(float(x)) for x in spec['box']];chart=slide.shapes.add_chart(typ,l,t,w,h,data).chart
    chart.has_legend=len(spec['series'])>1
    if chart.has_legend:chart.legend.position=XL_LEGEND_POSITION.BOTTOM
    return chart

def build(plan,out):
    from pptx import Presentation
    from pptx.util import Inches
    template=plan.get('template')
    if not template and plan.get('template_required',True):raise ValueError('Actual task template required; discover input files instead of inventing one')
    prs=Presentation(template) if template else Presentation();template_hash=sha(template) if template else None
    _remove_slides(prs);evidence=[];changes=[]
    if plan.get('max_slides') and len(plan['slides'])>int(plan['max_slides']):raise ValueError('Slide count exceeds case limit')
    for i,item in enumerate(plan['slides'],1):
        slide=prs.slides.add_slide(_layout(prs,item.get('layout',1)));title=slide.shapes.title
        if title is None:
            if not plan.get('allow_textbox_fallback',False):raise ValueError('Template layout lacks title placeholder; choose an actual matching layout')
            title=slide.shapes.add_textbox(Inches(.6),Inches(.3),prs.slide_width-Inches(1.2),Inches(.8))
        _text(title,item['title'],item.get('title_size',plan.get('title_size',28)),plan.get('font'))
        body=None;idx=item.get('body_placeholder_idx')
        for ph in slide.placeholders:
            if ph==title:continue
            if idx is not None and ph.placeholder_format.idx==idx:body=ph;break
            if idx is None and ph.has_text_frame and str(ph.placeholder_format.type).startswith(('BODY','OBJECT','SUBTITLE')):body=ph;break
        if item.get('bullets'):
            if body is None:
                if not plan.get('allow_textbox_fallback',False):raise ValueError('No body placeholder: inspect template or explicitly allow fallback')
                body=slide.shapes.add_textbox(Inches(.6),Inches(1.4),prs.slide_width-Inches(1.2),prs.slide_height-Inches(2.2))
            if item.get('body_box'):_box(body,item['body_box'])
            _text(body,item['bullets'],item.get('body_size',plan.get('body_size',20)),plan.get('font'))
        for pic in item.get('pictures',[]):_picture(slide,pic['path'],pic['box'])
        for spec in item.get('charts',[]):_chart(slide,spec)
        for spec in item.get('tables',[]):
            cells=spec['cells'];ncols=len(cells[0]);rows=len(cells)
            if any(len(x)!=ncols for x in cells):raise ValueError('Ragged slide table')
            l,t,w,h=[Inches(float(x)) for x in spec['box']];table=slide.shapes.add_table(rows,ncols,l,t,w,h).table
            for r in range(rows):
                for c in range(ncols):table.cell(r,c).text=str(cells[r][c])
        refs=item.get('sources',[])
        if not refs:raise ValueError('Every slide needs concrete source locators or an explicit source-unavailable record')
        notes=item.get('notes','')
        if not notes:raise ValueError('Speaker notes required; explain evidence, transition and limitations rather than repeating bullets')
        slide.notes_slide.notes_text_frame.text=notes+'\n\nEvidence: '+json.dumps(refs,ensure_ascii=False)
        evidence.append({'slide':i,'title':item['title'],'claim':item.get('claim',item['title']),'sources':refs,'uncertainty':item.get('uncertainty',[]),'notes':notes})
        changes.append({'slide':i,'action':'created from actual template layout','layout':slide.slide_layout.name})
    out=Path(out)
    if template and out.resolve()==Path(template).resolve():raise ValueError('Do not overwrite source template')
    out.parent.mkdir(parents=True,exist_ok=True);prs.save(out)
    report={'template_sha256':template_hash,'output_sha256':sha(out),'slides':len(prs.slides),'evidence':evidence,'changes':changes,'rendered':False}
    save(out.with_suffix('.evidence.json'),report);return report

def edit(source,operations,out):
    from pptx import Presentation
    prs=Presentation(source);before=inventory(source);changes=[]
    if Path(source).resolve()==Path(out).resolve():raise ValueError('Source and output must differ for rollback')
    for op in operations:
        page=int(op['slide'])
        if not 1<=page<=len(prs.slides):raise ValueError('Invalid slide number')
        slide=prs.slides[page-1]
        if op['action']=='notes':
            old=slide.notes_slide.notes_text_frame.text;slide.notes_slide.notes_text_frame.text=op['text'];changes.append({**op,'before':old});continue
        matches=[s for s in slide.shapes if s.shape_id==int(op['shape_id'])]
        if len(matches)!=1:raise ValueError('Shape ID not uniquely found')
        sh=matches[0]
        if op['action']=='replace_text':
            if not sh.has_text_frame:raise ValueError('Target not editable text')
            old=sh.text
            if 'expected_before' in op and op['expected_before']!=old:raise ValueError('Source changed since edit plan; stop instead of editing wrong content')
            paragraphs=op['text'].split('\n');existing=list(sh.text_frame.paragraphs)
            for i,text in enumerate(paragraphs):
                p=existing[i] if i<len(existing) else sh.text_frame.add_paragraph()
                if p.runs:p.runs[0].text=text
                else:p.text=text
                for run in list(p.runs)[1:]:run.text=''
            for p in existing[len(paragraphs):]:sh.text_frame._txBody.remove(p._p)
            changes.append({**op,'before':old})
        elif op['action']=='move':
            old=[sh.left,sh.top,sh.width,sh.height];_box(sh,op['box']);changes.append({**op,'before_box_emu':old})
        else:raise ValueError('Unsupported edit action; do not silently rebuild unrelated slides')
    prs.save(out);after=inventory(out)
    changed={int(x['slide']) for x in operations};untouched=[]
    for a,b in zip(before['slides'],after['slides']):
        if a['number'] not in changed:
            if a!=b:raise ValueError('Unrequested slide content changed')
            untouched.append(a['number'])
    report={'source_sha256':sha(source),'output_sha256':sha(out),'changes':changes,'untouched_slides':untouched,'untouched_content_inventory_equal':True,'rendered':False}
    save(Path(out).with_suffix('.changes.json'),report);return report

def _clone_part(src,package,memo,reserved):
    from pptx.opc.packuri import PackURI
    if src in memo:return memo[src]
    original=Path(str(src.partname));n=1
    while True:
        name=original.with_name(original.stem+'-import'+str(n)+original.suffix).as_posix()
        if name not in reserved:break
        n+=1
    reserved.add(name);new=src.__class__.load(PackURI(name),src.content_type,package,src.blob);memo[src]=new;mapping={}
    for rel in src.rels.values():
        if rel.is_external:rid=new.rels.get_or_add_ext_rel(rel.reltype,rel.target_ref)
        else:rid=new.rels.get_or_add(rel.reltype,_clone_part(rel.target_part,package,memo,reserved))
        mapping[rel.rId]=rid
    if hasattr(new,'_element'):
        for e in new._element.iter():
            for k,v in list(e.attrib.items()):
                if k.startswith('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}') and v in mapping:e.set(k,mapping[v])
    return new

def adapt(source,template,config,out):
    from pptx import Presentation
    from pptx.util import Inches,Pt
    src=Presentation(source);dst=Presentation(template);_remove_slides(dst);memo={};reserved={str(p.partname) for p in dst.part.package.iter_parts()};mapping=[]
    if Path(out).resolve() in {Path(source).resolve(),Path(template).resolve()}:raise ValueError('Keep original source and template for rollback')
    for n,original in enumerate(src.slides,1):
        layout=config.get('slide_layouts',{}).get(str(n),config.get('layout',1));slide=dst.slides.add_slide(_layout(dst,layout))
        # Template master/layout/background persist; source foreground shapes remain editable.
        for sh in list(slide.shapes):sh._element.getparent().remove(sh._element)
        scale=min(dst.slide_width/src.slide_width,dst.slide_height/src.slide_height);dx=(dst.slide_width-src.slide_width*scale)/2;dy=(dst.slide_height-src.slide_height*scale)/2;idmap={};cloned=[]
        for sh in original.shapes:
            elem=copy.deepcopy(sh._element)
            for node in elem.iter():
                if node.tag.endswith('}cNvPr'):
                    old=node.get('id');newid=str(slide.shapes._next_shape_id+len(idmap));idmap[old]=newid;node.set('id',newid)
                for key,value in list(node.attrib.items()):
                    if key.startswith('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'):
                        rel=original.part.rels[value]
                        rid=slide.part.rels.get_or_add_ext_rel(rel.reltype,rel.target_ref) if rel.is_external else slide.part.relate_to(_clone_part(rel.target_part,dst.part.package,memo,reserved),rel.reltype)
                        node.set(key,rid)
            slide.shapes._spTree.insert_element_before(elem,'p:extLst');cloned.append(elem)
            newshape=slide.shapes[-1];newshape.left=int(dx+sh.left*scale);newshape.top=int(dy+sh.top*scale);newshape.width=int(sh.width*scale);newshape.height=int(sh.height*scale)
            if newshape.has_text_frame:
                for margin in ['margin_left','margin_right','margin_top','margin_bottom']:setattr(newshape.text_frame,margin,max(0,int(getattr(newshape.text_frame,margin)*scale)))
                for p in newshape.text_frame.paragraphs:
                    if p.font.size is not None:p.font.size=Pt(max(config.get('min_font_size',14),p.font.size.pt*scale))
                    for run in p.runs:
                        if run.font.size is not None:run.font.size=Pt(max(config.get('min_font_size',14),run.font.size.pt*scale))
                        if config.get('font'):run.font.name=config['font']
            if newshape.has_table:
                # OOXML stores a separate table grid/row geometry. Scaling only the
                # graphicFrame clips real cell content even when outer bounds look valid.
                for col in newshape.table.columns:col.width=max(1,int(round(col.width*scale)))
                for row in newshape.table.rows:row.height=max(1,int(round(row.height*scale)))
                for row in newshape.table.rows:
                    for cell in row.cells:
                        for margin in ['margin_left','margin_right','margin_top','margin_bottom']:setattr(cell,margin,max(0,int(getattr(cell,margin)*scale)))
                        for p in cell.text_frame.paragraphs:
                            if p.font.size is not None:p.font.size=Pt(max(config.get('min_font_size',14),p.font.size.pt*scale))
                            elif not any(r.font.size is not None for r in p.runs):
                                inherited=original.slide_layout.slide_master._element.xpath('./p:txStyles/p:otherStyle/a:lvl1pPr/a:defRPr')
                                if not inherited or inherited[0].get('sz') is None:inherited=src.part._element.xpath('./p:defaultTextStyle/a:lvl1pPr/a:defRPr')
                                if inherited and inherited[0].get('sz') is not None:p.font.size=Pt(max(config.get('min_font_size',14),float(inherited[0].get('sz'))/100*scale))
                            for run in p.runs:
                                if run.font.size is not None:run.font.size=Pt(max(config.get('min_font_size',14),run.font.size.pt*scale))
                                if config.get('font'):run.font.name=config['font']
        for elem in cloned:
            for node in elem.iter():
                if node.tag.endswith(('}stCxn','}endCxn')) and node.get('id') in idmap:node.set('id',idmap[node.get('id')])
        if original.has_notes_slide and original.notes_slide.notes_text_frame:slide.notes_slide.notes_text_frame.text=original.notes_slide.notes_text_frame.text
        mapping.append({'slide':n,'source_layout':original.slide_layout.name,'target_layout':slide.slide_layout.name,'shape_count':len(slide.shapes),'scale':scale})
    if config.get('max_slides') and len(dst.slides)>config['max_slides']:raise ValueError('Slide limit exceeded')
    dst.save(out);report={'source_sha256':sha(source),'template_sha256':sha(template),'output_sha256':sha(out),'mapping':mapping,'rendered':False,
      'limits':['Foreground shapes are scaled and preserved, including editable charts and tables. Match title/body boxes, fonts and colors to actual template rules after inspecting rendered pages; generic scaling does not certify a polished adaptation.']}
    save(Path(out).with_suffix('.adaptation.json'),report);return report

def preflight(path,config=None):
    from pptx import Presentation
    prs=Presentation(path);config=config or {};issues=[];slides=[]
    for n,s in enumerate(prs.slides,1):
        shapes=[];ids=[]
        for sh in s.shapes:
            ids.append(sh.shape_id);outside=sh.left<0 or sh.top<0 or sh.left+sh.width>prs.slide_width+10 or sh.top+sh.height>prs.slide_height+10
            if outside:issues.append({'slide':n,'shape':sh.shape_id,'kind':'outside_canvas'})
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    if p.text.strip() and p.font.size and p.font.size.pt<config.get('min_font_size',10):issues.append({'slide':n,'shape':sh.shape_id,'kind':'small_paragraph_font','font_pt':p.font.size.pt})
                    for r in p.runs:
                        if r.font.size and r.font.size.pt<config.get('min_font_size',10):issues.append({'slide':n,'shape':sh.shape_id,'kind':'small_explicit_font','font_pt':r.font.size.pt})
            if sh.has_table:
                total_width=sum(c.width for c in sh.table.columns);total_height=sum(r.height for r in sh.table.rows)
                if abs(total_width-sh.width)>50 or abs(total_height-sh.height)>50:issues.append({'slide':n,'shape':sh.shape_id,'kind':'table_grid_frame_mismatch','grid_emu':[total_width,total_height],'frame_emu':[sh.width,sh.height]})
                for row in sh.table.rows:
                    for cell in row.cells:
                        for p in cell.text_frame.paragraphs:
                            sizes=[p.font.size.pt] if p.font.size else []
                            sizes.extend(r.font.size.pt for r in p.runs if r.font.size)
                            if p.text.strip() and any(v<config.get('min_font_size',10) for v in sizes):issues.append({'slide':n,'shape':sh.shape_id,'kind':'small_table_font','font_pts':sizes})
            shapes.append({'id':sh.shape_id,'editable_text':sh.has_text_frame,'native_chart':sh.has_chart,'native_table':sh.has_table})
        if len(set(ids))!=len(ids):issues.append({'slide':n,'kind':'duplicate_shape_ids'})
        slides.append({'slide':n,'layout':s.slide_layout.name,'shapes':shapes,'speaker_notes_present':s.has_notes_slide and bool(s.notes_slide.notes_text_frame.text.strip())})
    if config.get('max_slides') and len(prs.slides)>config['max_slides']:issues.append({'kind':'slide_count_exceeded'})
    return {'output_sha256':sha(path),'slide_count':len(prs.slides),'slides':slides,'issues':issues,'structural_pass':not issues,
      'rendered':False,'limits':['This is a structure check. Real Office export and visual inspection of every slide are required to confirm overflow, fonts, clipping and appearance.']}

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='cmd',required=True)
    q=sp.add_parser('inspect');q.add_argument('--input',required=True);q.add_argument('--out',required=True)
    q=sp.add_parser('build');q.add_argument('--plan',required=True);q.add_argument('--out',required=True)
    q=sp.add_parser('edit');q.add_argument('--input',required=True);q.add_argument('--operations',required=True);q.add_argument('--out',required=True)
    q=sp.add_parser('adapt');q.add_argument('--input',required=True);q.add_argument('--template',required=True);q.add_argument('--config',required=True);q.add_argument('--out',required=True)
    q=sp.add_parser('check');q.add_argument('--input',required=True);q.add_argument('--config');q.add_argument('--out',required=True)
    a=p.parse_args()
    if a.cmd=='inspect':save(a.out,inventory(a.input))
    elif a.cmd=='build':build(load(a.plan),a.out)
    elif a.cmd=='edit':edit(a.input,load(a.operations),a.out)
    elif a.cmd=='adapt':adapt(a.input,a.template,load(a.config),a.out)
    else:save(a.out,preflight(a.input,load(a.config) if a.config else None))
if __name__=='__main__':main()
