"""Check public preview subjects and selective camera updates."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from sofa_assets import BLENDER


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(BLENDER, 'set BLENDER to exercise Cycles')
class PreviewTests(unittest.TestCase):
    def test_public_details_and_camera_edit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for path in ('scripts/sofa_room', 'environments/aicor_sofa_room'):
                shutil.copytree(ROOT / path, root / path)

            def capture():
                run = subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1',
                                      '-P', 'scripts/sofa_room/preview.py', '--', '--draft'],
                                     cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                self.assertEqual(run.returncode, 0, run.stdout[-1800:])
                return run.stdout

            log = capture()
            self.assertIn('stool: Corner band', log)
            self.assertIn('window_handles: Lever', log)
            cameras = root / 'scripts/sofa_room/cameras.py'
            cameras.write_text(cameras.read_text().replace('3.958', '3.957'))
            log = capture()
            self.assertIn('Render views: window_handles\n', log)
