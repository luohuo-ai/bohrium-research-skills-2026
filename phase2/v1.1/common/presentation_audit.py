#!/usr/bin/env python3
"""Validate actual source locators and compare native slide text with actual rendered PDF regions."""
import argparse,json,re,unicodedata
from pathlib import Path
from runtime_tools import load,save,sha

def compact(text):return re.sub(r'\s+','',unicodedata.normalize('NFKC',str(text)).replace('\u00ad','').replace('−','-'))

def verify_evidence(plan,allowed_roots):
    roots=[Path(p).resolve() for p in allowed_roots];cache={};issues=[];manual=[];slides=[]
    for i,slide in enumerate(plan['slides'],1):
        checked=[]
        if not slide.get('sources'):issues.append({'slide':i,'kind':'no_source_locators'})
        for source in slide.get('sources',[]):
            entry={'declared':source};checked.append(entry)
            try:
                raw=source.get('file') or source.get('path')
                if not raw:raise ValueError('Source file path missing')
                path=Path(raw);path=path.resolve() if path.is_absolute() else (roots[0]/path).resolve()
                if not any(path.is_relative_to(r) for r in roots):raise ValueError('Source outside declared case-material roots')
                if path.suffix.lower() not in {'.pdf','.txt','.md','.tex','.csv','.tsv','.json'}:raise ValueError('Unsupported source type; inspect with the actual case tool')
                if re.search(r'credential|password|api.?key|\.env$',path.name,re.I):raise ValueError('Credential-like source is not a research citation')
                if path not in cache:
                    if path.suffix.lower()=='.pdf':
                        import fitz
                        with fitz.open(path) as doc:
                            if doc.needs_pass:raise ValueError('Encrypted source requires an authorized readable copy')
                            data={'pages':[p.get_text(sort=True) for p in doc]}
                    else:data={'text':path.read_text(encoding='utf-8-sig')}
                    data['sha256']=sha(path);cache[path]=data
                data=cache[path];entry['source_sha256']=data['sha256']
                if 'pages' in data:
                    page=source.get('page')
                    if not isinstance(page,int) or isinstance(page,bool) or not 1<=page<=len(data['pages']):raise ValueError('Actual PDF page locator missing or out of range')
                    text=data['pages'][page-1]
                else:
                    text=data['text']
                    if 'line' in source:
                        line=source['line'];lines=text.splitlines()
                        if not isinstance(line,int) or isinstance(line,bool) or not 1<=line<=len(lines):raise ValueError('Actual line locator out of range')
                        text=lines[line-1]
                    if 'pointer' in source:
                        value=load(path)
                        for token in source['pointer'].strip('/').split('/') if source['pointer'] else []:
                            token=token.replace('~1','/').replace('~0','~');value=value[int(token)] if isinstance(value,list) else value[token]
                        text=value if isinstance(value,str) else json.dumps(value,ensure_ascii=False)
                quote=source.get('quote')
                if quote:
                    if not compact(quote) or compact(quote) not in compact(text):raise ValueError('Declared quotation is not present at the actual source locator')
                    entry['status']='locator_and_quote_verified'
                else:entry['status']='locator_only';manual.append({'slide':i,'file':str(path),'reason':'No exact quote/value anchor; scientific support requires source review'})
            except (OSError,ValueError,KeyError,IndexError) as exc:entry.update(status='invalid',error=str(exc));issues.append({'slide':i,'source':source,'error':str(exc)})
        slides.append({'slide':i,'title':slide.get('title'),'sources':checked})
    return {'structural_pass':not issues,'quoted_sources_machine_verified':not issues and not manual,'issues':issues,'manual_review':manual,'slides':slides,
      'limits':['Actual locator/quote checks do not certify that the slide claim is scientifically entailed. Verify meaning, units, conditions, figure identity and uncertainty against the original source.',
                'Scanned/outlined source text needs actual OCR and visual verification; absence of extractable text is not proof that the source claim is false.']}

def audit_rendered_text(pptx,pdf):
    from pptx import Presentation
    import fitz
    prs=Presentation(pptx);slides=[];manual=[]
    with fitz.open(pdf) as doc:
        count_matches=len(doc)==len(prs.slides)
        for i,slide in enumerate(prs.slides):
            if i>=len(doc):slides.append({'slide':i+1,'missing_text':[{'reason':'No rendered PDF page'}]});continue
            page=doc[i];sx=page.rect.width/prs.slide_width;sy=page.rect.height/prs.slide_height;expected=[]
            def add(text,l,t,w,h,shape_id,kind):
                if text.strip():expected.append({'text':text,'bbox_pt':[l*sx-.5,t*sy-.5,(l+w)*sx+.5,(t+h)*sy+.5],'shape_id':shape_id,'kind':kind})
            for shape in slide.shapes:
                if hasattr(shape,'shapes'):manual.append({'slide':i+1,'shape_id':shape.shape_id,'reason':'Grouped or transformed drawing needs actual visual review'})
                if shape.has_text_frame:
                    for p in shape.text_frame.paragraphs:add(p.text,shape.left,shape.top,shape.width,shape.height,shape.shape_id,'native_text')
                if shape.has_table:
                    table=shape.table;top=shape.top
                    for r,row in enumerate(table.rows):
                        left=shape.left
                        for c,cell in enumerate(row.cells):
                            if not cell.is_spanned:
                                width=sum(table.columns[j].width for j in range(c,min(c+cell.span_width,len(table.columns))));height=sum(table.rows[j].height for j in range(r,min(r+cell.span_height,len(table.rows))))
                                add(cell.text,left,top,width,height,shape.shape_id,'native_table_cell')
                            left+=table.columns[c].width
                        top+=row.height
                if shape.has_chart:
                    chart=shape.chart;manual.append({'slide':i+1,'shape_id':shape.shape_id,'reason':'Native chart geometry, value-to-mark mapping and axis legibility require visual inspection'})
                    if chart.has_title and chart.chart_title.has_text_frame:
                        add(chart.chart_title.text_frame.text,shape.left,shape.top,shape.width,shape.height,shape.shape_id,'chart_title')
                    try:
                        from pptx.enum.chart import XL_TICK_LABEL_POSITION
                        if chart.category_axis.tick_label_position!=XL_TICK_LABEL_POSITION.NONE:
                            for category in chart.plots[0].categories:add(str(category.label),shape.left,shape.top,shape.width,shape.height,shape.shape_id,'chart_category')
                    except (ValueError,AttributeError):pass
                    if chart.has_legend:
                        for series in chart.series:add(series.name,shape.left,shape.top,shape.width,shape.height,shape.shape_id,'chart_legend')
                if str(shape.shape_type).startswith('PICTURE'):manual.append({'slide':i+1,'shape_id':shape.shape_id,'reason':'Source image/figure content and labels require visual inspection or verified OCR'})
            missing=[]
            consumed={}
            for item in expected:
                rect=fitz.Rect(item['bbox_pt'])&page.rect;actual=page.get_text('text',clip=rect,sort=True) if not rect.is_empty else ''
                text=compact(actual);needle=compact(item['text']);region=(item['shape_id'],tuple(round(x,3) for x in item['bbox_pt']));key=(region,needle)
                # Each occurrence is consumed once within the same actual region. Separate
                # chart labels are not assumed to follow PDF reading order.
                occurrence=consumed.get(key,0);positions=[m.start() for m in re.finditer(re.escape(needle),text)]
                if len(positions)<=occurrence:missing.append({**item,'actual_region_text':actual})
                else:consumed[key]=occurrence+1
            slides.append({'slide':i+1,'expected_text_regions':len(expected),'missing_text':missing,'pdf_page_size_pt':[page.rect.width,page.rect.height]})
    return {'pptx_sha256':sha(pptx),'pdf_sha256':sha(pdf),'page_count_matches':count_matches,'text_coverage_pass':count_matches and not any(s['missing_text'] for s in slides),'slides':slides,'manual_visual_review':manual,
      'limits':['Compare text within its actual slide/table region; matching a number elsewhere does not satisfy that region.',
                'Use a genuine Office renderer on this exact PPTX before this audit. This checker does not itself establish that the supplied PDF was produced from the PPTX.',
                'Font outlines, OCR-only figures, vector scientific drawings and chart geometry require visual review. Missing extracted text is a diagnostic, not proof of visual loss.']}

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='command',required=True)
    q=sp.add_parser('evidence');q.add_argument('--plan',required=True);q.add_argument('--source-root',action='append',required=True);q.add_argument('--out',required=True)
    q=sp.add_parser('render-audit');q.add_argument('--pptx',required=True);q.add_argument('--pdf',required=True);q.add_argument('--out',required=True)
    a=p.parse_args();result=verify_evidence(load(a.plan),a.source_root) if a.command=='evidence' else audit_rendered_text(a.pptx,a.pdf);save(a.out,result)
    print(json.dumps({'structural_pass':result.get('structural_pass'),'text_coverage_pass':result.get('text_coverage_pass'),'out':a.out},ensure_ascii=False))
if __name__=='__main__':main()
