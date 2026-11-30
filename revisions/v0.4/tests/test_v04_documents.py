import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'authoring'))
sys.path.append(str(ROOT/'skills/academic-polish/scripts'))
import pdf_tools as pdf
import tex_tools as tex
import research_tools as research
from unittest.mock import patch
from types import SimpleNamespace

class DocumentUpgradeTests(unittest.TestCase):
    def test_three_columns_and_full_width_title(self):
        lines=[{'text':'Title','bbox':[20,0,580,12]}]
        for y in [30,50,70,90]:
            for col,x in enumerate([30,220,410]):lines.append({'text':f'{col}-{y}','bbox':[x,y,x+150,y+10]})
        ordered,meta=pdf.order_regions(lines,600)
        self.assertEqual(ordered[0]['text'],'Title');self.assertEqual([x['text'] for x in ordered[1:5]],['0-30','0-50','0-70','0-90']);self.assertEqual(meta['columns'],3)
    def test_repeated_margin_candidate_is_preserved_in_raw(self):
        pages=[{'page':i,'width':600,'height':800,'segments':[{'id':f'h{i}','text':'Journal Header','bbox':[20,10,200,20]},{'id':f'b{i}','text':'Body results','bbox':[20,200,500,220]}]} for i in [1,2]]
        r=pdf.classify_margins(pages)
        self.assertEqual(len(r['margin_candidates']),2);self.assertEqual(len(r['raw_segments']),4);self.assertEqual(len(r['body_segments']),2)
    def test_real_pdf_columns_and_scan_status(self):
        try:from reportlab.pdfgen import canvas;import pdfplumber
        except ImportError:self.skipTest('PDF development dependencies absent')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'source.pdf';c=canvas.Canvas(str(p),pagesize=(600,800));c.setFont('Helvetica',9)
            for i in range(5):
                for col,x in enumerate([30,220,410]):c.drawString(x,720-i*18,f'Column {col} row {i} sample sentence')
            c.showPage();c.showPage();c.save()
            r=pdf.extract_pdf(p)
            self.assertTrue(r['segments']);self.assertTrue(any('OCR' in x for x in r['limitations']));self.assertEqual(r['status'],'partial')
            actual=research.extract_document(p)
            self.assertEqual(actual['pages'][0]['reading_order']['columns'],3)
            chosen=actual['segments'][0]
            checked=research.check_evidence([actual],[{'source_id':actual['source_id'],'source_sha256':actual['sha256'],'segment_id':chosen['id'],'quote':chosen['text']}])
            self.assertTrue(checked['valid'],checked)
    def test_tex_manual_bibitem_and_root_relative_include(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'chapters').mkdir();(p/'parts').mkdir()
            (p/'main.tex').write_text(r'\input{chapters/method}\begin{thebibliography}{9}\bibitem{a} A\end{thebibliography}')
            (p/'chapters/method.tex').write_text(r'\input{parts/extra}\cite{a}')
            (p/'parts/extra.tex').write_text('Extra')
            r=tex.audit_project(p)
            self.assertFalse(r['missing_includes']);self.assertFalse(r['unmatched_bib_keys'])
    def test_tex_missing_engine_never_claims_existing_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text('source');(p/'main.pdf').write_bytes(b'old')
            r=tex.build_project(p,'main.tex',p/'out',engine='unavailable-compiler-for-test')
            self.assertNotIn('pdf',r);self.assertIn(r['status'],['missing_tool','unsupported_engine'])
    def test_tex_bibliography_runs_and_resolved_warnings_do_not_remain_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\cite{a}\bibliography{refs}');(p/'refs.bib').write_text('@article{a,title={A}}')
            calls=[]
            def tool(command,**kwargs):
                calls.append(command)
                if Path(command[0]).name=='pdflatex':
                    out=Path(next(x.split('=',1)[1] for x in command if x.startswith('-output-directory=')))
                    (out/'main.aux').write_text(r'\bibdata{refs}');(out/'main.pdf').write_bytes(b'%PDF-synthetic-orchestration-only')
                    return SimpleNamespace(returncode=0,stdout='LaTeX Warning: Citation a undefined' if len(calls)==1 else 'Converged',stderr='')
                return SimpleNamespace(returncode=0,stdout='Bibliography processed',stderr='')
            with patch.object(tex.shutil,'which',side_effect=lambda name:'/test-tools/'+name),patch.object(tex.subprocess,'run',side_effect=tool):r=tex.build_project(p,'main.tex',p/'out',engine='pdflatex')
            self.assertTrue(any(Path(c[0]).name=='bibtex' for c in calls));self.assertEqual(r['status'],'success');self.assertEqual(r['warnings'],[])
if __name__=='__main__':unittest.main()
