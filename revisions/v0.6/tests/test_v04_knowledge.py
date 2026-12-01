import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'authoring'))
import knowledge_tools as knowledge

class KnowledgeTests(unittest.TestCase):
    def test_bibtex_nested_title_unicode_and_missing_citation(self):
        text='@article{a, title={A {Nested} 文献, title}, author={Li, A and Wang, B}, year={2024}, doi={10.1234/test}}\n@book{b,title="Other book",year=2022}'
        parsed=knowledge.parse_bibtex(text)
        self.assertEqual(len(parsed['records']),2);self.assertEqual(parsed['records'][0]['title'],'A {Nested} 文献, title')
        r=knowledge.citation_audit(r'Text \citep[see][p.2]{a,missing}.',parsed['records'])
        self.assertEqual(r['missing_keys'],['missing']);self.assertEqual(r['uncited_keys'],['b'])
    def test_bibtex_macros_are_not_invented_as_resolved(self):
        r=knowledge.parse_bibtex('@article{x,title=prefix # { suffix},year={2020}}')
        self.assertTrue(r['warnings']);self.assertIn('prefix',r['records'][0]['title'])
    def test_braced_bibtex_title_allows_literal_unpaired_quote(self):
        r=knowledge.parse_bibtex('@article{x,title={A literal " symbol},year={2024}}')
        self.assertEqual(r['records'][0]['title'],'A literal " symbol')
    def test_multihop_keeps_path_evidence_and_bounds_cycles(self):
        g={'nodes':[{'id':x} for x in 'ABC'],'edges':[{'id':'ab','source':'A','target':'B','relation':'uses','evidence':['e1']},{'id':'bc','source':'B','target':'C','relation':'tested_on','evidence':['e2']},{'id':'ca','source':'C','target':'A','relation':'related','evidence':['e3']}]}
        r=knowledge.graph_paths(g,'A','C',max_hops=3)
        self.assertEqual(len(r['paths']),1);self.assertEqual(r['paths'][0]['evidence'],['e1','e2']);self.assertEqual(r['paths'][0]['node_ids'],['A','B','C'])
        self.assertIn('not a transitive',r['scope'])
    def test_graph_update_conflict_does_not_overwrite_base(self):
        base={'nodes':[{'id':'A','label':'Alpha'}],'edges':[]};addition={'nodes':[{'id':'A','label':'Different'}],'edges':[]}
        r=knowledge.merge_graphs(base,addition)
        self.assertFalse(r['valid']);self.assertEqual(r['graph']['nodes'][0]['label'],'Alpha');self.assertEqual(base['nodes'][0]['label'],'Alpha')
    def test_graph_delta_can_reference_existing_endpoint_without_repeating_node(self):
        base={'nodes':[{'id':'A'}],'edges':[]};delta={'nodes':[{'id':'B'}],'edges':[{'id':'ab','source':'A','target':'B','relation':'uses','evidence':['e1']}]}
        r=knowledge.merge_graphs(base,delta)
        self.assertTrue(r['valid']);self.assertEqual(len(r['graph']['edges']),1)
    def test_path_cap_reports_unexplored_continuation(self):
        g={'nodes':[{'id':x} for x in 'ABC'],'edges':[{'id':'ab','source':'A','target':'B','relation':'uses','evidence':['e1']},{'id':'bc','source':'B','target':'C','relation':'uses','evidence':['e2']}]}
        self.assertTrue(knowledge.graph_paths(g,'A',max_paths=1)['truncated'])
    def test_nanopub_is_real_four_graph_trig(self):
        try:import rdflib
        except ImportError:self.skipTest('RDFLib not installed')
        assertion={'id':'a','subject':'urn:study:one','predicate':'urn:relation:reports','object':{'value':'r=0.42','language':'en'},'evidence':[{'source':'urn:paper:one','quote':'The reported correlation was r=0.42.','locator':'p3'}],'conditions':'Observational pilot only'}
        with tempfile.TemporaryDirectory() as tmp:
            r=knowledge.build_nanopubs([assertion],tmp)
            self.assertTrue(r['valid']);ds=rdflib.Dataset();ds.parse(r['trig_files'][0],format='trig')
            named=[g for g in ds.graphs() if len(g)];self.assertEqual(len(named),4)
            self.assertTrue(any(str(v)=='Observational pilot only' for _,_,v,_ in ds.quads((None,None,None,None))))
    def test_unanchored_assertion_does_not_generate_trig(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=knowledge.build_nanopubs([{'id':'a','subject':'urn:s','predicate':'urn:p','object':{'value':'x'},'evidence':[]}],tmp)
            self.assertFalse(r['valid']);self.assertFalse(list(Path(tmp).glob('*.trig')))
if __name__=='__main__':unittest.main()
