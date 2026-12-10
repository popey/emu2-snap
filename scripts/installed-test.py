#!/usr/bin/env python3
"""Run owned DOS code under the installed strict snap (or a native rehearsal)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import yaml
from validation import require, validate_metadata

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--binary', type=Path, help='Native rehearsal only')
args = parser.parse_args()
repo = Path(__file__).resolve().parents[1]
recipe = yaml.safe_load((repo / 'snap/snapcraft.yaml').read_text())
command = [str(args.binary.resolve())] if args.binary else ['snap', 'run', 'emu2']
evidence = Path('test-results').resolve()
evidence.mkdir(exist_ok=True)
report = {'passed': False, 'runner': 'native rehearsal' if args.binary else 'strict installed snap', 'checks': []}
base_env = {k: v for k, v in os.environ.items() if not k.startswith('EMU2_')}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


try:
    if not args.binary:
        root = Path('/snap/emu2/current')
        meta = yaml.safe_load((root / 'meta/snap.yaml').read_text())
        validate_metadata(meta, recipe)
        source = (root / 'usr/share/emu2/source-commit').read_text().strip()
        require(source == recipe['parts']['emu2']['source-commit'], 'installed source commit differs from recipe')
        report.update(source_commit=source, version=meta['version'], binary_sha256=sha(root / 'emu2'))
        report['checks'].append({'name': 'installed metadata and source identity'})
    fixture = repo / 'scripts/fixtures/probe.S'
    report['fixture_source_sha256'] = sha(fixture)
    with tempfile.TemporaryDirectory(prefix='emu2-test-', dir=Path.home()) as tmp:
        work = Path(tmp)
        # GNU binutils emits a headerless DOS COM image starting at offset 100h.
        subprocess.run(['as', '--32', '-o', str(work / 'probe.o'), str(fixture)], check=True)
        subprocess.run(['ld', '-m', 'elf_i386', '-Ttext', '0x100', '--oformat', 'binary', '-o', str(work / 'PROBE.COM'), str(work / 'probe.o')], check=True)
        report['fixture_com_sha256'] = sha(work / 'PROBE.COM')
        (evidence / 'PROBE.COM').write_bytes((work / 'PROBE.COM').read_bytes())
        env = dict(base_env, EMU2_DRIVE_C=str(work), EMU2_DEFAULT_DRIVE='C', EMU2_CWD='C:\\')

        def run(name, flags, expected_exit=0):
            p = subprocess.run(command + flags, cwd=work, env=env, input=b'', capture_output=True, timeout=15)
            (evidence / f'{name}.stdout').write_bytes(p.stdout)
            (evidence / f'{name}.stderr').write_bytes(p.stderr)
            report['checks'].append({'name': name, 'exit': p.returncode, 'expected_exit': expected_exit})
            require(p.returncode == expected_exit, f'{name}: exit {p.returncode}, expected {expected_exit}: {p.stderr!r}')
            return p.stdout + p.stderr

        help_text = run('help', ['-h'])
        require(b'emu2' in help_text.lower() and b'Usage' in help_text, f'unexpected help: {help_text!r}')
        for label, operands in [('first', b'\x06\x07'), ('reopen', b'\x07\x06')]:
            (work / 'INPUT.BIN').write_bytes(operands)
            require(run(label, ['PROBE.COM']) == b'42\r\n', f'{label}: unexpected DOS output')
            require((work / 'output.txt').read_bytes() == b'42\r\n', f'{label}: incorrect output file bytes')
            (evidence / f'{label}-OUTPUT.TXT').write_bytes((work / 'output.txt').read_bytes())
            (work / 'output.txt').unlink()
        (work / 'INPUT.BIN').write_bytes(b'\x05\x07')
        require(run('wrong-product', ['PROBE.COM'], 11) == b'', 'wrong-product: unexpected output')
        require(not (work / 'output.txt').exists(), 'invalid input created an output file')
        (work / 'INPUT.BIN').write_bytes(b'\x06')
        require(run('short-input', ['PROBE.COM'], 11) == b'', 'short-input: unexpected output')
        require(not (work / 'output.txt').exists(), 'invalid input created an output file')
        (work / 'INPUT.BIN').unlink()
        require(run('missing-input', ['PROBE.COM'], 12) == b'', 'missing-input: unexpected output')
        require(not (work / 'output.txt').exists(), 'invalid input created an output file')
        missing = run('missing-program', ['MISSING.COM'], 1)
        require(b'MISSING.COM' in missing, f'missing program diagnostic: {missing!r}')
    report['passed'] = True
finally:
    (evidence / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
print('Emu2 DOS arithmetic, file I/O, reopen and failure-status checks passed')
