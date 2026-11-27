#!/usr/bin/env python3
"""Strict offline engineering acceptance. Never starts a paid provider request."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=ROOT/'evidence/acceptance-v1.json')
    args = parser.parse_args()
    for key in list(os.environ):
        if any(word in key.upper() for word in ('KEY','TOKEN','SECRET','PASSWORD','AUTH')):
            os.environ.pop(key, None)
    from framecraft import montage, media, native_creative
    from framecraft.core import HOME, read
    from framecraft.native_delivery import save
    report = {'scope':'offline engineering suite; no commercial or interactive agent validation',
              'python':sys.version.split()[0], 'prerequisites':{}, 'errors':[]}
    try:
        report['commit'] = subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'], text=True).strip()
        report['dirty'] = bool(subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain'], text=True).strip())
        runtime = montage.worker('doctor')
        report['prerequisites']['openmontage'] = runtime
        if runtime['revision'] != montage.PIN or not all(runtime.get(k) for k in ('remotion','hyperframes','backlot')):
            report['errors'].append('OpenMontage, Remotion, HyperFrames o Backlot no disponibles en la versión fijada.')
        if not media.whisper_available():
            report['errors'].append('Faster Whisper no instalado.')
        library = native_creative.resolve(HOME, read(ROOT/'framecraft/data/creative-index.json'))
        report['prerequisites']['creative_issues'] = library['issues']
        if library['issues']:
            report['errors'].append('Recursos creativos ausentes o incorrectos.')
    except Exception as exc:
        report['errors'].append(f'Preflight: {type(exc).__name__}: {exc}')
    if report['errors']:
        report['status'] = 'BLOCKED_EXTERNAL'
        save(args.report, report)
        print(json.dumps(report,ensure_ascii=False,indent=2))
        return 2
    suite = unittest.defaultTestLoader.discover(str(ROOT/'tests'))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report['tests'] = {'run':result.testsRun, 'failures':[str(x[0]) for x in result.failures],
                       'errors':[str(x[0]) for x in result.errors], 'skipped':[(str(t),reason) for t,reason in result.skipped]}
    report['tests']['passed'] = result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped)-len(result.expectedFailures)
    report['tests']['expected_failures'] = [str(x[0]) for x in result.expectedFailures]
    report['tests']['unexpected_successes'] = [str(x) for x in result.unexpectedSuccesses]
    ok = result.wasSuccessful() and not result.skipped and not result.expectedFailures and result.testsRun > 0
    report['status'] = 'PASS' if ok else 'FAIL'
    save(args.report, report)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
