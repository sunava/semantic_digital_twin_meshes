"""blender -b -t 1 --python-exit-code 1 -P scripts/sofa_room/build.py -- [asset ...]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from furniture import large_sofa, small_sofa

builders = {'large_sofa': large_sofa, 'small_sofa': small_sofa}
names = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for name in names or builders:
    builders[name]().save()
