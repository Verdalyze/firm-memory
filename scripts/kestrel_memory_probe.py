"""Offline development probe for exemplar crowding. Inputs are synthetic graded rows."""
from firm_memory.standard import exemplars_for, rules_from


def probe(copies):
    def edit(matter, title, score):
        return dict(matter=matter, deliverable='Board', from_slide=2, kind='title',
                    pattern='title: lengthened', before='Revenue', after=title, grade=score)
    main = edit('A', 'Revenue by business line', 1)
    other = edit('B', 'Revenue by branch', .9)
    rows = [main, other] + [dict(main) for _ in range(copies)]
    distinct = list({(e['matter'], e['deliverable'], e['from_slide'], e['before'], e['after']): e
                     for e in rows}.values())
    for name, history in [('current', rows), ('distinct', distinct)]:
        rules = rules_from(history, [])
        examples = exemplars_for(rules, history, lambda text: text)
        yield name, copies, rules[0]['matters'], rules[0]['sum_grade'], len({e['after'] for e in examples})


if __name__ == '__main__':
    for count in (0, 5, 20):
        for result in probe(count):
            print(*result)
