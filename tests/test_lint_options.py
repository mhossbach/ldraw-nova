"""User-facing opt-ins are independent of validation and never change the built MPD."""
import json
import subprocess
import sys

import pytest

from ldraw_tools.cli import parser
from ldraw_tools.common import ROOT
from test_design_lint import plan_file, row, section


def cli(*args):
    p = subprocess.run([sys.executable, '-m', 'ldraw_tools.cli', *map(str, args)],
                       cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0, (p.stdout, p.stderr)
    return json.loads(p.stdout)


def test_lint_flags_report_only(tmp_path, official):
    plan = plan_file(tmp_path/'stack.json', section([[row(str(i), '3023b', [0, -8*i, 0]) for i in range(3)]]))
    original = plan.read_bytes()
    flags = ['--catalogue', '--stacks', '--cantilever-index', '0']
    report = cli('lint', plan, *flags)
    assert report['validation']['checks_passed'] and 'cantilever' in report
    assert report['rules']['design.merge-stack'] == {'conditional': 1}
    assert report['rules']['design.merge-catalogue'] == {}
    assert report['optimization']['parts_saved'] == 2
    outputs = [tmp_path/'with.mpd', tmp_path/'without.mpd']
    summary = cli('build', plan, '--output', outputs[0], *flags)
    compact = summary['lint']
    assert compact['cantilever_outcomes'] == report['cantilever']['outcomes']
    assert compact['optimization']['conditional_parts_saved'] == compact['optimization']['parts_saved'] == 2
    disabled = cli('build', plan, '--output', outputs[1], '--no-lint', *flags)
    assert 'lint' not in disabled and disabled['written']
    assert outputs[0].read_bytes() == outputs[1].read_bytes() and plan.read_bytes() == original


def test_index_is_a_nonnegative_occurrence():
    with pytest.raises(SystemExit):
        parser().parse_args(['lint', 'model.mpd', '--cantilever-index', '-1'])
