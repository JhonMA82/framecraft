"""Provision private, pinned upstream checkouts under FRAMECRAFT_HOME."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from framecraft.core import HOME, Error, file_hash, native_env, read, run, save, write
from framecraft.montage import PIN
from framecraft.native_creative import checkout_path, resolve

HERE = Path(__file__).parent
OPENMONTAGE = 'https://github.com/OpenMontageInc/OpenMontage'


def git(cwd, *args):
    run(['git', *args], cwd=cwd, timeout=600)


def checkout(dst, remote, sha, files=None, patch=None):
    if dst.exists():
        if run(['git', 'rev-parse', 'HEAD'], cwd=dst).stdout.strip() != sha:
            raise Error(f'Revisión inesperada en {dst}.')
        if patch:
            git(dst, 'apply', '--reverse', '--check', str(patch))
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        work = Path(tmp) / 'checkout'
        work.mkdir()
        git(work, 'init', '-q')
        git(work, 'remote', 'add', 'origin', remote)
        git(work, 'fetch', '-q', '--depth', '1', 'origin', sha)
        if files is not None:
            git(work, 'sparse-checkout', 'set', '--no-cone', '--', *['/' + f for f in files], '/LICENSE*', '/NOTICE*')
        git(work, 'checkout', '--detach', '-q', 'FETCH_HEAD')
        if patch:
            git(work, 'apply', str(patch))
        work.rename(dst)


def command(*argv, cwd=None):
    subprocess.run([str(a) for a in argv], env=native_env(), cwd=cwd, check=True)


def patched_files(checkout, patch):
    """Hashes of the files the patch touched, used to detect reverted installs."""
    root = checkout.resolve()
    names = []
    for line in patch.read_text(encoding='utf-8').splitlines():
        if line.startswith('+++ b/'):
            name = line[6:].strip()
            if name and name not in names:
                names.append(name)
    result = {}
    for name in names:
        file = (root / name).resolve()
        if not file.is_relative_to(root) or not file.is_file():
            raise Error(f'El parche no dejó {name} en el checkout nativo.')
        result[name] = file_hash(file)
    return result


def install(uv, npm):
    if not shutil.which('git') or not npm:
        raise Error('La integración requiere Git y Node.js con npm.')
    target = HOME / 'upstream' / ('openmontage-' + PIN)
    patch = HERE / 'checkpoints.patch'
    if target.exists():
        check = run(['git','apply','--reverse','--check',patch], cwd=target, check=False)
        if check.returncode:
            target = target.with_name(target.name + '-' + file_hash(patch)[:10])
    checkout(target, OPENMONTAGE, PIN, patch=patch)
    env = target / '.venv'
    python = env / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
    requirements = HERE / 'requirements.txt'
    stamp = target / '.framecraft-requirements'
    signature = file_hash(requirements)
    if not python.exists() or not stamp.exists() or stamp.read_text().strip() != signature:
        if not python.exists():
            command(uv, 'venv', env, '--python', '3.12')
        command(uv, 'pip', 'sync', '--python', python, requirements)
        write(stamp, signature + '\n')
    composer = target / 'remotion-composer'
    stamp = composer / '.framecraft-lock'
    lock = file_hash(composer/'package-lock.json')
    if not (composer/'node_modules/remotion').exists() or not stamp.exists() or stamp.read_text().strip() != lock:
        command(npm, 'ci', '--ignore-scripts', '--no-audit', '--no-fund', cwd=composer)
        command(npm, 'exec', '--offline', '--', 'remotion', 'browser', 'ensure', cwd=composer)
        write(stamp, lock + '\n')
    catalogue = read(HERE.parents[1] / 'framecraft/data/creative-index.json')
    for item in catalogue:
        # Versioned checkouts preserve previous revisions and user changes.
        paths = sorted({str(Path(f).parent) if '/' in f else f for f in item['files']})
        checkout(checkout_path(HOME, item), item['repository'], item['commit'], paths)
    problems = resolve(HOME, catalogue)['issues']
    if problems:
        raise Error('Biblioteca creativa incompleta: ' + str(problems))

    save(HOME / 'openmontage-runtime.json', {'commit': PIN, 'checkout': target.name,
                                             'patch_sha256': file_hash(patch),
                                             'patched': patched_files(target, patch)})
