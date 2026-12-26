"""Runs dupeGuru's own engine without its window: Contents mode, every file of 1 byte or more, empty cache."""
import sys, json
import os
sys.path.insert(0, os.environ['DUPEGURU'])
from pathlib import Path
from core import fs
from core.directories import Directories
from core.scanner import ScanType
from core.se.scanner import ScannerSE
out, *roots = sys.argv[1:]
fs.filesdb.connect(':memory:')
d = Directories()
for r in roots: d.add_path(Path(r))
s = ScannerSE(); s.scan_type = ScanType.CONTENTS; s.size_threshold = 1; s.mix_file_kind = True
s.include_exists_check = not os.environ.get('NO_EXISTS_CHECK')
files = list(d.get_files(fileclasses=[fs.File]))
groups = s.get_dupe_groups(files)
json.dump({'files': len(files), 'groups': [{'size': g.ref.size, 'paths': [str(f.path) for f in g]} for g in groups]}, open(out, 'w', encoding='utf8'))
