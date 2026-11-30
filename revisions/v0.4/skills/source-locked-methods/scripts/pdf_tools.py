#!/usr/bin/env python3
"""Actual PDF geometry, up-to-three-column ordering, margin ledgers and optional real OCR."""
import argparse,collections,csv,hashlib,io,json,math,re,shutil,statistics,subprocess
from pathlib import Path
def _lines(words):
    rows=[]
    for word in sorted(words,key=lambda w:(w['top'],w['x0'])):
        row=next((r for r in rows[-3:] if abs(r[0]-word['top'])<=3),None)
        if row is None:row=[word['top'],[]];rows.append(row)
        row[1].append(word)
    lines=[]
    for y,items in rows:
        groups=[];current=[]
        for word in sorted(items,key=lambda w:w['x0']):
            if current and word['x0']-current[-1]['x1']>22:groups.append(current);current=[]
            current.append(word)
        if current:groups.append(current)
        for group in groups:lines.append({'text':' '.join(w['text'] for w in group),'bbox':[min(w['x0'] for w in group),min(w['top'] for w in group),max(w['x1'] for w in group),max(w['bottom'] for w in group)]})
    return lines
def order_regions(lines,page_width):
    sorted_lines=sorted(lines,key=lambda l:(l['bbox'][1],l['bbox'][0]));rows=[]
    for line in sorted_lines:
        row=next((r for r in rows[-3:] if abs(r[0]-line['bbox'][1])<=3),None)
        if row is None:row=[line['bbox'][1],[]];rows.append(row)
        row[1].append(line)
    gaps=[]
    for y,row in rows:
        row=sorted(row,key=lambda l:l['bbox'][0])
        for a,b in zip(row,row[1:]):
            gap=b['bbox'][0]-a['bbox'][2];cut=(b['bbox'][0]+a['bbox'][2])/2
            if gap>22 and .18*page_width<cut<.82*page_width:gaps.append((cut,y))
    clusters=[]
    for cut,y in sorted(gaps):
        cluster=next((g for g in clusters if abs(statistics.median(x[0] for x in g)-cut)<page_width*.06),None)
        if cluster is None:cluster=[];clusters.append(cluster)
        cluster.append((cut,y))
    supported=[g for g in clusters if len({round(y/4) for _,y in g})>=3]
    cuts=sorted(statistics.median(x[0] for x in g) for g in sorted(supported,key=len,reverse=True)[:2])
    if not cuts:return sorted_lines,{'columns':1,'cuts':[],'method':'top_to_bottom; repeated gutter evidence insufficient','review_required':True}
    full=sorted([l for l in lines if any(l['bbox'][0]<c-5 and l['bbox'][2]>c+5 for c in cuts)],key=lambda l:l['bbox'][1]);remaining=[l for l in lines if l not in full];ordered=[]
    for divider in full+[None]:
        bottom=divider['bbox'][1] if divider else float('inf');band=[l for l in remaining if l['bbox'][1]<bottom]
        for column in range(len(cuts)+1):
            ordered.extend(sorted([l for l in band if sum((l['bbox'][0]+l['bbox'][2])/2>=c for c in cuts)==column],key=lambda l:(l['bbox'][1],l['bbox'][0])))
        remaining=[l for l in remaining if l not in band]
        if divider:ordered.append(divider)
    return ordered,{'columns':len(cuts)+1,'cuts':cuts,'method':'repeated_same_row_gutters_and_spanning_dividers','review_required':True}
def classify_margins(pages):
    candidates=collections.defaultdict(set);items=[];raw=[]
    for page in pages:
        for line in page['segments']:
            raw.append(line);bbox=line.get('bbox')
            if not bbox:continue
            side='top' if bbox[3]<=page['height']*.08 else 'bottom' if bbox[1]>=page['height']*.92 else None
            if side:
                normalized=re.sub(r'\d+','#',re.sub(r'\s+',' ',line['text'].casefold())).strip()
                key=(side,normalized);candidates[key].add(page['page']);items.append((key,line))
    threshold=max(2,math.ceil(.6*len(pages)));margin=[];ids=set()
    for key,line in items:
        if len(candidates[key])>=threshold:margin.append({**line,'reason':'repeated '+key[0]+' margin on '+str(len(candidates[key]))+' pages; removal requires visual confirmation'});ids.add(line['id'])
    return {'raw_segments':raw,'body_segments':[s for s in raw if s['id'] not in ids],'margin_candidates':margin,'scope':'Derived body view only; all original margin text retained for inspection. Repeated scientific headings can be false positives.'}
def render_page(path,page_number,output):
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    try:
        import pypdfium2
        with pypdfium2.PdfDocument(str(path)) as doc:
            page=doc[page_number-1];bitmap=page.render(scale=2);im=bitmap.to_pil();im.save(output);im.close();bitmap.close();page.close()
        return {'status':'rendered','path':str(output),'scale':2}
    except ImportError:
        exe=shutil.which('pdftoppm')
        if not exe:return {'status':'missing_tool','reason':'pypdfium2 or pdftoppm needed for actual page rasterization'}
        prefix=output.with_suffix('');p=subprocess.run([exe,'-f',str(page_number),'-singlefile','-r','144','-png',str(path),str(prefix)],capture_output=True,text=True,timeout=45)
        return {'status':'rendered' if p.returncode==0 and output.is_file() else 'failed','path':str(output),'scale':2,'exit_code':p.returncode,'log':p.stderr}
def _ocr(path,page_number,out,language='eng'):
    exe=shutil.which('tesseract')
    if not exe:return {'status':'missing_tool','reason':'No tesseract executable; page still requires real OCR','words':[]}
    rendered=render_page(path,page_number,Path(out)/f'ocr-page-{page_number}.png')
    if rendered['status']!='rendered':return {**rendered,'words':[]}
    command=[exe,rendered['path'],'stdout','-l',language,'tsv'];p=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60)
    words=[]
    if p.returncode==0:
        for row in csv.DictReader(io.StringIO(p.stdout),delimiter='\t'):
            if not (row.get('text') or '').strip():continue
            x,y,w,h=(float(row[k])/2 for k in ['left','top','width','height']);words.append({'text':row['text'],'x0':x,'x1':x+w,'top':y,'bottom':y+h,'confidence':row.get('conf')})
    return {'status':'recognized' if words else 'failed','command':command,'exit_code':p.returncode,'log':p.stderr,'words':words,'render':rendered}
def extract_pdf(path,output_dir=None,max_pages=None,ocr=False,language='eng',render=False,page_numbers=None):
    import pdfplumber
    path=Path(path);sha=hashlib.sha256(path.read_bytes()).hexdigest();source_id=path.stem+':'+sha[:12];pages=[];tables=[];limits=[];ocr_runs=[];previews=[]
    if max_pages is not None and max_pages<1:raise ValueError('max_pages must be positive')
    if not re.fullmatch(r'[A-Za-z0-9_+-]{1,100}',language):raise ValueError('Use an installed OCR language tag, optionally joined by +')
    selected=set(page_numbers) if page_numbers is not None else None
    with pdfplumber.open(path) as pdf:
        total=len(pdf.pages)
        if selected is not None:
            if not selected or any(not isinstance(p,int) or p<1 or p>total for p in selected):raise ValueError('Explicit pages must be actual 1-based PDF page numbers')
            if len(selected)<total:limits.append('Only explicitly selected pages were extracted: '+','.join(map(str,sorted(selected))))
        for n,page in enumerate(pdf.pages,1):
            if selected is not None and n not in selected:continue
            if max_pages and n>max_pages:limits.append(f'Pages {n}..{total} were not extracted due to explicit max_pages');break
            words=page.extract_words(keep_blank_chars=False,use_text_flow=False)
            native_words=words
            body_words=[w for w in words if w['top']>page.height*.08 and w['bottom']<page.height*.92]
            image_area=sum(max(0,im.get('x1',0)-im.get('x0',0))*max(0,im.get('bottom',0)-im.get('top',0)) for im in page.images)
            image_dominant=image_area>=page.width*page.height*.5 and len(body_words)<10
            needs_ocr=not words or image_dominant
            if needs_ocr:
                if ocr and output_dir:
                    try:run=_ocr(path,n,output_dir,language)
                    except subprocess.TimeoutExpired:run={'status':'timeout','words':[],'reason':'Actual OCR exceeded bounded per-page runtime'}
                    recognized=run.get('words',[]);words=recognized or native_words;ocr_runs.append({'page':n,**{k:v for k,v in run.items() if k!='words'}})
                    if not recognized:limits.append(f'Page {n}: body text still needs OCR or image inspection; actual OCR unsuccessful/unavailable')
                else:limits.append(f'Page {n}: no usable body text layer or image-dominant sparse text; OCR required')
            ordered,method=order_regions(_lines(words),page.width)
            segments=[{'id':f'{source_id}:p{n:04d}:s{i+1:05d}','page':n,**line} for i,line in enumerate(ordered)]
            pages.append({'page':n,'width':page.width,'height':page.height,'segments':segments,'reading_order':method,'body_text_coverage':{'native_body_words':len(body_words),'image_dominant':image_dominant,'needs_ocr':needs_ocr}})
            try:
                for i,t in enumerate(page.find_tables()):tables.append({'id':f'{source_id}:p{n}:table{i+1}','page':n,'bbox':list(t.bbox),'cells':t.extract(),'review_required':'Check merged cells, table headers, units and continuation against the rendered page'})
            except Exception as e:limits.append(f'Page {n}: table parser failed: {type(e).__name__}: {e}')
            if render and output_dir:
                result=render_page(path,n,Path(output_dir)/'previews'/f'page-{n}.png');previews.append({'page':n,**result})
                if result['status']!='rendered':limits.append(f'Page {n}: actual preview not rendered')
    classified=classify_margins(pages)
    continuations=[]
    for a,b in zip(tables,tables[1:]):
        if b['page']==a['page']+1 and a['cells'] and b['cells'] and a['cells'][0]==b['cells'][0]:continuations.append({'tables':[a['id'],b['id']],'status':'candidate_only','reason':'Adjacent pages and identical first rows; verify geometry and semantics before merging'})
    return {'source_id':source_id,'sha256':sha,'path':str(path),'status':'partial' if limits else 'success','parser':'pdfplumber-v04','extraction_options':{'ocr':bool(ocr),'language':language,'max_pages':max_pages,'pages':sorted(selected) if selected is not None else None},'segments':classified['raw_segments'],'body_segments':classified['body_segments'],'margin_candidates':classified['margin_candidates'],'pages':pages,'tables':tables,'table_continuation_candidates':continuations,'ocr_runs':ocr_runs,'previews':previews,'limitations':limits,'review_required':['Column ordering, margin classification, table continuation and OCR remain heuristic; check real page images.','Formula superscripts, Greek glyphs and figure content are not scientifically interpreted.']}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True);p.add_argument('--out',required=True);p.add_argument('--max-pages',type=int);p.add_argument('--pages',help='Explicit comma-separated 1-based pages for bounded verification');p.add_argument('--ocr',action='store_true');p.add_argument('--ocr-language',default='eng');p.add_argument('--render',action='store_true');a=p.parse_args()
    target=Path(a.out);target.parent.mkdir(parents=True,exist_ok=True);r=extract_pdf(a.input,target.parent,a.max_pages,a.ocr,a.ocr_language,a.render,[int(x) for x in a.pages.split(',')] if a.pages else None);target.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'report':a.out,'status':r['status'],'pages':len(r['pages']),'limitations':r['limitations']},ensure_ascii=False))
if __name__=='__main__':main()
