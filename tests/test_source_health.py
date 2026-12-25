import os, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'src'))
from source_health import collect_source_health

class SourceTests(unittest.TestCase):
    def test_baseline_silence_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'raw.log')
            with open(p,'w') as f:f.write('historical device-A\n')
            cfg={'enabled':True,'files':{'shared':p},'devices':{
                'A':{'file':'shared','pattern':'device-A','silence_minutes':[10,20]},
                'B':{'file':'shared','pattern':'device-B','silence_minutes':[10,20]}}}
            checks,state=collect_source_health(cfg,{},1000)
            self.assertEqual(checks['source:A']['status'],'ok')
            with open(p,'a') as f:f.write('device-A\n')
            checks,state=collect_source_health(cfg,state,1060)
            self.assertEqual(state['devices']['A']['last_seen'],1060)
            self.assertIsNone(state['devices']['B']['last_seen'])
            checks,state=collect_source_health(cfg,state,2400)
            self.assertEqual(checks['source:A']['status'],'critical')
            with open(p,'a') as f:f.write('device-A\ndevice-B\n')
            checks,state=collect_source_health(cfg,state,2460)
            self.assertEqual(checks['source:A']['status'],'ok')
            self.assertEqual(checks['source:B']['status'],'ok')
    def test_rotation(self):
        with tempfile.TemporaryDirectory() as d:
            p=os.path.join(d,'raw.log')
            with open(p,'w') as f:f.write('old\n')
            cfg={'enabled':True,'files':{'x':p},'devices':{'X':{'file':'x','pattern':'device-X','silence_minutes':[10,20]}}}
            _,state=collect_source_health(cfg,{},100)
            os.rename(p,p+'.1')
            with open(p,'w') as f:f.write('device-X\n')
            _,state=collect_source_health(cfg,state,160)
            self.assertEqual(state['devices']['X']['last_seen'],160)
if __name__=='__main__':unittest.main()
