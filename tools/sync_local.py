"""Compare or install just the reviewed packages, with a backup before replacing files."""
import argparse
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VOICE = 'davinci-independent-voice-audio'
NAMES = (VOICE, 'chatcut-a-roll-hard-cut', 'chatcut-final-cut-compound-handoff', 'final-cut-aroll-captions')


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
    parser.add_argument('--skill', choices=NAMES, help='Limit checks and installation to one package')
    args = parser.parse_args()
    home = Path.home()
    plan = []
    for name in ([args.skill] if args.skill else NAMES):
        src = ROOT/'skills'/name
        source_files = files(src)
        expected = source_files
        if not expected or Path('SKILL.md') not in expected:
            raise ValueError(f'Incomplete package: {src}')
        agents = ('.codex',) if name == VOICE else ('.agents', '.claude')
        for agent in agents:
            dst = home/agent/'skills'/name
            before = files(dst)
            # Preserve the original local rollback copy without distributing it.
            local_backup = Path('SKILL.before-headsync.md')
            if name == VOICE and local_backup in before:
                if local_backup in expected:
                    raise ValueError('Local backups cannot be distributed')
                expected = {**expected, local_backup: before[local_backup]}
            extra = before.keys() - expected.keys()
            if extra:
                raise ValueError(f'Review local additions in {dst}: {extra}')
            changed = [p for p in expected if expected[p] != before.get(p)]
            print(dst, ', '.join(map(str, changed)) or 'OK')
            if changed:
                plan.append((src, dst, source_files, expected, before, changed))
    if not args.apply or not plan:
        return
    for command in ('tools/validate_repo.py', 'tests/run_tests.py'):
        subprocess.run([sys.executable, '-B', ROOT/command], cwd=ROOT, check=True)
    backup = home/'.local/share/chatcut-workflow-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup.mkdir(parents=True, exist_ok=False)
    print('Backup:', backup)
    for src, dst, source_files, expected, before, changed in plan:
        if dst.exists():
            shutil.copytree(dst, backup/dst.relative_to(home), symlinks=True)
    for src, dst, source_files, expected, before, changed in plan:
        if files(dst) != before or files(src) != source_files:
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
