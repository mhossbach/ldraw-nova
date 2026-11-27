"""Operator only. Emit long-form CSV for all eight planned slots; no combined score."""
import argparse
import csv
import json
import sys
from pathlib import Path

from reference_pilot import schedule


def rows(results):
    freeze = results/'freeze.json'
    if freeze.exists() and json.loads(freeze.read_bytes()).get('protocol') == 'pi-oauth-v1':
        from pi_pilot import jobs
        planned = jobs()
    else:
        planned = schedule()
    for job in planned:
        folder = results / f"slot-{job['slot']:02d}"
        base = {k: job[k] for k in ('slot', 'repeat', 'case', 'arm')}
        runfile, scorefile = folder/'run.json', folder/'score.json'
        if not runfile.exists() or not scorefile.exists():
            yield dict(base, status='unscored_attempt' if folder.exists() else 'not_run')
            continue
        run, score = (json.loads(p.read_text()) for p in (runfile, scorefile))
        if any(run[k] != job[k] for k in ('slot', 'repeat', 'arm', 'revision', 'model', 'effort', 'target_sha256')):
            raise ValueError(f'Unexpected pilot identity for {folder}')
        cost, shape = score['cost'], score['shape']
        exact = cost.get('models') == [job['model']]
        done = run['status'] == 0 and cost.get('verdict') == 'DONE' and cost.get('is_error') is False
        base.update(done=done, model_verified=exact, usd=cost.get('usd'), seconds=run['seconds'],
                    process=run['status'], built=score['model']['checks_passed'], status=shape['status'])
        for kind in ('views', 'sensitivity'):
            for name, metrics in shape.get(kind, {}).items():
                yield dict(base, kind=kind, view=name, **{k:v for k,v in metrics.items() if k!='status'},
                           view_status=metrics['status'])
        if not shape.get('views'):
            yield base
        for station in shape.get('stations', []):
            yield dict(base, kind='station', **station)
        if score.get('rubric'):
            yield dict(base, kind='blind', **{k:score['rubric'][k] for k in (
                'identity', 'features', 'construction', 'finish', 'character', 'notes')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    data = list(rows(parser.parse_args().results))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(dict.fromkeys(k for row in data for k in row)))
    writer.writeheader(); writer.writerows(data)


if __name__ == '__main__':
    main()
