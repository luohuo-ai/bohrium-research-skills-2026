#!/usr/bin/env python3
"""export_artwork.py requirements.json figure.py output_dir -- actual file measurements."""
import contextlib,importlib.util,io,json,math,os,re,shutil,subprocess,sys,warnings
from pathlib import Path
from runtime_tools import load,save,sha,file_info

def _gs(args):
    exe=shutil.which('gs') or shutil.which('gswin64c') or shutil.which('gswin32c')
    if exe:cmd=[exe,*args]
    elif os.name=='nt' and os.environ.get('P2_GS_WSL'):
        def posix(v):
            def cv(s):return '/mnt/'+s[0].lower()+'/'+s[3:].replace('\\','/') if re.match(r'^[A-Za-z]:[\\/]',s) else s
            return '-sOutputFile='+cv(v.split('=',1)[1]) if v.startswith('-sOutputFile=') else cv(v)
        cmd=['wsl','-d',os.environ['P2_GS_WSL'],'--','gs',*[posix(v) for v in args]]
    else:raise RuntimeError('Ghostscript is required for this EPS/CMYK conversion or rendering')
    p=subprocess.run(cmd,capture_output=True,timeout=90)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf-8',errors='replace')[-2500:])
    return {'command':cmd,'returncode':p.returncode,'stdout':p.stdout.decode('utf-8',errors='replace')[-2000:]}

def _size_mm(cfg):
    size=cfg.get('size_mm',{})
    w=cfg.get('width_mm',size.get('width'));h=cfg.get('height_mm',size.get('height'))
    if w is None and 'width_cm' in cfg:w=float(cfg['width_cm'])*10
    if h is None and 'height_cm' in cfg:h=float(cfg['height_cm'])*10
    if w is None or h is None:raise ValueError('Explicit width_mm and height_mm (or size_mm/width_cm) required; adapt actual case without guessing')
    if min(float(w),float(h))<=0:raise ValueError('Physical dimensions must be positive')
    return float(w),float(h)

def normalize_requirements(cfg):
    """Accept common explicit physical-unit spellings; reject conflicting declarations."""
    cfg=dict(cfg);adaptations=[]
    def set_value(key,value,origin):
        if key in cfg and cfg[key]!=value:raise ValueError('Conflicting requirements for '+key+' from '+origin)
        cfg[key]=value;adaptations.append({'from':origin,'to':key,'value':value})
    aliases={'resolution_dpi':'dpi','color_space':'color_mode','min_line_width_pt':'min_linewidth_pt','max_bytes':'max_file_size_bytes','font_embedding':'embed_fonts'}
    for source,target in aliases.items():
        if source in cfg:set_value(target,cfg[source],source)
    size=cfg.get('dimensions',cfg.get('size'))
    if isinstance(size,dict):
        unit=str(size.get('unit','mm')).lower();factor={'mm':1,'cm':10,'in':25.4,'inch':25.4,'inches':25.4}.get(unit)
        if factor is None:raise ValueError('Unknown physical size unit '+unit)
        for key in ['width','height']:
            if key in size:set_value(key+'_mm',float(size[key])*factor,'dimensions.'+key)
    if 'file_name' not in cfg:raise ValueError('Actual requirement file_name is missing; do not invent it')
    if 'format' not in cfg:cfg['format']=Path(cfg['file_name']).suffix.lstrip('.')
    cfg['format']=str(cfg['format']).strip().lower();cfg['format']={'tif':'tiff','image/tiff':'tiff','application/pdf':'pdf','application/postscript':'eps'}.get(cfg['format'],cfg['format'])
    color=str(cfg.get('color_mode','RGB')).strip().upper();cfg['color_mode']={'GRAY':'L','GREY':'L','GRAYSCALE':'L','GREYSCALE':'L'}.get(color,color)
    if isinstance(cfg.get('compression'),str):cfg['compression']=cfg['compression'].lower()
    cfg['_explicit_alias_adaptations']=adaptations
    return cfg

@contextlib.contextmanager
def figure_script_environment(script):
    """Provided figure code can import its supplied sibling modules/data by relative path."""
    old_cwd=Path.cwd();old_path=list(sys.path);parent=Path(script).resolve().parent
    try:
        sys.path.insert(0,str(parent));os.chdir(parent);yield
    finally:os.chdir(old_cwd);sys.path[:]=old_path

def pdf_properties(path):
    import fitz
    from pypdf import PdfReader
    from pypdf.generic import ContentStream
    with fitz.open(path) as doc:
        if not doc.is_pdf or doc.needs_pass or len(doc)!=1:raise ValueError('Figure PDF must contain one readable page')
        page=doc[0];fonts=[]
        for f in page.get_fonts(full=True):
            try:name,ext,typ,buffer=doc.extract_font(f[0]);embedded=bool(buffer)
            except Exception:embedded=None
            fonts.append({'xref':f[0],'type':f[2],'name':f[3],'embedded':embedded})
        drawings=page.get_drawings();widths=[float(d['width']) for d in drawings if d.get('color') is not None and d.get('width') is not None]
        props={'width_mm':page.rect.width/72*25.4,'height_mm':page.rect.height/72*25.4,'fonts':fonts,'drawings':len(drawings),'images':len(page.get_images()),'text_chars':len(page.get_text()),
          'minimum_stroke_width_pt':min(widths) if widths else None,'stroke_widths_pt':widths}
    reader=PdfReader(str(path));rgb_ops=0;cmyk_ops=0;spaces=[];seen=set()
    def scan(stream,resources):
        nonlocal rgb_ops,cmyk_ops
        if stream is not None:
            for operands,op in ContentStream(stream,reader).operations:
                if op in {b'rg',b'RG'}:rgb_ops+=1
                elif op in {b'k',b'K'}:cmyk_ops+=1
                elif op in {b'cs',b'CS'} and operands:spaces.append(str(operands[0]))
        for ref in resources.get('/XObject',{}).values():
            obj=ref.get_object();key=(getattr(ref,'idnum',None),id(obj))
            if key in seen:continue
            seen.add(key)
            if obj.get('/Subtype')=='/Image':spaces.append(str(obj.get('/ColorSpace')))
            elif obj.get('/Subtype')=='/Form':scan(obj,obj.get('/Resources',resources))
        for cs in resources.get('/ColorSpace',{}).values():spaces.append(str(cs.get_object() if hasattr(cs,'get_object') else cs))
    scan(reader.pages[0].get_contents(),reader.pages[0].get('/Resources',{}));props.update(rgb_operators=rgb_ops,cmyk_operators=cmyk_ops,color_spaces=spaces)
    return props

def export(cfg,script,outdir):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    cfg=normalize_requirements(cfg);script=Path(script).resolve()
    out=Path(outdir).resolve();out.mkdir(parents=True,exist_ok=True);w,h=_size_mm(cfg);dpi=int(cfg.get('dpi',300))
    if dpi<1 or dpi>2400:raise ValueError('DPI outside supported 1..2400 range; inspect actual requirement')
    name=cfg['file_name']
    if Path(name).name!=name:raise ValueError('file_name must be a filename, not an arbitrary path')
    target=out/name;fmt=str(cfg.get('format',target.suffix[1:])).lower();fmt='tiff' if fmt=='tif' else fmt
    if fmt not in {'tiff','pdf','eps'}:raise ValueError('Supported formats TIFF/PDF/EPS')
    color=str(cfg.get('color_mode',cfg.get('color_space','RGB'))).upper();color='L' if color in {'GRAY','GREY','GRAYSCALE'} else color
    if color not in {'RGB','CMYK','L','RGBA'}:raise ValueError('Unknown color mode '+color)
    module_name='provided_figure_'+sha(script)[:12]
    with figure_script_environment(script):
        module_spec=importlib.util.spec_from_file_location(module_name,script);module=importlib.util.module_from_spec(module_spec);sys.modules[module_name]=module;module_spec.loader.exec_module(module)
        fig=module.make_figure()
    if not isinstance(fig,matplotlib.figure.Figure):raise ValueError('make_figure() did not return a Figure')
    fig.set_size_inches(w/25.4,h/25.4,forward=True);fig.set_dpi(dpi)
    expected_font=cfg.get('font_family',cfg.get('font'));font_missing=[]
    if isinstance(expected_font,dict):expected_font=expected_font.get('family')
    for text in fig.findobj(matplotlib.text.Text):
        if expected_font:
            try:font_manager.findfont(font_manager.FontProperties(family=expected_font),fallback_to_default=False);text.set_fontfamily(expected_font)
            except ValueError:font_missing.append(expected_font)
        if cfg.get('min_font_size_pt') and text.get_text():text.set_fontsize(max(text.get_fontsize(),float(cfg['min_font_size_pt'])))
    min_line=cfg.get('min_linewidth_pt',cfg.get('min_line_width_pt'))
    if min_line is not None:
        for ax in fig.axes:ax.tick_params(which='both',width=float(min_line))
        for obj in fig.findobj():
            if hasattr(obj,'get_linewidth') and hasattr(obj,'set_linewidth'):
                try:lw=float(obj.get_linewidth());obj.set_linewidth(max(lw,float(min_line))) if lw>0 else None
                except (TypeError,ValueError):pass
    if cfg.get('auto_layout',False):fig.tight_layout(pad=float(cfg.get('layout_padding',1.0)))
    transparent=bool(cfg.get('transparent',False));logs=[]
    flattened=0
    if fmt=='eps' and not transparent:
        import numpy as np
        from matplotlib import colors as mcolors
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch
        from matplotlib.collections import Collection
        background=np.array(mcolors.to_rgb(cfg.get('background','white')))
        def opaque(value,alpha):
            rgba=mcolors.to_rgba(value);a=rgba[3] if alpha is None else alpha
            if rgba[3]==0:return value
            return tuple(np.array(rgba[:3])*a+background*(1-a))
        for artist in fig.findobj():
            alpha=artist.get_alpha() if hasattr(artist,'get_alpha') else None
            if isinstance(artist,Line2D):
                color=artist.get_color();effective=mcolors.to_rgba(color)[3] if alpha is None else alpha
                if effective<1:
                    artist.set_color(opaque(color,alpha));artist.set_alpha(1);flattened+=1
            elif isinstance(artist,Patch):
                face=artist.get_facecolor();edge=artist.get_edgecolor()
                if (alpha is not None and alpha<1) or (0<face[3]<1) or (0<edge[3]<1):
                    artist.set_facecolor(opaque(face,alpha));artist.set_edgecolor(opaque(edge,alpha));artist.set_alpha(None);flattened+=1
            elif isinstance(artist,Collection):
                changed=False
                for getter,setter in [(artist.get_facecolors,artist.set_facecolors),(artist.get_edgecolors,artist.set_edgecolors)]:
                    colors=getter()
                    if len(colors) and ((alpha is not None and alpha<1) or np.any((colors[:,3]>0)&(colors[:,3]<1))):setter([opaque(c,alpha) for c in colors]);changed=True
                if changed:artist.set_alpha(None);flattened+=1
    with matplotlib.rc_context({'pdf.fonttype':42,'ps.fonttype':42,'savefig.bbox':None}),warnings.catch_warnings(record=True) as ws:
        warnings.simplefilter('always');fig.canvas.draw();renderer=fig.canvas.get_renderer();canvas=fig.bbox
        omitted_ticks=set()
        for ax in fig.axes:
            for axis in [ax.xaxis,ax.yaxis]:
                drawn={id(t) for t in axis._update_ticks()} if axis.get_visible() else set()
                for tick in [*axis.majorTicks,*axis.minorTicks]:
                    if id(tick) not in drawn:omitted_ticks.update([id(tick.label1),id(tick.label2)])
        text_bboxes=[]
        for text in fig.findobj(matplotlib.text.Text):
            if text.get_visible() and text.get_text() and id(text) not in omitted_ticks and (text.axes is None or text.axes.get_visible()):
                box=text.get_window_extent(renderer);text_bboxes.append({'text':text.get_text(),'bbox_px':[float(v) for v in box.bounds],'inside_canvas':bool(box.x0>=-.5 and box.y0>=-.5 and box.x1<=canvas.x1+.5 and box.y1<=canvas.y1+.5)})
        if fmt=='tiff':
            # This rerenders vector artists at requested dimensions/DPI; existing raster content is not claimed to gain detail.
            buf=io.BytesIO();fig.savefig(buf,format='png',dpi=dpi,transparent=transparent,bbox_inches=None)
            im=Image.open(buf);im.load()
            if color!='RGBA' and im.mode=='RGBA':
                background=Image.new('RGBA',im.size,cfg.get('background','white'));background.alpha_composite(im);im=background.convert('RGB')
            im=im.convert(color)
            compression=cfg.get('compression','tiff_lzw');mapping={'lzw':'tiff_lzw','none':'raw','zip':'tiff_adobe_deflate','deflate':'tiff_adobe_deflate'};compression=mapping.get(str(compression).lower(),compression)
            im.save(target,format='TIFF',compression=compression,dpi=(dpi,dpi))
        else:
            fig.savefig(target,format=fmt,dpi=dpi,transparent=transparent,bbox_inches=None,facecolor=cfg.get('background','white'))
        warn=[str(x.message) for x in ws]
    artist_lines=[]
    for obj in fig.findobj():
        if hasattr(obj,'get_linewidth'):
            try:
                v=float(obj.get_linewidth())
                if v>0:artist_lines.append(v)
            except (TypeError,ValueError):pass
    plt.close(fig)
    if fmt in {'pdf','eps'} and color in {'CMYK','L'}:
        converted=out/(target.stem+'-converted'+target.suffix);device='pdfwrite' if fmt=='pdf' else 'eps2write'
        strategy='CMYK' if color=='CMYK' else 'Gray'
        logs.append(_gs(['-dSAFER','-dBATCH','-dNOPAUSE','-sDEVICE='+device,'-sColorConversionStrategy='+strategy,'-dProcessColorModel=/Device'+strategy,'-dEmbedAllFonts=true','-sOutputFile='+str(converted),str(target)]));converted.replace(target)
    actual=file_info(target);measure={'bytes':actual['bytes']};checks={}
    def check(key,required,measured,passed):checks[key]={'required':required,'measured':measured,'pass':passed}
    preview=out/(target.stem+'-preview.png')
    if fmt=='tiff':
        with Image.open(target) as im:
            im.load();actual_dpi=[float(v) for v in im.info.get('dpi',(None,None))];measure.update(pixel_size=list(im.size),dpi=actual_dpi,mode=im.mode,compression=im.info.get('compression'),width_mm=im.width/actual_dpi[0]*25.4,height_mm=im.height/actual_dpi[1]*25.4)
            im.convert('RGB').save(preview)
        check('color_mode',color,measure['mode'],measure['mode']==color);check('dpi',dpi,measure['dpi'],all(abs(x-dpi)<.1 for x in measure['dpi']))
        comp_req=cfg.get('compression','tiff_lzw');expected={'lzw':'tiff_lzw','none':'raw','zip':'tiff_adobe_deflate','deflate':'tiff_adobe_deflate'}.get(str(comp_req).lower(),comp_req)
        check('compression',comp_req,measure['compression'],measure['compression']==expected)
        if transparent:check('transparency',True,{'mode':measure['mode'],'alpha_channel':measure['mode']=='RGBA'},measure['mode']=='RGBA')
    elif fmt=='pdf':
        import fitz
        measure.update(pdf_properties(target))
        with fitz.open(target) as doc:doc[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(preview)
        if color=='CMYK':passed=measure['rgb_operators']==0 and not any('RGB' in str(x) for x in measure['color_spaces']);check('color_mode',color,{'rgb_operators':measure['rgb_operators'],'cmyk_operators':measure['cmyk_operators'],'color_spaces':measure['color_spaces']},passed)
        elif color=='L':check('color_mode',color,measure['color_spaces'],measure['rgb_operators']==0 and measure['cmyk_operators']==0 and not any('RGB' in str(x) or 'CMYK' in str(x) for x in measure['color_spaces']))
        else:check('color_mode',color,{'rgb_operators':measure['rgb_operators'],'cmyk_operators':measure['cmyk_operators'],'color_spaces':measure['color_spaces']},measure['cmyk_operators']==0 and not any('CMYK' in str(x) for x in measure['color_spaces']))
        embedded=all(f['embedded'] is True and f['type']!='Type3' for f in measure['fonts']) if measure['fonts'] else measure['text_chars']==0
        if cfg.get('embed_fonts',cfg.get('font_embedding',True)):check('font_embedding',True,measure['fonts'],embedded)
    else:
        content=target.read_bytes().decode('latin-1');match=re.search(r'%%HiResBoundingBox:\s*([\d.+-]+)\s+([\d.+-]+)\s+([\d.+-]+)\s+([\d.+-]+)',content) or re.search(r'%%BoundingBox:\s*([\d.+-]+)\s+([\d.+-]+)\s+([\d.+-]+)\s+([\d.+-]+)',content)
        if match:
            x0,y0,x1,y1=map(float,match.groups());measure.update(width_mm=(x1-x0)/72*25.4,height_mm=(y1-y0)/72*25.4)
        normalized=out/(target.stem+'-inspection.pdf')
        try:
            logs.append(_gs(['-dSAFER','-dBATCH','-dNOPAUSE','-dEPSCrop','-sDEVICE=pdfwrite','-sOutputFile='+str(normalized),str(target)]));props=pdf_properties(normalized);measure['eps_rendered_pdf']=props
            import fitz
            with fitz.open(normalized) as doc:doc[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(preview)
            if 'width_mm' not in measure:measure.update(width_mm=props['width_mm'],height_mm=props['height_mm'])
            check('readable_and_rendered',True,True,True)
        except RuntimeError as exc:check('readable_and_rendered',True,str(exc),None)
        # Check actual EPS font resources as well as fonts obtained by interpreting this EPS.
        # Matplotlib emits sfnts Type42 resources; Ghostscript eps2write embeds PDF FontFile streams.
        props=measure.get('eps_rendered_pdf',{})
        if props:
            spaces=props.get('color_spaces',[]);rgb=props.get('rgb_operators',0);cmyk=props.get('cmyk_operators',0)
            passed=(rgb==0 and not any('RGB' in str(x) for x in spaces)) if color=='CMYK' else (rgb==0 and cmyk==0 and not any('RGB' in str(x) or 'CMYK' in str(x) for x in spaces)) if color=='L' else (cmyk==0 and not any('CMYK' in str(x) for x in spaces))
            check('interpreted_color_mode',color,{'rgb_operators':rgb,'cmyk_operators':cmyk,'color_spaces':spaces,'method':'Interpret actual EPS with Ghostscript then inspect resulting PDF drawing color operations'},passed)
            if cfg.get('embed_fonts',cfg.get('font_embedding',True)):
                resources=bool(re.search(r'/sfnts\s*\[',content)) or bool(re.search(r'%%BeginResource:\s*file\s*\(PDF FontFile',content))
                needed=bool(re.search(r'^%%DocumentNeededResources:.*font',content,re.M))
                all_embedded=all(f.get('embedded') is True and f.get('type')!='Type3' for f in props.get('fonts',[]))
                passed=(resources and not needed and all_embedded) if props.get('fonts') else props.get('text_chars')==0
                check('eps_font_embedding',True,{'embedded_font_resources_present':resources,'external_font_resource_declared':needed,'interpreted_fonts':props.get('fonts')},passed)
        if transparent:check('transparency',True,'EPS does not preserve native alpha transparency',False)
    for key,required in [('width_mm',w),('height_mm',h)]:
        value=measure.get(key);tol=max(.1,25.4/dpi if fmt=='tiff' else .1);check(key,required,value,value is not None and abs(value-required)<=tol)
    maxbytes=cfg.get('max_file_size_bytes',cfg.get('max_bytes'))
    if maxbytes is None and cfg.get('max_file_size_mb') is not None:maxbytes=float(cfg['max_file_size_mb'])*1024*1024
    if maxbytes is not None:check('file_size_bytes',maxbytes,actual['bytes'],actual['bytes']<=maxbytes)
    glyphs=[x for x in warn if 'Glyph' in x and 'missing' in x];check('font_glyphs',{'no_missing_glyphs':True,'family':expected_font},{'missing_fonts':font_missing,'glyph_warnings':glyphs},not glyphs and not font_missing)
    check('text_within_canvas',True,text_bboxes,all(x['inside_canvas'] for x in text_bboxes))
    if min_line is not None:
        measured=measure.get('minimum_stroke_width_pt') if fmt=='pdf' else measure.get('eps_rendered_pdf',{}).get('minimum_stroke_width_pt') if fmt=='eps' else None
        check('minimum_linewidth_pt',min_line,{'source_artist_min':min(artist_lines) if artist_lines else None,'actual_file_min':measured,'method':'Stroke geometry parsed from actual PDF or interpreted EPS; raster linewidth needs pixel/geometry-specific inspection'},measured>=float(min_line)-.01 if measured is not None else None)
    if cfg.get('preserve_vector') and fmt in {'pdf','eps'}:
        props=measure if fmt=='pdf' else measure.get('eps_rendered_pdf',{});check('vector_objects_present',True,{'drawings':props.get('drawings'),'images':props.get('images')},props.get('drawings',0)>0)
    check('actual_preview_available',True,str(preview) if preview.exists() else None,preview.exists())
    report={'file_name':name,'source_script_sha256':sha(script),'normalized_requirements':cfg,'measurements':measure,'checks':checks,'all_pass':all(x['pass'] is True for x in checks.values()),'warnings':warn,'conversion_logs':logs,'eps_alpha_artists_flattened_to_background':flattened,
      'limitations':['Canvas text geometry is an export-time check, not a proof of no label-to-label overlap. Inspect actual preview.',
                     'Raster inputs are not claimed to gain native image detail. Source artist linewidth does not certify final vector stream linewidth.',
                     'Unknown checks remain pass=null and all_pass=false; no claimed external software compatibility without execution.']}
    save(out/'preflight.json',report);return report

def main():
    if len(sys.argv)!=4:raise SystemExit('Usage: export_artwork.py requirements.json figure.py output_dir')
    cfg=load(sys.argv[1])
    try:report=export(cfg,sys.argv[2],sys.argv[3])
    except Exception as exc:
        save(Path(sys.argv[3])/'preflight.json',{'file_name':cfg.get('file_name'),'all_pass':False,'status':'failed','checks':{'execution':{'required':'successful actual export and file measurement','measured':str(exc),'pass':False}},'exception_type':type(exc).__name__})
        raise
    print(json.dumps({'file_name':report['file_name'],'all_pass':report['all_pass']},ensure_ascii=False))
if __name__=='__main__':main()
