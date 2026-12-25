import sys, pathlib, tempfile, unittest, json, time
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'src'))
import monitor
class MonitorTests(unittest.TestCase):
 def test_threshold(self):
  self.assertEqual(monitor.grade(90,[80,90]),'CRITICAL')
  self.assertEqual(monitor.grade(85,[80,90]),'WARNING')
 def test_card(self):
  p=monitor.card('Test',['OK'],{'timezone':'Asia/Hong_Kong'},time.time())
  self.assertEqual(p['type'],'message')
 def test_collection(self):
  checks,metrics,state=monitor.check({'disks':{'OS':'/'},'services':{},'source_health':{'enabled':False}}, {},time.time())
  self.assertIn('disk:OS',checks)
