"""Install/update Frame Craft from this release directory."""
import argparse
import hashlib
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
    parser.add_argument('--agents', choices=['all', 'omp', 'codex', 'claude', 'opencode', 'none'], default='all')
    parser.add_argument('--hyperframes', action='store_true', help='Prepara Studio y Chromium.')
    parser.add_argument('--whisper', action='store_true', help='Instala Faster Whisper en un entorno aislado.')
    parser.add_argument('--project-local', type=Path, help='Instala las skills y el comando de OpenCode en un workspace específico.')
    parser.add_argument('--legacy-only', action='store_true', help='Instala solo el CLI anterior para proyectos existentes.')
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
    source_files = sorted(p for p in (ROOT / 'framecraft').rglob('*')
                          if p.is_file() and p.suffix in {'.py', '.json'})
    signature = hashlib.sha256()
    for path in [ROOT / 'pyproject.toml', *source_files]:
        signature.update(str(path.relative_to(ROOT)).encode())
        signature.update(path.read_bytes())
    release = core.VERSION + '-' + signature.hexdigest()[:12]
    target = HOME / 'versions' / release
    ownership = HOME / 'installed-files.json'
    owned = set(read(ownership)) if ownership.exists() else set()
    for name in ('framecraft', 'docs', 'examples', 'skills', 'recipes'):
        copy_tree(ROOT / name, target / name)
    for name in ('pyproject.toml', 'README.md'):
        shutil.copyfile(ROOT / name, target / name)
    environment = HOME / 'venvs' / release
    python = environment / ('bin/python' if SHELL else 'Scripts/python.exe')
    executable = environment / ('bin/framecraft' if SHELL else 'Scripts/framecraft.exe')
    if not python.exists():
        checked(uv(), 'venv', environment, '--python', '3.12')
    if not executable.exists():
        checked(uv(), 'pip', 'install', '--python', python, target)
    if args.whisper or not args.legacy_only:
        env = HOME / 'whisper'
        python = env / ('bin/python' if SHELL else 'Scripts/python.exe')
        if not python.exists():
            checked(uv(), 'venv', env, '--python', '3.12')
        checked(uv(), 'pip', 'install', '--python', python,
                '-r', ROOT / 'integrations' / 'whisper' / 'requirements.txt')
    if args.hyperframes or not args.legacy_only:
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
    if not args.legacy_only:
        from integrations.openmontage.install_runtime import install
        install(uv(), npm)
    location = HOME / 'config.json'
    if not location.exists():
        save(location, {'schema': 1})
    bin_dir = HOME / 'bin'
    runner = bin_dir / ('framecraft' if SHELL else 'framecraft.cmd')
    if SHELL:
        body = f'#!/bin/sh\nexport FRAMECRAFT_HOME={shlex.quote(str(HOME))}\nexport FRAMECRAFT_RELEASE_ROOT={shlex.quote(str(target))}\nexec {shlex.quote(str(executable))} "$@"\n'
    else:
        body = f'@echo off\nset "FRAMECRAFT_HOME={HOME}"\nset "FRAMECRAFT_RELEASE_ROOT={target}"\n"{executable}" %*\n'
    replace_owned(runner, body, owned)
    if SHELL:
        runner.chmod(0o755)
    if args.project_local:
        workspace = args.project_local.resolve()
        destinations = {key: workspace / root / 'skills'
                        for key, root in [('omp', '.omp'), ('codex', '.agents'),
                                          ('claude', '.claude'), ('opencode', '.opencode')]}
        opencode_command = workspace / '.opencode' / 'commands' / 'framecraft-director.md'
    else:
        h = Path.home()
        omp = Path(os.environ.get('PI_CODING_AGENT_DIR', h / '.omp' / 'agent'))
        config_home = Path(os.environ.get('XDG_CONFIG_HOME') or h / '.config')
        opencode = config_home / 'opencode'
        destinations = {'omp': omp / 'skills', 'codex': h / '.agents' / 'skills',
                        'claude': h / '.claude' / 'skills', 'opencode': opencode / 'skills'}
        opencode_command = opencode / 'commands' / 'framecraft-director.md'
    source = ROOT / 'skills' / 'framecraft-director'
    files = [(label, path / 'framecraft-director' / f.relative_to(source), f) for label, path in destinations.items()
             if args.agents in {label, 'all'} for f in source.rglob('*.md')]
    for label, path, f in files:
        data = f.read_text(encoding='utf-8').replace('FRAMECRAFT_CLI_PATH', str(runner))
        data = data.replace('FRAMECRAFT_DOCS_PATH', str(target / 'docs'))
        replace_owned(path, data, owned)
        save(ownership, sorted(owned))
    if args.agents in {'opencode', 'all'}:
        command_source = ROOT / 'integrations' / 'opencode' / 'commands' / 'framecraft-director.md'
        replace_owned(opencode_command, command_source.read_text(encoding='utf-8'), owned)
    save(ownership, sorted(owned))
    print(f'Frame Craft {core.VERSION}\nCLI: {runner}\nDiagnóstico: "{runner}" doctor')
    print('Abre una nueva sesión de tu agente y pide un vídeo en lenguaje natural.')


if __name__ == '__main__':
    try:
        main()
    except (Error, OSError, subprocess.CalledProcessError) as exc:
        print(f'Frame Craft: {exc}', file=sys.stderr)
        raise SystemExit(2)
