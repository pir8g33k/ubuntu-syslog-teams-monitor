import importlib.util
import json
import pathlib
import tempfile
import time
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('monitor',ROOT/'src/monitor.py')
monitor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)

class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.cfg=json.loads((ROOT/'config/config.example.json').read_text())
        self.cfg['services']={}
    def test_thresholds(self):
        self.assertEqual(monitor.level(79.9,80,90),'ok')
        self.assertEqual(monitor.level(80,80,90),'warning')
        self.assertEqual(monitor.level(90,80,90),'critical')
    def test_basic_metrics(self):
        checks,metrics,history=monitor.collect(self.cfg,{},time.time())
        self.assertIn('disk:OS',checks)
        self.assertIn('cpu',checks)
        self.assertIn('memory',checks)
        self.assertNotIn('queue:size',checks)
    def test_queue_and_archive(self):
        with tempfile.TemporaryDirectory() as d:
            q=pathlib.Path(d)/'queue';q.mkdir()
            (q/'q1').write_bytes(b'x'*1024)
            archive=pathlib.Path(d)/'archive.log';archive.write_text('test')
            self.cfg['queue']['enabled']=True
            self.cfg['queue']['path']=str(q)
            self.cfg['traffic_files']['FortiGate']['enabled']=True
            self.cfg['traffic_files']['FortiGate']['path']=str(archive)
            now=time.time()
            checks,metrics,history=monitor.collect(self.cfg,{},now)
            self.assertEqual(checks['queue:size']['status'],'ok')
            self.assertEqual(checks['archive:FortiGate']['status'],'ok')
            (q/'q1').write_bytes(b'x'*2048)
            checks2,metrics2,history2=monitor.collect(self.cfg,{'history':history},now+3700)
            self.assertIn('queue:growth',checks2)
            self.assertEqual(checks2['archive:FortiGate']['status'],'critical')
    def test_card(self):
        payload=monitor.card_payload('Test','collector',['OK'],time.time(),'Asia/Hong_Kong')
        self.assertEqual(payload['type'],'message')
        self.assertEqual(payload['attachments'][0]['contentType'],'application/vnd.microsoft.card.adaptive')

if __name__=='__main__':unittest.main()
