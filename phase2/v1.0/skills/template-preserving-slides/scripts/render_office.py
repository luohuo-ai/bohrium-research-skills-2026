#!/usr/bin/env python3
"""Render an actual PPTX with installed Microsoft PowerPoint; preserve other open decks."""
import argparse,importlib.util,json,os,sys
from pathlib import Path

def powerpoint(source,output):
    spec=importlib.util.find_spec('win32com')
    if spec is None:raise RuntimeError('Installed PowerPoint requires declared pywin32 package for this Windows renderer')
    # pip --target does not process pywin32's .pth; resolve its declared binary paths locally.
    root=Path(spec.origin).parent.parent
    for name in ['win32','win32/lib']:
        directory=root/name
        if directory.exists():sys.path.insert(0,str(directory))
    dll_handle=os.add_dll_directory(str(root/'pywin32_system32')) if (root/'pywin32_system32').exists() else None
    import pythoncom
    from win32com.client.dynamic import Dispatch
    source=Path(source).resolve();output=Path(output).resolve()
    if source.suffix.lower()!='.pptx' or output.suffix.lower()!='.pdf':raise ValueError('PPTX input and PDF output required')
    if source==output:raise ValueError('Output must differ from source')
    output.parent.mkdir(parents=True,exist_ok=True);pythoncom.CoInitialize();app=None;deck=None;count=0;alerts=None
    try:
        app=Dispatch(pythoncom.CoCreateInstance('PowerPoint.Application',None,pythoncom.CLSCTX_LOCAL_SERVER,pythoncom.IID_IDispatch));count=int(app.Presentations.Count);alerts=app.DisplayAlerts;app.DisplayAlerts=1
        version=str(app.Version);deck=app.Presentations.Open(str(source),True,False,False);pages=int(deck.Slides.Count)
        deck.SaveAs(str(output),32)
        if not output.is_file() or not output.stat().st_size:raise RuntimeError('PowerPoint did not produce an actual PDF')
        return {'renderer':'Microsoft PowerPoint COM','version':version,'slides':pages,'source':str(source),'pdf':str(output),'bytes':output.stat().st_size}
    finally:
        if deck is not None:deck.Close()
        if app is not None:
            if alerts is not None:app.DisplayAlerts=alerts
            if count==0 and app.Presentations.Count==0:app.Quit()
        deck=None;app=None;pythoncom.CoUninitialize()
        if dll_handle is not None:dll_handle.close()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True);p.add_argument('--output',required=True);a=p.parse_args();print(json.dumps(powerpoint(a.input,a.output),ensure_ascii=False))
if __name__=='__main__':main()
