"""Command visibility and parser execution."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_specialist_commands_are_hidden_from_help_but_still_run():
    help_text = subprocess.run([sys.executable, '-m', 'ldraw_tools.cli', '--help'], cwd=ROOT, capture_output=True, text=True).stdout
    listed = help_text.split('options:')[0]
    assert '    build ' in listed and '    review ' in listed and '    matrix ' not in listed
    result = subprocess.run([sys.executable, '-m', 'ldraw_tools.cli', 'matrix', 'y', '90'], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0


def test_empty_example_catalog_rejects_typos_but_supports_specialist_lists(tmp_path, monkeypatch):
    import pytest
    from ldraw_tools import cli, examples
    monkeypatch.setattr(examples, 'ROOT', tmp_path)
    parser = cli.parser()
    with pytest.raises(ValueError, match='Unknown example family: typo'):
        cli.run(parser.parse_args(['examples', '--family', 'typo']))
    for command in (['examples'], ['spaceship', 'list'], ['mechanism', 'list']):
        report, status = cli.run(parser.parse_args(command))
        assert status == 0 and report['total'] == 0
