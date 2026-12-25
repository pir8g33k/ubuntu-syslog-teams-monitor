import sys,pathlib,tempfile,time,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'src'))
import source_health
class SourceTests(unittest.TestCase):
 def test_baseline_silence_recovery(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'log'; p.write_text('host-a first\n')
   cfg={'source_health':{'enabled':True,'files':{'a':str(p)},'devices':{'host-a':{'file':'a','pattern':'host-a','silence_minutes':[10,20]}}}}
   c,s=source_health.collect(cfg,{},1000); self.assertEqual(c['source:host-a']['level'],'OK')
   c,s=source_health.collect(cfg,s,2300); self.assertEqual(c['source:host-a']['level'],'CRITICAL')
   with p.open('a') as f:f.write('host-a again\n')
   c,s=source_health.collect(cfg,s,2310); self.assertEqual(c['source:host-a']['level'],'OK')
 def test_backlog_unknown(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'log'; p.write_text('host-a '*100)
   cfg={'source_health':{'enabled':True,'max_bytes_per_file_per_run':10,'files':{'a':str(p)},'devices':{'host-a':{'file':'a','pattern':'host-a'}}}}
   c,s=source_health.collect(cfg,{},100); self.assertEqual(c['source:host-a']['level'],'UNKNOWN')
