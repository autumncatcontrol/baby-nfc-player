"""Verify download/start separation without creating VMs or contacting a registry."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MOCK = '''#!/usr/bin/env python3
import os, sys
from pathlib import Path
name = Path(sys.argv[0]).name
args = sys.argv[1:]
with open(os.environ['COMMAND_LOG'], 'a') as f:
    f.write(name + ' ' + ' '.join(args) + '\\n')
if name == 'colima' and args[0] == 'status': sys.exit(1)
if name == 'docker-compose':
    if args[-2:] == ['config', '--images']: print('example/ha:test\\nexample/ma:test')
    if args[-1:] == ['pull'] and os.environ.get('FAIL_PULL'): sys.exit(9)
if name == 'docker' and 'inspect' in args and os.environ.get('MISSING_IMAGE'): sys.exit(1)
'''

class WorkflowTests(unittest.TestCase):
    def run_flow(self, action, **flags):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            shutil.copytree(ROOT / 'tools', root / 'tools')
            shutil.copytree(ROOT / 'config', root / 'config')
            shutil.copy(ROOT / 'compose.yaml', root / 'compose.yaml')
            bindir = root / 'bin'; bindir.mkdir()
            for name in ['colima', 'docker', 'docker-compose']:
                f = bindir / name; f.write_text(MOCK); f.chmod(0o755)
            log = root / 'commands.log'
            env = dict(os.environ, PATH=str(bindir)+os.pathsep+os.environ['PATH'], COMMAND_LOG=str(log), **flags)
            result = subprocess.run(['bash', str(root / 'tools/dev.sh'), action], env=env, capture_output=True, text=True)
            return result.returncode, log.read_text(), (root / 'runtime').exists()

    def test_prepare_only_pulls_and_stops(self):
        rc, log, runtime = self.run_flow('prepare')
        self.assertEqual(rc, 0)
        self.assertIn('--network-mode shared', log)
        self.assertIn(' pull\n', log)
        self.assertNotIn(' up ', log)
        self.assertFalse(runtime)
        self.assertTrue(log.endswith('colima stop nfc-player\n'))

    def test_failed_pull_stops_and_reports_failure(self):
        rc, log, _ = self.run_flow('prepare', FAIL_PULL='1')
        self.assertNotEqual(rc, 0)
        self.assertTrue(log.endswith('colima stop nfc-player\n'))

    def test_start_never_pulls(self):
        rc, log, runtime = self.run_flow('start')
        self.assertEqual(rc, 0)
        self.assertIn('--network-mode bridged', log)
        self.assertIn('up -d --pull never --no-build', log)
        self.assertNotIn(' pull\n', log)
        self.assertTrue(runtime)

    def test_missing_image_does_not_start(self):
        rc, log, _ = self.run_flow('start', MISSING_IMAGE='1')
        self.assertNotEqual(rc, 0)
        self.assertNotIn(' up ', log)
        self.assertNotIn(' pull\n', log)

if __name__ == '__main__': unittest.main()
