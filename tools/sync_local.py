"""Compare or install just the reviewed packages, with a backup before replacing files."""
import argparse
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('chatcut-a-roll-hard-cut', 'chatcut-final-cut-compound-handoff', 'final-cut-aroll-captions')


def files(folder):
    if folder.is_symlink():
        raise ValueError(f'Check link manually: {folder}')
    result = {}
    for path in folder.rglob('*'):
        rel = path.relative_to(folder)
        if path.is_symlink():
            raise ValueError(f'Check link manually: {path}')
        if '__pycache__' not in rel.parts and path.is_file() and path.name != '.DS_Store':
            result[rel] = path.read_bytes()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    home = Path.home()
    plan = []
    for name in NAMES:
        src = ROOT/'skills'/name
        expected = files(src)
        for agent in ('.agents', '.claude'):
            dst = home/agent/'skills'/name
            before = files(dst)
            extra = before.keys() - expected.keys()
            if extra:
                raise ValueError(f'Review local additions in {dst}: {extra}')
            changed = [p for p in expected if expected[p] != before.get(p)]
            print(dst, ', '.join(map(str, changed)) or 'OK')
            if changed:
                plan.append((src, dst, expected, before, changed))
    if not args.apply or not plan:
        return
    for command in ('tools/validate_repo.py', 'tests/run_tests.py'):
        subprocess.run([sys.executable, '-B', ROOT/command], cwd=ROOT, check=True)
    backup = home/'.local/share/chatcut-workflow-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup.mkdir(parents=True, exist_ok=False)
    print('Backup:', backup)
    for src, dst, expected, before, changed in plan:
        if dst.exists():
            shutil.copytree(dst, backup/dst.relative_to(home), symlinks=True)
    for src, dst, expected, before, changed in plan:
        if files(dst) != before or files(src) != expected:
            raise RuntimeError(f'Changed during sync: {dst}')
        for rel in changed:
            target = dst/rel
            target.parent.mkdir(parents=True, exist_ok=True)
            temp = target.with_name('.'+target.name+'.sync')
            with temp.open('xb') as f:
                f.write(expected[rel])
            shutil.copymode(src/rel, temp)
            temp.replace(target)
        if files(dst) != expected:
            raise RuntimeError(f'Verification failed: {dst}')


if __name__ == '__main__':
    main()
