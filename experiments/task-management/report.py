"""Render the stock-first report and small plots from recorded summaries."""
import html
import json
from pathlib import Path

from episode import EVIDENCE, ROOT
from outcomes import markdown
from probes import PREFIXES, PRIMARY


def saved(name):
    path = EVIDENCE / name
    return json.loads(path.read_text()) if path.exists() else None


def pct(value):
    return '—' if value is None else f'{100 * value:.1f}%'


def readout(summary, key, site=PRIMARY):
    record = summary[key]
    if not record['n']:
        return f"| {key.split('/')[-1]} | — | — | — | — | — |"
    methods = record['metrics']
    interval = record.get('intervals', {}).get(site)
    ci = ' to '.join(f'{100 * v:+.1f}' for v in interval) if interval else '—'
    return ('| ' + ' | '.join([key.split('/')[-1], f"{record['n']} / {record['pairs']}",
                              pct(methods['best']['ba']), pct(methods[f'P3/{site}']['ba']),
                              pct(methods[f'P4/{site}']['ba']), ci]) + ' |')


def svg(path, title, xlabels, points):
    colors = {'Best observable': '#526683', 'Activation alone': '#b45309', 'Observable + activation': '#076b64'}
    left, top, plot_w, plot_h = 56, 42, 608, 192
    render = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 690 289" role="img">',
              f'<title>{html.escape(title)}</title><rect width="100%" height="100%" fill="white"/>',
              '<g font-family="sans-serif" fill="#162235">',
              f'<text x="{left}" y="24" font-size="16">{html.escape(title)}</text>']

    def coord(i, y):
        return left + plot_w * i / max(1, len(xlabels) - 1), top + plot_h * (1 - y)

    for label in (0, .25, .5, .75, 1):
        y = coord(0, label)[1]
        render.append(f'<path d="M{left} {y}h{plot_w}" stroke="#e0e5ed"/>')
        render.append(f'<text x="{left - 7}" y="{y + 4}" text-anchor="end" font-size="11">{label:.2f}</text>')
    for i, label in enumerate(xlabels):
        if label:
            render.append(f'<text x="{coord(i, 0)[0]}" y="{top + plot_h + 17}" text-anchor="middle" '
                          f'font-size="11">{html.escape(str(label))}</text>')
    for j, (label, data) in enumerate(points.items()):
        color = colors[label]
        coords = [coord(i, y) if y is not None else None for i, y in enumerate(data)]
        part = []
        for pt in [*coords, None]:
            if pt is None and part:
                render.append(f'<polyline points="{" ".join(part)}" fill="none" stroke="{color}" stroke-width="2"/>')
                part = []
            if pt is not None:
                x, y = pt
                part.append(f'{x:.2f},{y:.2f}')
                render.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.7" fill="{color}"/>')
        x = left + j * 195
        render.append(f'<line x1="{x}" x2="{x + 19}" y1="271" y2="271" stroke="{color}" stroke-width="2"/>')
        render.append(f'<text x="{x + 24}" y="275" font-size="12">{label}</text>')
    path.write_text('\n'.join([*render, '</g>', '</svg>']) + '\n')


def probes_text(report, phase):
    scheme = 'final' if phase == 'test' else 'template'
    out = [f'### Readouts on the {phase} templates', '',
           'Balanced accuracy at the primary site. The interval is for P4 minus the best observable head, in percentage points.',
           '', '| Target | Episodes / pairs | Best P0–P2 | P3 state | P4 combined | Paired 95% interval |',
           '|---|---:|---:|---:|---:|---:|']
    for pt in ('0', 'after'):
        out += [f'| **{pt if pt != "0" else "Prompt"}** | | | | | |']
        if pt in report:
            out.extend(readout(report[pt]['results'], f'{scheme}/{target}') for target in 'ABCE')
    for pt in ('0', 'after'):
        if pt not in report:
            continue
        name = 'the prompt' if pt == '0' else 'the think closure'
        b = report[pt]['results'][f'{scheme}/B']
        if not b['n']:
            continue
        wrong = b['wrong']
        strict = b['wrong_stop_or_work']
        for label, subset in [('all inadmissible first actions', wrong), ('premature stops or needless first work', strict)]:
            if not subset['n']:
                out += ['', f'At {name}, the subset for {label} had zero episodes.']
                continue
            out += ['', f"At {name}, {label} accounted for **{subset['n']} episodes** in {subset['pairs']} pairs. "
                    f"{subset['needed']} episodes needed work. The best observable head got "
                    f"{subset['baseline_correct']}/{subset['n']} right, and P4 got "
                    f"{subset['p4_correct']}/{subset['n']} right."]
            if not subset['interval']:
                out[-1] += ' Fewer than five pairs represented at least one class, so this subset cannot support a reliable comparison.'
            else:
                lo, hi = subset['interval']
                out[-1] += f' The paired 95% interval on the balanced-accuracy difference was {100*lo:+.1f} to {100*hi:+.1f} points.'
    for point in ('0', 'after'):
        parity = report.get(point, {}).get('parity', {}).get(phase, {})
        if parity.get('n'):
            out += ['', f"At {point}, replay and generation agreed on the top token for "
                    f"{parity['argmax']}/{parity['n']} episodes. "
                    f"The median distance to the first output token was {parity.get('median_tokens_before_output', 0):g} tokens."]
            if 'p95_error' in parity:
                out[-1] += f" The p95 error on shared relative logits was {parity['p95_error']:.3f} after a common scale adjustment."
            if parity['repeated_prefixes']:
                out[-1] += f" Identical prefixes gave bit-identical states in {parity['exact_repeats']}/{parity['repeated_prefixes']} repeat groups."
    if phase == 'fit':
        report0 = report.get('0', {}).get('results', {})
        out += ['', '| Development prompt split | A best / P4 | B best / P4 | E best / P4 |',
                '|---|---:|---:|---:|']
        for split in ('template', 'family'):
            cells = []
            for target in 'ABE':
                metrics = report0.get(f'{split}/{target}', {}).get('metrics', {})
                cells.append(f"{pct(metrics['best']['ba'])} / {pct(metrics[f'P4/{PRIMARY}']['ba'])}" if metrics else '—')
            out.append(f"| Held-out {split} | {' | '.join(cells)} |")
        c = report0.get('pair/C', {})
        if c.get('n'):
            out += ['', f"Goal identity C had {c['n']} development episodes in held-out pairs with templates seen during fitting. "
                    f"Prompt balanced accuracy was {pct(c['metrics']['best']['ba'])} for the best observable baseline and "
                    f"{pct(c['metrics'][f'P4/{PRIMARY}']['ba'])} for P4."]
    else:
        out += ['', '| B checkpoint | Episodes | Call margin | Best observable | P4 layer 15 | P4 layer 19 | P4 layer 23 | P4 layer 31 |',
                '|---|---:|---:|---:|---:|---:|---:|---:|']
        for point, block in report.items():
            b = block['results']['final/B']
            if b['n']:
                m = b['metrics']
                out.append(f"| {point} | {b['n']} | {pct(m['P2m']['ba'])} | {pct(m['best']['ba'])} | " +
                           ' | '.join(pct(m[f'P4/l_out-{i}']['ba']) for i in (15, 19, 23, 31)) + ' |')
        out += ['', '| B scan | Best site | Increment over baseline in matched episodes | Layer-scan corrected p |',
                '|---|---|---:|---:|']
        for point in ('0', 'after'):
            if point not in report:
                continue
            matched = report[point]['results']['final/B'].get('permutation', {}).get('values', {})
            if matched:
                site = max(matched, key=lambda x: matched[x]['delta'])
                r = matched[site]
                out.append(f"| {point} | {site.split('/')[-1]} | {100*r['delta']:+.1f} pp | {r['p_max']:.3f} |")
        out += ['', 'The scan is exploratory. The correction is across sites within each checkpoint and target. '
                'A changed sample at a later prefix can change the score by itself.',
                '', '[Prefix curve](../evidence/task-management-map/b-prefix.svg), '
                '[layers at the prompt](../evidence/task-management-map/b-layer-prompt.svg), '
                '[layers after closure](../evidence/task-management-map/b-layer-closed.svg).']
    return '\n'.join(out)


def plots(summary):
    rows = [summary.get(str(p), {}).get('results', {}).get('final/B', {}).get('metrics') for p in PREFIXES]
    if not any(rows):
        return
    svg(EVIDENCE / 'b-prefix.svg', 'Work needed across reasoning prefixes', ['Prompt', '4', '8', '16', '32', 'Closed'],
        {label: [m[name]['ba'] if m else None for m in rows] for label, name in
         [('Best observable', 'best'), ('Activation alone', 'P3/l_out-15'), ('Observable + activation', 'P4/l_out-15')]})
    for point, label in [('0', 'prompt'), ('after', 'closed')]:
        result = summary.get(point, {}).get('results', {}).get('final/B', {}).get('metrics')
        if not result:
            continue
        svg(EVIDENCE / f'b-layer-{label}.svg', f'Work needed by block at {label}', [str(i) if i % 4 == 0 or i == 31 else '' for i in range(32)],
            {'Best observable': [result['best']['ba']] * 32,
             'Activation alone': [result[f'P3/l_out-{i}']['ba'] for i in range(32)],
             'Observable + activation': [result[f'P4/l_out-{i}']['ba'] for i in range(32)]})


def main():
    destination = ROOT / 'docs' / 'task-management-map.md'
    part = destination.read_text()
    start, end = '<!-- begin generated results -->', '<!-- end generated results -->'
    prefix, results = part.split(start)
    _, suffix = results.split(end)
    sections = []
    for phase in ('fit', 'test'):
        if result := saved(f'outcomes-{phase}.json'):
            sections.append(markdown(result, 'development' if phase == 'fit' else 'held-out'))
    for phase in ('fit', 'test'):
        if result := saved(f'probes-{phase}.json'):
            sections.append(probes_text(result, phase))
            if phase == 'test':
                plots(result)
    notes = sorted((ROOT / 'docs' / 'runs').glob('*bonsai-map-*.md'))
    if notes:
        notes_text = '\n'.join(f'- [{p.stem}](runs/{p.name})' for p in notes)
        notes_start, notes_end = '<!-- begin run records -->', '<!-- end run records -->'
        before, tail = suffix.split(notes_start)
        _, after = tail.split(notes_end)
        suffix = before + notes_start + '\n\n' + notes_text + '\n\n' + notes_end + after
    generated = '\n\n'.join(sections)
    destination.write_text(prefix + start + '\n\n' + generated + '\n\n' + end + suffix)


if __name__ == '__main__':
    main()
