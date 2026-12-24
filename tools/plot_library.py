#!/usr/bin/env python3
"""Draw the library map with the dock, the desk and every book's pickup pose.

With --trajectory, also draw a recorded run (CSV of t,x,y in the map frame),
as the CI simulation job does after it fetches a book.

Usage:
    python3 tools/plot_library.py --out docs/assets/library_map.png
    python3 tools/plot_library.py --trajectory run.csv --out run.png --title "..."
"""
import argparse
import csv
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import yaml  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'ros2_ws', 'src')


def read_pgm(path):
    with open(path, 'rb') as f:
        data = f.read()
    lines = data.split(b'\n', 4)
    w, h = (int(v) for v in lines[2].split())
    px = lines[4]
    return [[px[j * w + i] for i in range(w)] for j in range(h)], w, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--trajectory')
    ap.add_argument('--title', default='The library: map, dock, desk and book pickup poses')
    a = ap.parse_args()

    with open(os.path.join(SRC, 'library_robot_bringup', 'maps', 'library_map.yaml')) as f:
        meta = yaml.safe_load(f)
    img, w, h = read_pgm(os.path.join(SRC, 'library_robot_bringup', 'maps', meta['image']))
    with open(os.path.join(SRC, 'library_robot_mission', 'config', 'books.yaml')) as f:
        cat = yaml.safe_load(f)

    x0, y0, r = meta['origin'][0], meta['origin'][1], meta['resolution']
    fig, ax = plt.subplots(figsize=(10, 7.6), dpi=110)
    fig.patch.set_facecolor('#0e3d91')
    ax.set_facecolor('#0e3d91')
    cmap = matplotlib.colors.ListedColormap(['#071f4d', '#16408a', '#dfe8fb'])
    grid = [[0 if v == 0 else (2 if v == 254 else 1) for v in row] for row in img]
    ax.imshow(grid, cmap=cmap, vmin=0, vmax=2, interpolation='nearest',
              extent=(x0, x0 + w * r, y0, y0 + h * r))

    def arrow(p, color, size=0.32):
        ax.annotate('', xy=(p['x'] + size * math.cos(p['yaw']), p['y'] + size * math.sin(p['yaw'])),
                    xytext=(p['x'], p['y']),
                    arrowprops=dict(arrowstyle='-|>', color=color, lw=2))
        ax.plot(p['x'], p['y'], 'o', color=color, ms=7, mec='#071f4d')

    if a.trajectory:
        xs, ys = [], []
        with open(a.trajectory) as f:
            for row in csv.DictReader(f):
                xs.append(float(row['x']))
                ys.append(float(row['y']))
        ax.plot(xs, ys, '-', color='#7fe0ff', lw=2.2, label='robot (map frame, from TF)')
        ax.legend(loc='upper right', facecolor='#071f4d', labelcolor='#f1f5ff', framealpha=.9)

    for key, color, ink in (('dock', '#3ddc84', '#147a3f'), ('desk', '#ff6b6b', '#b8312f')):
        arrow(cat[key], color)
        ax.text(cat[key]['x'] + 0.2, cat[key]['y'] - 0.42, cat[key]['name'], color=ink,
                fontsize=10, fontweight='bold')
    for book_id, b in cat['books'].items():
        arrow(b, '#ffd23f')
        ax.text(b['x'] + 0.12, b['y'] + (0.16 if b['yaw'] < 0 else -0.3), book_id,
                color='#7a4f00', fontsize=8.5)
    for name, (x, y) in {'shelf A': (5.5, 2.12), 'shelf B': (5.5, 3.62),
                         'shelf C': (5.5, 5.12)}.items():
        ax.text(x, y, name, color='#bccbee', fontsize=8, ha='center', va='center')

    ax.set_xlim(-0.4, 10.4)
    ax.set_ylim(-0.4, 7.4)
    ax.set_aspect('equal')
    ax.tick_params(colors='#bccbee')
    for s in ax.spines.values():
        s.set_color('#bccbee')
    ax.set_xlabel('x (m)', color='#bccbee')
    ax.set_ylabel('y (m)', color='#bccbee')
    ax.set_title(a.title, color='#f1f5ff', fontsize=13, loc='left')
    fig.tight_layout()
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    print('wrote', a.out)


if __name__ == '__main__':
    main()
