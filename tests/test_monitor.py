import unittest, copy
from pathlib import Path
from src.generate_events import generate
from src.monitor import process, read_bureau, normalize_customer_id

class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.events=list(generate(4)); self.reports,_=read_bureau(Path(__file__).resolve().parents[1]/'data/bureau_demo.csv')
    def test_id_mapping(self): self.assertEqual(normalize_customer_id('CUST_1'),'CUST1')
    def test_retry(self):
        r=process(self.events+[self.events[0]],self.reports); self.assertEqual(r['summary']['applications'],4); self.assertEqual(r['duplicate_events'],1)
    def test_conflict(self):
        e=copy.deepcopy(self.events[0]); e['application']['requested_amount']=1
        self.assertEqual(process(self.events+[e],self.reports)['summary']['applications'],3)
    def test_future_report(self):
        r=process(self.events,self.reports); a=r['applications'][0]; self.assertEqual(a['bureau']['report_date'],'2026-01-01')
    def test_missing_bureau(self): self.assertIsNone(process(self.events, {})['applications'][0]['bureau'])
    def test_shared_device(self):
        for e in self.events: e['device']['device_id']='SHARED'
        self.assertEqual(process(self.events,self.reports)['summary']['review_candidates'],2)
    def test_invalid_amount(self):
        self.events[0]['application']['requested_amount']=-1
        self.assertEqual(process(self.events,self.reports)['summary']['applications'],3)
    def test_order_independent(self): self.assertEqual(process(self.events,self.reports),process(list(reversed(self.events)),self.reports))
    def test_application_collision(self):
        e=copy.deepcopy(self.events[0]); e['event_id']='other'
        self.assertEqual(process(self.events+[e],self.reports)['summary']['applications'],3)

if __name__=='__main__': unittest.main()
