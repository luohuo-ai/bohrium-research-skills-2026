"""Behavior checks on actual PDFs; compiler subprocesses are explicitly simulated."""
import json,sys,tempfile,unittest,subprocess,io,importlib.util
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'authoring'));sys.path.append(str(ROOT/'shared'))
import pdf_tools as pdf
import tex_tools as tex
import research_tools as research

@unittest.skipUnless(importlib.util.find_spec('fitz') is not None,'Optional actual-PDF fixture dependency PyMuPDF is absent')
class PdfRuntimeTests(unittest.TestCase):
    def make_pdf(self,folder):
        import fitz
        p=Path(folder)/'source.pdf'
        with fitz.open() as doc:
            page=doc.new_page(width=600,height=800)
            page.insert_text((30,50),'Scientific source',fontsize=15)
            for n in range(5):
                page.insert_text((30,100+n*20),f'Left row {n} evidence.',fontsize=10)
                page.insert_text((330,100+n*20),f'Right row {n} evidence.',fontsize=10)
            page.insert_text((30,250),'x',fontsize=12)
            page.insert_text((37,245),'2',fontsize=6)
            doc.save(p)
        return p
    def test_actual_fitz_fallback_without_pdfplumber(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=self.make_pdf(tmp)
            with patch.dict(sys.modules,{'pdfplumber':None}):
                r=pdf.extract_pdf(source)
            self.assertTrue(r['segments']);self.assertIn('Left row 4',' '.join(s['text'] for s in r['segments']))
            self.assertEqual(r['pages'][0]['reading_order']['columns'],2)
            chosen=r['segments'][0]
            with patch.dict(sys.modules,{'pdfplumber':None}):
                checked=research.check_evidence([r],[{'source_id':r['source_id'],'source_sha256':r['sha256'],'segment_id':chosen['id'],'quote':chosen['text']}])
            self.assertTrue(checked['valid'],checked)
    def test_missing_all_geometry_parsers_is_a_diagnostic_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=self.make_pdf(tmp)
            with patch.dict(sys.modules,{'pdfplumber':None,'fitz':None}):
                r=pdf.extract_pdf(source)
            self.assertEqual(r['status'],'missing_tool');self.assertFalse(r['segments'])
            self.assertTrue(r['limitations'])
    def test_actual_character_geometry_retains_superscript(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=self.make_pdf(tmp);r=pdf.extract_pdf(source,characters=True)
            chars=r['pages'][0].get('characters',[])
            self.assertTrue(chars,'Formula inspection needs real glyph geometry, not guessed LaTeX')
            self.assertTrue(any(c['text']=='2' and c['size']<8 for c in chars))
            self.assertTrue(all(len(c['bbox'])==4 for c in chars))
    def test_render_uses_actual_fitz_when_other_renderers_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=self.make_pdf(tmp);out=Path(tmp)/'page.png'
            with patch.dict(sys.modules,{'pypdfium2':None}),patch.object(pdf.shutil,'which',return_value=None):
                r=pdf.render_page(source,1,out)
            self.assertEqual(r['status'],'rendered');self.assertTrue(out.read_bytes().startswith(b'\x89PNG'))
    def test_text_only_pypdf_fallback_remains_available(self):
        if importlib.util.find_spec('pypdf') is None:self.skipTest('Optional reduced-fidelity pypdf parser absent')
        with tempfile.TemporaryDirectory() as tmp:
            source=self.make_pdf(tmp)
            with patch.dict(sys.modules,{'pdfplumber':None,'fitz':None}):r=research.extract_document(source)
            self.assertTrue(r['segments'],r);self.assertEqual(r['parser'],'pypdf')
    def test_rotated_pdf_anchors_match_actual_preview(self):
        import fitz
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'rotated.pdf'
            with fitz.open() as d:
                page=d.new_page(width=600,height=800);page.insert_text((50,100),'Rotated evidence',fontsize=12);page.set_rotation(90);d.save(p)
            with patch.dict(sys.modules,{'pdfplumber':None}):r=pdf.extract_pdf(p,characters=True)
            meta=r['pages'][0];self.assertEqual((meta['width'],meta['height']),(600,800))
            self.assertEqual(meta.get('rotation'),90);self.assertEqual(meta.get('display_size'),[800,600])
            box=r['segments'][0]['display_bbox'];target=Path(tmp)/'preview.png';pdf.render_page(p,1,target)
            with Image.open(target) as im:
                crop=im.convert('RGB').crop(tuple(int(x*2) for x in box))
                self.assertTrue(any(min(pixel)<128 for pixel in crop.getdata()),'Reported display anchor must enclose actual rendered text')
    def test_missing_parser_cli_returns_failure_with_saved_diagnostic(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=self.make_pdf(tmp);out=Path(tmp)/'report.json'
            with patch.dict(sys.modules,{'pdfplumber':None,'fitz':None}),patch.object(sys,'argv',['pdf_tools','--input',str(source),'--out',str(out)]),redirect_stdout(io.StringIO()):code=pdf.main()
            self.assertEqual(code,2);self.assertEqual(json.loads(out.read_text())['status'],'missing_tool')
    def test_rotated_ocr_anchor_is_not_transformed_twice(self):
        import fitz
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'scan.pdf'
            with fitz.open() as d:
                page=d.new_page(width=600,height=800);page.set_rotation(90);d.save(p)
            # Simulated recognizer coordinates refer to the actual displayed raster, not native PDF points.
            words=[{'text':'Scanned','x0':690,'x1':710,'top':50,'bottom':150}]
            with patch.dict(sys.modules,{'pdfplumber':None}),patch.object(pdf,'_ocr',return_value={'status':'recognized','words':words}):r=pdf.extract_pdf(p,tmp,ocr=True)
            self.assertEqual(r['segments'][0]['display_bbox'],[690,50,710,150])

class TexRuntimeTests(unittest.TestCase):
    def simulate(self,project,main='main.tex',engine=None,tool_names=None,error=False):
        calls=[]
        names=tool_names or {'latexmk','pdflatex','xelatex','lualatex','bibtex','biber'}
        def run(command,**kwargs):
            calls.append(command)
            if '--version' in command:return SimpleNamespace(returncode=0,stdout='simulated test compiler',stderr='')
            target=next((x.split('=',1)[1] for x in command if x.startswith(('-outdir=','-output-directory='))),None)
            if target:
                target=Path(target);target.mkdir(exist_ok=True)
                if not error:
                    (target/(Path(main).stem+'.pdf')).write_bytes(b'%PDF-simulated-command-test-only')
                    (target/(Path(main).stem+'.aux')).write_text('converged')
            return SimpleNamespace(returncode=1 if error else 0,stdout='./parts/body.tex:7: Undefined control sequence.\n! Emergency stop.' if error else 'Resolved',stderr='')
        with patch.object(tex.shutil,'which',side_effect=lambda n:'/simulated/'+n if n in names else None),patch.object(tex.subprocess,'run',side_effect=run):
            result=tex.build_project(project,main,Path(project)/'output',engine=engine)
        return result,calls
    def test_ctex_engine_detected_in_reachable_child(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\documentclass{article}\input{preamble}\begin{document}x\end{document}')
            (p/'preamble.tex').write_text(r'\usepackage{ctex}')
            r,calls=self.simulate(p)
            self.assertIn('-xelatex',calls[0]);self.assertEqual(r['status'],'success')
    def test_magic_lualatex_respected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text('% !TeX program = lualatex\n'+r'\documentclass{article}')
            r,calls=self.simulate(p)
            self.assertIn('-lualatex',calls[0])
    def test_missing_required_unicode_engine_not_silently_substituted(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\documentclass{ctexart}')
            r,calls=self.simulate(p,tool_names={'pdflatex'})
            self.assertEqual(r['status'],'missing_tool');self.assertFalse(calls)
    def test_explicit_pdflatex_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\documentclass{article}')
            r,calls=self.simulate(p,engine='pdflatex')
            self.assertEqual(Path(calls[0][0]).name,'pdflatex')
    def test_audit_selected_main_ignores_unrelated_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\ref{obsolete}')
            (p/'paper.tex').write_text(r'\documentclass{article}\label{good}\ref{good}')
            r=tex.audit_project(p,main='paper.tex')
            self.assertTrue(r['valid'],r);self.assertEqual(r['sources_scanned'],['paper.tex'])
    def test_compile_failure_has_actionable_error_and_retains_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\documentclass{article}')
            r,calls=self.simulate(p,error=True)
            errors=r.get('errors',[])
            self.assertTrue(errors);self.assertTrue(any('body.tex:7' in e for e in errors))
            self.assertTrue(Path(r['runs'][0]['log']).is_file());self.assertNotIn('pdf',r)
    def test_local_requirepackage_chain_selects_unicode_compiler(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\documentclass{article}\usepackage{localstyle}')
            (p/'localstyle.sty').write_text(r'\RequirePackage{localfont}')
            (p/'localfont.sty').write_text(r'\RequirePackage{fontspec}')
            r,calls=self.simulate(p)
            self.assertIn('-xelatex',calls[0])
    def test_local_loadclass_chain_selects_unicode_compiler(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\documentclass{localclass}')
            (p/'localclass.cls').write_text(r'\LoadClass{ctexart}')
            r,calls=self.simulate(p)
            self.assertIn('-xelatex',calls[0])
    def test_withoptions_style_and_class_dependencies_are_followed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\documentclass{localclass}\usepackage{localstyle}')
            (p/'localclass.cls').write_text(r'\LoadClassWithOptions{ctexart}')
            (p/'localstyle.sty').write_text(r'\RequirePackageWithOptions{localfont}')
            (p/'localfont.sty').write_text(r'\RequirePackageWithOptions{fontspec}')
            r,calls=self.simulate(p)
            self.assertIn('-xelatex',calls[0])
    def test_cli_audit_without_main_discovers_actual_document(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'paper.tex').write_text(r'\documentclass{article}\begin{document}x\end{document}')
            result=p/'audit.json'
            command=[sys.executable,'-B',str(ROOT/'authoring/tex_tools.py'),'audit','--project',str(p),'--out',str(result)]
            run=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertEqual(json.loads(result.read_text())['sources_scanned'],['paper.tex'])
    def test_include_auxiliary_directory_is_prepared(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'chapters').mkdir();(p/'main.tex').write_text(r'\documentclass{article}\include{chapters/method}')
            (p/'chapters/method.tex').write_text('Actual method')
            r,calls=self.simulate(p)
            self.assertTrue((Path(r['workspace'])/'products/chapters').is_dir(),'TeX include writes chapters/method.aux into this actual directory')

if __name__=='__main__':unittest.main()
