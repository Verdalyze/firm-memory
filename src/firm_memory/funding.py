"""Reconcile two dated sources and uses schedules without inserting a balancing item."""
import argparse
import csv
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

from .landscape import _clean
from .pipeline import _amount


def read(path):
    lines = {'use': {}, 'source': {}, 'equity': {}, 'total_sources': {}, 'total_uses': {}}
    seen = set()
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = csv.reader(stream, strict=True)
        header = next(rows, [])
        if len(header) != 4 or header[:2] != ['kind', 'line']:
            raise ValueError('Use kind,line,YYYY-MM-DD,YYYY-MM-DD')
        dates = header[2:]
        try:
            start, end = map(date.fromisoformat, dates)
        except ValueError:
            raise ValueError('Use calendar dates in YYYY-MM-DD format') from None
        if start >= end or dates != [start.isoformat(), end.isoformat()]:
            raise ValueError('Use two distinct YYYY-MM-DD dates in ascending order')
        for row in rows:
            if len(row) != 4:
                raise ValueError(f'Expected four fields on row {rows.line_num}')
            kind, label, a, b = map(_clean, row)
            if kind not in lines or not label or label.casefold() in seen:
                raise ValueError(f'Check kind and unique line label on row {rows.line_num}')
            seen.add(label.casefold())
            lines[kind][label] = (_amount(a), _amount(b))
    if not lines['use'] or any(len(lines[k]) != 1 for k in ('equity','total_sources','total_uses')):
        raise ValueError('Supply uses and exactly one each of equity, total_sources and total_uses')
    return dates, lines


def bridge(path, units):
    units = _clean(units)
    if not units:
        raise ValueError('Specify a shared currency and scale')
    dates, lines = read(path)
    equity_label, equity = next(iter(lines['equity'].items()))
    effects = {name: b-a for name, (a,b) in lines['use'].items()}
    effects.update({name: a-b for name, (a,b) in lines['source'].items()})
    change = equity[1] - equity[0]
    residual = change - sum(effects.values())
    scenarios = []
    balanced = residual == 0
    for i, day in enumerate(dates):
        def total(kind):
            return sum((values[i] for values in lines[kind].values()), Decimal(0))

        uses = total('use')
        other = total('source')
        sources = other + equity[i]
        checks = dict(sources_minus_uses=sources-uses,
                      sources_minus_reported=sources-total('total_sources'),
                      uses_minus_reported=uses-total('total_uses'))
        if not uses or any(checks.values()):
            balanced = False
        scenarios.append(dict(date=day, uses=uses, sources=sources, stated_equity=equity[i],
                              implied_equity=uses-other, **checks))
    return dict(units=units, equity_line=equity_label, scenarios=scenarios, effects=effects,
                equity_change=change, residual=residual, balanced=balanced)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    parser.add_argument('--units', required=True, help='Shared currency and scale, e.g. USD millions')
    args = parser.parse_args(argv)
    try:
        result = bridge(args.csv, args.units)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=str, indent=2))
    return 0 if result['balanced'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
