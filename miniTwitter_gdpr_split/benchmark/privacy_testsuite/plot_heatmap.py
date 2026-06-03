#!/usr/bin/env python3
"""
Parse benchmark server logs and plot per-scenario heatmaps.

Layout: one row per scenario, three columns:
  1. Events SENT to enforcer(s) per batch_id
  2. Enforcement ACTIONS (cause/suppress) per batch_id
  3. Signed cause(+) / suppress(-) score by event type (summed over scenario)

Within panels 1 & 2:
  x = batch_id (normalised to 0 per run)
  y = enforcer count
  heat = # unique (event_name, args) entries at that batch_id

Deduplication: same event+args from multiple enforcers at the same batch = 1.
Only the latest log per (scenario, enforcer_count) is used.

Usage:
  python plot_heatmap.py logs/multi_runs/
  python plot_heatmap.py logs/multi_runs/ -o out.png
"""

import argparse
import ast
import re
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

# ── regexes ──────────────────────────────────────────────────────────────

_COUNT_RE  = re.compile(r'\[MultiPDP\] Starting (\d+) enforcer\(s\)')
_SINGLE_RE = re.compile(r'\[EnfGuard\] Parsed signature')
_WRITER_RE = re.compile(
    r'\[writer\[([^\]]+)\]\].*?Sent(?:\s+\[batch=(\d+)\])?:\s*@(\d+)\s+(.+?);?\s*(?:\x1b\[0m)?$'
)
_READER_RE = re.compile(
    r'\[reader\[([^\]]+)\]\].*?Received(?:\s+\[batch=(\d+)\])?:\s*(\{.+\})\s*(?:\x1b\[0m)?$'
)
_EVENT_RE  = re.compile(r'(\w+)\(([^)]*)\)')
_FNAME_RE  = re.compile(r'^(\d{8}_\d{6})_(.+)\.log$')

_KNOWN_POLICIES = {'split', 'minitwit_gdpr', 'baseline', 'uninstrumented'}

# ── ID normalisation ─────────────────────────────────────────────────────

_ID_RE   = re.compile(r'\b([A-Za-z]\w*):([A-Za-z0-9_-]{1,})\b')
_USER_RE = re.compile(r'\b([a-z]+)\d+\b')

def _normalise_ids(s: str) -> str:
    s = _ID_RE.sub(lambda m: f'{m.group(1)}:<id>', s)
    s = _USER_RE.sub(lambda m: f'{m.group(1)}<id>', s)
    return s

def _fmt_args(args_str: str, max_per_arg: int = 5) -> str:
    """First arg in full, rest truncated individually."""
    try:
        tup = ast.literal_eval(args_str)
        parts = []
        for i, a in enumerate(tup):
            s = _normalise_ids(str(a))
            if i == 0:
                parts.append(s)
            else:
                parts.append(s if len(s) <= max_per_arg else s[:max_per_arg - 1] + '…')
        return '(' + ', '.join(parts) + ')'
    except Exception:
        s = _normalise_ids(args_str)
        return s if len(s) <= 30 else s[:29] + '…'

# ── helpers ───────────────────────────────────────────────────────────────

def _enforcer_count(text: str) -> int | None:
    m = _COUNT_RE.search(text)
    if m:
        return int(m.group(1))
    if _SINGLE_RE.search(text):
        return 1
    return None


def _scenario_name(tag: str) -> str:
    parts = tag.rsplit('_', 1)
    if len(parts) == 2 and parts[1] in _KNOWN_POLICIES:
        return parts[0]
    parts = tag.rsplit('_', 2)
    if len(parts) == 3 and f'{parts[1]}_{parts[2]}' in _KNOWN_POLICIES:
        return parts[0]
    return tag


# ── log parsing ───────────────────────────────────────────────────────────

def parse_log(path: Path):
    text = path.read_text(errors='replace')
    count = _enforcer_count(text)
    if count is None:
        return None, None, None

    sent: set[tuple] = set()
    enforced: set[tuple] = set()

    for line in text.splitlines():
        m = _WRITER_RE.search(line)
        if m:
            batch_id = int(m.group(2)) if m.group(2) else None
            if batch_id is None:
                continue
            for ev_name, ev_args in _EVENT_RE.findall(m.group(4)):
                if ev_name != 'tick':
                    sent.add((batch_id, ev_name, ev_args.strip()))
            continue

        m = _READER_RE.search(line)
        if not m:
            continue
        batch_id = int(m.group(2)) if m.group(2) else None
        if batch_id is None:
            continue
        try:
            msg = ast.literal_eval(m.group(3).strip())
        except (ValueError, SyntaxError):
            continue
        for ev in msg.get('cause', []):
            enforced.add((batch_id, 'cause', ev.get('name', '?'),
                          str(tuple(ev.get('args', [])))))
        for ev in msg.get('suppress', []):
            enforced.add((batch_id, 'suppress', ev.get('name', '?'),
                          str(tuple(ev.get('args', [])))))

    return count, sent, enforced


# ── file selection ────────────────────────────────────────────────────────

def collect_paths(inputs: list[str]) -> list[Path]:
    paths = []
    for inp in inputs:
        p = Path(inp)
        if p.is_dir():
            paths.extend(sorted(p.glob('*.log')))
        elif p.is_file():
            paths.append(p)
    return paths


def latest_logs(paths: list[Path]):
    best: dict[tuple, tuple] = {}
    for p in paths:
        m = _FNAME_RE.match(p.name)
        ts_str       = m.group(1) if m else p.stem[:15]
        tag          = m.group(2) if m else p.stem
        scenario     = _scenario_name(tag)
        count, sent, enforced = parse_log(p)
        if count is None:
            continue
        key = (scenario, count)
        if key not in best or ts_str > best[key][0]:
            best[key] = (ts_str, count, sent or set(), enforced or set())

    result: dict[str, dict[int, tuple]] = defaultdict(dict)
    for (scenario, count), (_, count, sent, enforced) in best.items():
        result[scenario][count] = (sent, enforced)
    return result


# ── matrix building ───────────────────────────────────────────────────────

def _count_per_batch(evset: set, key_fn) -> dict[int, int]:
    buckets: dict[int, set] = defaultdict(set)
    for entry in evset:
        buckets[entry[0]].add(key_fn(entry))
    return {b: len(s) for b, s in buckets.items()}


def build_panel(scenario_data: dict[int, tuple], field: int, key_fn):
    counts = sorted(scenario_data.keys())
    per_count: dict[int, dict[int, int]] = {}
    for c in counts:
        evset = scenario_data[c][field]
        raw = _count_per_batch(evset, key_fn)
        if raw:
            offset = min(raw.keys())
            per_count[c] = {k - offset: v for k, v in raw.items()}
        else:
            per_count[c] = {}

    all_b = sorted({b for d in per_count.values() for b in d})
    if not all_b:
        return [], counts, np.zeros((len(counts), 0))

    b_idx = {b: i for i, b in enumerate(all_b)}
    mat = np.zeros((len(counts), len(all_b)), dtype=float)
    for row, c in enumerate(counts):
        for b, cnt in per_count[c].items():
            mat[row][b_idx[b]] = cnt
    return all_b, counts, mat


def build_event_summary(scenario_data: dict[int, tuple]):
    counts = sorted(scenario_data.keys())
    per_count: dict[int, dict[str, float]] = {}
    for c in counts:
        enforced = scenario_data[c][1]
        scores: dict[str, float] = defaultdict(float)
        for (batch_id, kind, name, args) in enforced:
            label = f'{name}{_fmt_args(args)}' if args else name
            scores[label] += 1.0 if kind == 'cause' else -1.0
        per_count[c] = dict(scores)

    all_events = sorted({ev for d in per_count.values() for ev in d})
    if not all_events:
        return [], counts, np.zeros((len(counts), 0))

    ev_idx = {ev: i for i, ev in enumerate(all_events)}
    mat = np.zeros((len(counts), len(all_events)), dtype=float)
    for row, c in enumerate(counts):
        for ev, score in per_count[c].items():
            mat[row][ev_idx[ev]] = score
    return all_events, counts, mat


# ── plotting ──────────────────────────────────────────────────────────────

def _draw_heatmap(ax, mat, x_labels, counts, title, cmap, colorbar_label):
    vmax = max(1.0, mat.max()) if mat.size else 1.0
    if not mat.size:
        ax.set_visible(False)
        return
    im = ax.imshow(mat, aspect='auto', cmap=cmap, interpolation='nearest',
                   vmin=0, vmax=vmax)
    ax.set_title(title, fontsize=9, fontweight='bold')
    ax.set_xlabel('Batch ID', fontsize=8)
    ax.set_ylabel('# enforcers', fontsize=8)
    ax.set_yticks(range(len(counts)))
    ax.set_yticklabels([str(c) for c in counts], fontsize=8)
    if x_labels:
        step = max(1, len(x_labels) // 10)
        pos  = list(range(0, len(x_labels), step))
        ax.set_xticks(pos)
        ax.set_xticklabels([str(x_labels[i]) for i in pos],
                            rotation=45, ha='right', fontsize=7)
    plt.colorbar(im, ax=ax, label=colorbar_label, shrink=0.7)


def plot(data: dict[str, dict[int, tuple]], output: str | None = None):
    scenarios = sorted(data.keys())
    n = len(scenarios)
    if n == 0:
        print("No data to plot.")
        return

    all_counts = sorted({c for sc in data.values() for c in sc})
    row_h = 5.0
    fig, axes = plt.subplots(n, 3, figsize=(20, n * row_h), squeeze=False)
    fig.subplots_adjust(hspace=1.2)

    for row, sc in enumerate(scenarios):
        sc_data = data[sc]

        b_s, counts_s, mat_s = build_panel(sc_data, 0, lambda e: (e[1], e[2]))
        b_e, counts_e, mat_e = build_panel(sc_data, 1, lambda e: (e[1], e[2], e[3]))

        all_sc_b = sorted(set(b_s) | set(b_e))
        if all_sc_b:
            all_sc_b = list(range(min(all_sc_b), max(all_sc_b) + 1))
        b_idx = {b: i for i, b in enumerate(all_sc_b)}
        n_b = len(all_sc_b)

        def expand(mat, b_list, counts):
            out = np.zeros((len(all_counts), n_b), dtype=float)
            for i, c in enumerate(counts):
                r = all_counts.index(c)
                for col, b in enumerate(b_list):
                    if b in b_idx and mat.size:
                        out[r][b_idx[b]] = mat[i][col]
            return out

        mat_s = expand(mat_s, b_s, counts_s)
        mat_e = expand(mat_e, b_e, counts_e)

        _draw_heatmap(axes[row, 0], mat_s, all_sc_b, all_counts,
                      f'{sc}\nSent events (excl. ticks)', 'Blues', '# events')
        _draw_heatmap(axes[row, 1], mat_e, all_sc_b, all_counts,
                      f'{sc}\nEnforcement actions', 'YlOrRd', '# actions')

        ev_names, ev_counts, mat_ev = build_event_summary(sc_data)

        def expand_ev(mat, counts):
            out = np.zeros((len(all_counts), mat.shape[1] if mat.size else 0), dtype=float)
            for i, c in enumerate(counts):
                r = all_counts.index(c)
                if mat.size:
                    out[r] = mat[i]
            return out

        mat_ev = expand_ev(mat_ev, ev_counts)
        ax3 = axes[row, 2]
        if mat_ev.size and ev_names:
            vabs = max(1.0, np.abs(mat_ev).max())
            im3 = ax3.imshow(mat_ev, aspect='auto', cmap='RdBu',
                             interpolation='nearest', vmin=-vabs, vmax=vabs)
            ax3.set_title(f'{sc}\nCause (+) / Suppress (−) by event type',
                          fontsize=9, fontweight='bold')
            ax3.set_xlabel('Event type', fontsize=8)
            ax3.set_ylabel('# enforcers', fontsize=8)
            ax3.set_yticks(range(len(all_counts)))
            ax3.set_yticklabels([str(c) for c in all_counts], fontsize=8)
            ax3.set_xticks(range(len(ev_names)))
            ax3.set_xticklabels(ev_names, rotation=45, ha='right', fontsize=7)
            plt.colorbar(im3, ax=ax3, label='score (+cause / −suppress)', shrink=0.7)
        else:
            ax3.set_visible(False)

    fig.suptitle('Enforcement overview per scenario\n'
                 '(x = batch_id, normalised to 0; deduplicated across enforcers)',
                 fontsize=12, fontweight='bold', y=1.01)

    if output:
        plt.savefig(output, dpi=150, bbox_inches='tight')
        print(f"Saved → {output}")
    else:
        plt.show()


# ── main ─────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('paths', nargs='+',
                        help='Log files or directories containing .log files')
    parser.add_argument('-o', '--output', default=None,
                        help='Output image file. Omit to show interactively.')
    args = parser.parse_args()

    paths = collect_paths(args.paths)
    if not paths:
        print("No log files found.", file=sys.stderr)
        sys.exit(1)

    data = latest_logs(paths)
    if not data:
        print("No recognisable logs found.", file=sys.stderr)
        sys.exit(1)

    for sc in sorted(data):
        for c in sorted(data[sc]):
            ns = len(data[sc][c][0])
            ne = len(data[sc][c][1])
            print(f"  {sc} | {c} enforcer{'s' if c != 1 else ''}: "
                  f"{ns} sent, {ne} enforcement actions")

    plot(data, output=args.output)


if __name__ == '__main__':
    main()
