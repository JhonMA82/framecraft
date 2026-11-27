"""Install/update Frame Craft from this release directory."""
import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from tomllib import load

from framecraft import core
from framecraft.cli import doctor
from framecraft.core import Error, HOME, read, save, write

ROOT = Path(__file__).parent.resolve()
SHELL = os.name != 'nt'


def copy_tree(source, destination):
    shutil.copytree(source, destination, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('__pycache__', 'node_modules', '.git'))


def checked(*argv, cwd=None):
    subprocess.run([str(x) for x in argv], cwd=cwd, env=core.native_env(), check=True)


def uv():
    executable = shutil.which('uv')
    if not executable:
        raise Error('Instala uv (https://docs.astral.sh/uv/) para preparar el entorno Python.')
    return executable


def replace_owned(path, data, owned):
    if path.exists() and path.read_text(encoding='utf-8') != data and str(path) not in owned:
        raise Error(f'Archivo preexistente ajeno a Frame Craft: {path}.')
    write(path, data)
    owned.add(str(path))


def main():
    parser = argparse.ArgumentParser(description='Instalar o actualizar Frame Craft')
    parser.add_argument('--agents', choices=['all', 'omp', 'codex', 'claude', 'none'], default='all')
    parser.add_argument('--hyperframes', action='store_true', help='Prepara Studio y Chromium.')
    parser.add_argument('--whisper', action='store_true', help='Instala Faster Whisper en un entorno aislado.')
    parser.add_argument('--project-local', type=Path, help='Instala las skills en un workspace específico.')
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        raise Error('Frame Craft requiere Python 3.11+. Ejecuta `uv run install.py`.')
    with (ROOT / 'pyproject.toml').open('rb') as stream:
        declared = load(stream)['project']['version']
    if declared != core.VERSION:
        raise Error(f'Versión desalineada: pyproject {declared}, core {core.VERSION}.')
    status = doctor()
    if not all(status[key] for key in ('ffmpeg', 'ffprobe', 'svg', 'subtitles', 'x264')):
        raise Error('Instala FFmpeg con ffprobe, librsvg, libass y libx264. Consulta README.md.')
    target = HOME / 'versions' / core.VERSION
    ownership = HOME / 'installed-files.json'
    owned = set(read(ownership)) if ownership.exists() else set()
    for name in ('framecraft', 'docs', 'examples', 'skills'):
        copy_tree(ROOT / name, target / name)
    for name in ('pyproject.toml', 'README.md'):
        shutil.copyfile(ROOT / name, target / name)
    environment = HOME / 'venv'
    python = environment / ('bin/python' if SHELL else 'Scripts/python.exe')
    checked(uv(), 'venv', environment, '--python', '3.12', '--clear')
    checked(uv(), 'pip', 'install', '--python', python, '--reinstall', target)
    stale = target / 'framecraft-entry.py'
    if stale.exists():
        stale.unlink()
    if args.whisper:
        env = HOME / 'whisper'
        python = env / ('bin/python' if SHELL else 'Scripts/python.exe')
        if not python.exists():
            checked(uv(), 'venv', env, '--python', '3.12')
        checked(uv(), 'pip', 'install', '--python', python,
                '-r', ROOT / 'integrations' / 'whisper' / 'requirements.txt')
    if args.hyperframes:
        npm = shutil.which('npm') or shutil.which('npm.cmd')
        if not npm or int(core.run(['node', '-v']).stdout.strip().lstrip('v').split('.')[0]) < 22:
            raise Error('HyperFrames requiere Node.js 22+ y npm.')
        hf_root = HOME / 'hyperframes'
        hf_root.mkdir(parents=True, exist_ok=True)
        npm_lock = ROOT / 'integrations' / 'hyperframes' / 'package-lock.json'
        npm_version = core.file_hash(npm_lock)
        stamp = hf_root / '.framecraft-lock'
        from framecraft.media import hyperframes
        if not (hyperframes() and stamp.is_file() and stamp.read_text().strip() == npm_version):
            for name in ('package.json', 'package-lock.json'):
                shutil.copyfile(npm_lock.parent / name, hf_root / name)
            checked(npm, 'ci', '--ignore-scripts', '--no-audit', '--no-fund', cwd=hf_root)
            core.run([hyperframes(), 'browser', 'ensure'], cwd=hf_root, timeout=300)
            write(stamp, npm_version + '\n')
    location = HOME / 'config.json'
    if not location.exists():
        save(location, {'schema': 1})
    bin_dir = HOME / 'bin'
    runner = bin_dir / ('framecraft' if SHELL else 'framecraft.cmd')
    executable = environment / ('bin/framecraft' if SHELL else 'Scripts/framecraft.exe')
    if SHELL:
        body = f'#!/bin/sh\nexport FRAMECRAFT_HOME={shlex.quote(str(HOME))}\nexec {shlex.quote(str(executable))} "$@"\n'
    else:
        body = f'@echo off\nset "FRAMECRAFT_HOME={HOME}"\n"{executable}" %*\n'
    replace_owned(runner, body, owned)
    if SHELL:
        runner.chmod(0o755)
    if args.project_local:
        destinations = {key: args.project_local.resolve() / root / 'skills'
                        for key, root in [('omp', '.omp'), ('codex', '.agents'), ('claude', '.claude')]}
    else:
        h = Path.home()
        omp = Path(os.environ.get('PI_CODING_AGENT_DIR', h / '.omp' / 'agent'))
        destinations = {'omp': omp / 'skills', 'codex': h / '.agents' / 'skills',
                        'claude': h / '.claude' / 'skills'}
    source = ROOT / 'skills' / 'framecraft-director'
    files = [(label, path / 'framecraft-director' / f.relative_to(source), f) for label, path in destinations.items()
             if args.agents in {label, 'all'} for f in source.rglob('*.md')]
    for label, path, f in files:
        data = f.read_text(encoding='utf-8').replace('FRAMECRAFT_CLI_PATH', str(runner))
        data = data.replace('FRAMECRAFT_DOCS_PATH', str(target / 'docs'))
        replace_owned(path, data, owned)
        save(ownership, sorted(owned))
    save(ownership, sorted(owned))
    print(f'Frame Craft {core.VERSION}\nCLI: {runner}\nDiagnóstico: "{runner}" doctor')
    print('Abre una nueva sesión de tu agente y pide un vídeo en lenguaje natural.')


if __name__ == '__main__':
    try:
        main()
    except (Error, OSError, subprocess.CalledProcessError) as exc:
        print(f'Frame Craft: {exc}', file=sys.stderr)
        raise SystemExit(2)
