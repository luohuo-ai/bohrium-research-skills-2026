#!/usr/bin/env python3
"""Extract actual supplied source text and exact PDF regions with provenance."""
import argparse
from pathlib import Path
from runtime_tools import save,sha

def extract(path):
    path=Path(path);segments=[];limits=[]
    if path.suffix.lower()=='.pdf':
        import fitz
        with fitz.open(path) as doc:
            if doc.needs_pass:raise ValueError('Encrypted source requires an authorized readable copy')
            for number,page in enumerate(doc,1):
                blocks=page.get_text('blocks',sort=True)
                for i,b in enumerate(blocks):
                    if len(b)>6 and b[6]!=0:continue
                    if str(b[4]).strip():segments.append({'id':f'p{number}-b{i}','page':number,'bbox_pt':list(b[:4]),'text':b[4]})
                if not any(x['page']==number for x in segments):limits.append('Page '+str(number)+': no extractable text; use case-provided OCR and visually verify symbols')
    else:
        text=path.read_text(encoding='utf-8-sig')
        segments=[{'id':f'line-{n}','line':n,'text':line} for n,line in enumerate(text.splitlines(),1) if line.strip()]
    return {'source_path':str(path),'sha256':sha(path),'segments':segments,'limits':limits+['Reading order, formulas, tables and claim meaning require checking against original visible source.']}

def crop(path,page,bbox,out,dpi=240):
    import fitz
    with fitz.open(path) as doc:
        if not 1<=page<=len(doc):raise ValueError('Source page out of range')
        obj=doc[page-1];rect=fitz.Rect(bbox)
        if rect.is_empty or not obj.rect.contains(rect):raise ValueError('Crop outside source page')
        obj.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=rect,alpha=False).save(out)
    return {'source':str(path),'source_sha256':sha(path),'page':page,'bbox_pt':list(bbox),'dpi':dpi,'output':str(out),'output_sha256':sha(out),'kind':'Actual source crop; not a recreated experiment or native editable chart'}

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='command',required=True)
    q=sp.add_parser('extract');q.add_argument('--input',required=True);q.add_argument('--out',required=True)
    q=sp.add_parser('crop');q.add_argument('--input',required=True);q.add_argument('--page',type=int,required=True);q.add_argument('--bbox',type=float,nargs=4,required=True);q.add_argument('--out',required=True);q.add_argument('--dpi',type=int,default=240)
    a=p.parse_args();Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    if a.command=='extract':save(a.out,extract(a.input))
    else:save(Path(a.out).with_suffix('.source.json'),crop(a.input,a.page,a.bbox,a.out,a.dpi))
if __name__=='__main__':main()
