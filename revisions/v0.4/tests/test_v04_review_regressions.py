import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'authoring'));sys.path.append(str(ROOT/'shared'))
import editor_tools as editor
import evidence_tools as evidence
import knowledge_tools as knowledge
import pdf_tools as pdf
import tex_tools as tex
import research_tools as research
from unittest.mock import patch

class ReviewRegressionTests(unittest.TestCase):
    def test_expected_segment_order_is_enforced(self):
        pairs=[{'id':'b','before':'B','after':'B'},{'id':'a','before':'A','after':'A'}]
        self.assertFalse(editor.review_pairs(pairs,['a','b'])['valid'])
    def test_priority_comparison_must_resolve_to_actual_evidence(self):
        ev=[{'id':'e','source_id':'p','quote':'An observation','locator':'p1'}]
        r=evidence.claim_matrix([{'id':'c','text':'The first method ever.','evidence_ids':['e'],'comparison_ids':['ghost']}],ev)
        self.assertTrue(r['review_flags']);self.assertFalse(r['valid'])
    def test_literal_bibtex_concatenation_is_preserved(self):
        r=knowledge.parse_bibtex('@article{x,title={Deep } # {Learning},year=2024}')
        self.assertEqual(r['records'][0]['title'],'Deep Learning')
    def test_biblatex_and_unicode_pandoc_citation_keys_are_checked(self):
        r=knowledge.citation_audit(r'\parencite{missing}\textcite{gone} [@论文2024]',[{'id':'a'}])
        self.assertEqual(r['missing_keys'],['gone','missing','论文2024'])
    def test_multicite_all_groups_and_literal_hash_title_are_retained(self):
        audit=knowledge.citation_audit(r'\parencites{a}{b}{c}',[{'id':'a'}])
        self.assertEqual(audit['missing_keys'],['b','c'])
        self.assertEqual(knowledge.parse_bibtex('@book{x,title={A literal # symbol}}')['records'][0]['title'],'A literal # symbol')
    def test_unused_bib_cannot_validate_missing_actual_bibliography(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\cite{a}\bibliography{missing}')
            (p/'unused.bib').write_text('@article{a,title={An unrelated unused resource}}')
            r=tex.audit_project(p)
            self.assertFalse(r['valid']);self.assertTrue(r['missing_bibliographies'])
    def test_native_footer_does_not_hide_full_page_scan(self):
        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.utils import ImageReader
            from PIL import Image,ImageDraw
            import pdfplumber
        except ImportError:self.skipTest('PDF image development dependencies missing')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);im=Image.new('RGB',(600,700),'white');ImageDraw.Draw(im).text((20,100),'SCANNED SCIENTIFIC BODY',fill='black')
            c=canvas.Canvas(str(p/'scan.pdf'),pagesize=(600,800));c.drawImage(ImageReader(im),0,70,width=600,height=700);c.drawString(290,20,'1');c.save()
            r=pdf.extract_pdf(p/'scan.pdf')
            self.assertEqual(r['status'],'partial');self.assertTrue(any('OCR' in s for s in r['limitations']))
    def test_common_negations_and_numeric_operators_get_reviewed(self):
        for before,after in [('治疗未降低风险。','治疗降低风险。'),('No association was observed.','Association was observed.'),('p < 0.05','p > 0.05')]:
            with self.subTest(before=before):
                r=editor.review_pairs([{'id':'p','before':before,'after':after,'reason':'style'}],['p'],'polish')
                self.assertFalse(r['valid']);self.assertTrue(r['fact_changes'] or r['semantic_review'])
    def test_ocr_evidence_replays_actual_requested_page(self):
        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.utils import ImageReader
            from PIL import Image
            import pdfplumber
        except ImportError:self.skipTest('PDF image development dependencies missing')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);im=Image.new('RGB',(600,700),'white');c=canvas.Canvas(str(p/'scan.pdf'),pagesize=(600,800));c.drawImage(ImageReader(im),0,70,width=600,height=700);c.save()
            response={'status':'recognized','words':[{'text':'EVIDENCE','x0':30,'x1':100,'top':90,'bottom':105}]}
            with patch.object(pdf,'_ocr',return_value=response):
                extracted=pdf.extract_pdf(p/'scan.pdf',p/'ocr',ocr=True)
                segment=extracted['segments'][0]
                check=research.check_evidence([extracted],[{'source_id':extracted['source_id'],'source_sha256':extracted['sha256'],'segment_id':segment['id'],'quote':'EVIDENCE'}])
            self.assertTrue(check['valid'],check)
    def test_page_local_pdf_ids_survive_explicit_page_selection(self):
        try:from reportlab.pdfgen import canvas;import pdfplumber
        except ImportError:self.skipTest('PDF development dependencies missing')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'two.pdf';c=canvas.Canvas(str(p));c.drawString(30,700,'First page');c.showPage();c.drawString(30,700,'Second page');c.save()
            full=pdf.extract_pdf(p);selected=pdf.extract_pdf(p,page_numbers=[2])
            self.assertEqual(full['pages'][1]['segments'][0]['id'],selected['segments'][0]['id'])
if __name__=='__main__':unittest.main()
