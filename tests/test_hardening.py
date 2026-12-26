import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'src'))
import monitor
import source_health

class HardeningTests(unittest.TestCase):
    def test_invalid_config_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / 'missing.json'
            with self.assertRaises(RuntimeError):
                monitor.load_config(p)
            p.write_text('{broken')
            with self.assertRaises(RuntimeError):
                monitor.load_config(p)
            p.write_text('{}')
            with self.assertRaises(RuntimeError):
                monitor.load_config(p)

    def test_missing_queue_is_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = {'disks': {}, 'services': {}, 'queue': {'enabled': True, 'path': str(pathlib.Path(d) / 'missing')}}
            checks, _, _ = monitor.check(cfg, {}, 100)
            self.assertEqual(checks['queue']['level'], 'UNKNOWN')

    def test_service_timeout_is_unknown(self):
        import subprocess
        cfg = {'disks': {}, 'services': {'rsyslog': True}}
        with patch.object(monitor.subprocess, 'run', side_effect=subprocess.TimeoutExpired('systemctl', 10)):
            checks, _, _ = monitor.check(cfg, {}, 100)
        self.assertEqual(checks['service:rsyslog']['level'], 'UNKNOWN')

    def test_backlog_advances_and_then_recovers(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / 'log'
            p.write_bytes(b'host-a first\n' * 3)
            cfg = {'source_health': {'enabled': True, 'max_bytes_per_file_per_run': 16,
                'files': {'a': str(p)}, 'devices': {'host-a': {'file': 'a', 'pattern': 'host-a'}}}}
            state = {}
            levels = []
            for i in range(5):
                checks, state = source_health.collect(cfg, state, 100+i)
                levels.append(checks['source:host-a']['level'])
            self.assertEqual(levels[0], 'UNKNOWN')
            self.assertEqual(levels[-1], 'OK')
            self.assertEqual(state['files']['a']['offset'], p.stat().st_size)