#!/usr/bin/python

# Mode C statistics and geographic distribution of the filtered CAT020 and CAT021 records
# input: jASTERIX client output with --print --print_indent -1
# output: Mode C (Flight Level) statistics per category, figure of the positions

import os
import sys
import json
import math
import argparse

from util.record_extractor import RecordExtractor
from util.common import find_value

# Mode C (Flight Level) per category
MODE_C_KEYS = {20: '090.Flight Level', 21: '145.Flight Level'}

# positions per category, first found is used
POSITION_KEYS = {20: [('041.Latitude', '041.Longitude')],
                 21: [('131.Latitude', '131.Longitude'), ('130.Latitude', '130.Longitude')]}

CAT_COLORS = {20: 'tab:blue', 21: 'tab:orange'}


# filter functions return True if record should be skipped
def filter_func(cat, record):
    # change this function to keep only the records of interest
    if cat not in MODE_C_KEYS:
        return True

    return False  # keeps all CAT020 and CAT021 records


class CategoryStatistics:
    def __init__(self, cat):
        self.cat = cat
        self.num_records = 0
        self.mode_c = []
        self.num_mode_c_missing = 0
        self.latitudes = []
        self.longitudes = []
        self.num_position_missing = 0

    def add(self, record):
        self.num_records += 1

        mode_c = find_value(MODE_C_KEYS[self.cat], record)
        if mode_c is None:
            self.num_mode_c_missing += 1
        else:
            self.mode_c.append(mode_c)

        for lat_key, lon_key in POSITION_KEYS[self.cat]:
            lat = find_value(lat_key, record)
            lon = find_value(lon_key, record)
            if lat is not None and lon is not None:
                self.latitudes.append(lat)
                self.longitudes.append(lon)
                return

        self.num_position_missing += 1

    def print_mode_c(self, num_bins):
        print('CAT{:03d}: {} records'.format(self.cat, self.num_records))
        print('  Mode C (Flight Level) [FL]:')
        print('    present: {}, missing: {}'.format(len(self.mode_c), self.num_mode_c_missing))

        if not self.mode_c:
            return

        min_v = min(self.mode_c)
        max_v = max(self.mode_c)
        print('    min: {:.2f}, max: {:.2f}'.format(min_v, max_v))

        values = sorted(set(self.mode_c))

        if len(values) <= num_bins * 2:  # few values: count per value
            labels = ['{:8.2f}'.format(value) for value in values]
            counts = [self.mode_c.count(value) for value in values]
        else:  # histogram with num_bins bins of equal width between min and max
            width = (max_v - min_v) / num_bins
            counts = [0] * num_bins
            for value in self.mode_c:
                counts[min(int((value - min_v) / width), num_bins - 1)] += 1
            labels = ['{:8.2f} to {:8.2f}'.format(min_v + index * width, min_v + (index + 1) * width)
                      for index in range(num_bins)]

        max_count = max(counts)
        print('    histogram:')
        for label, count in zip(labels, counts):
            bar = '#' * int(math.ceil(40 * count / max_count)) if count else ''
            print('      {}: {:8d} {}'.format(label, count, bar))

    def print_position(self):
        print('  Position: present {}, missing {}'.format(len(self.latitudes), self.num_position_missing))


# OpenStreetMap background, Web Mercator (EPSG:3857)

EARTH_RADIUS = 6378137.0
MERCATOR_MAX = math.pi * EARTH_RADIUS
OSM_TILE_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
OSM_USER_AGENT = 'jASTERIX-analyze-filtered_stats/1.0'


def to_mercator(lat, lon):
    x = EARTH_RADIUS * math.radians(lon)
    y = EARTH_RADIUS * math.log(math.tan(math.pi / 4 + math.radians(max(min(lat, 85.0), -85.0)) / 2))
    return x, y


def to_lat(y):
    return math.degrees(2 * math.atan(math.exp(y / EARTH_RADIUS)) - math.pi / 2)


def to_lon(x):
    return math.degrees(x / EARTH_RADIUS)


def tile_index(x, z):  # mercator coordinate to tile index, x and (inverted) y
    return int((x + MERCATOR_MAX) / (2 * MERCATOR_MAX) * 2 ** z)


def load_tile(z, x, y, cache_dir):
    import urllib.request
    import matplotlib.image as mpimg

    path = os.path.join(cache_dir, str(z), str(x), '{}.png'.format(y))

    if not os.path.isfile(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        request = urllib.request.Request(OSM_TILE_URL.format(z=z, x=x, y=y),
                                         headers={'User-Agent': OSM_USER_AGENT})
        with urllib.request.urlopen(request, timeout=10) as response:
            data = response.read()
        with open(path, 'wb') as f:
            f.write(data)

    return mpimg.imread(path)


def add_osm_background(ax, cache_dir, max_tiles, images):
    # adds the tiles for the current axis limits, removes the tiles in images before
    for image in images:
        image.remove()
    images.clear()

    ax.set_autoscale_on(False)  # tiles do not change the axis limits
    x_min, x_max = ax.get_xlim()
    y_min, y_max = ax.get_ylim()

    # highest zoom level with at most max_tiles tiles
    for z in range(18, -1, -1):
        tx_min, tx_max = tile_index(x_min, z), tile_index(x_max, z)
        ty_min, ty_max = tile_index(-y_max, z), tile_index(-y_min, z)  # tile y counts from north
        if (tx_max - tx_min + 1) * (ty_max - ty_min + 1) <= max_tiles:
            break

    size = 2 * MERCATOR_MAX / 2 ** z
    num_tiles = 2 ** z
    try:
        for tx in range(max(tx_min, 0), min(tx_max, num_tiles - 1) + 1):
            for ty in range(max(ty_min, 0), min(ty_max, num_tiles - 1) + 1):
                image = load_tile(z, tx, ty, cache_dir)
                left = -MERCATOR_MAX + tx * size
                top = MERCATOR_MAX - ty * size
                images.append(ax.imshow(image, extent=(left, left + size, top - size, top), zorder=0,
                                        interpolation='bilinear'))
    except Exception as e:
        print('warning: no OpenStreetMap background ({})'.format(e))
        return False

    return True


def plot_positions(statistics, filename, show, osm, cache_dir, max_tiles):
    import matplotlib
    if not show:
        matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    fig, ax = plt.subplots(figsize=(10, 8))

    for cat, stat in sorted(statistics.items()):
        if not stat.latitudes:
            continue
        xy = [to_mercator(lat, lon) for lat, lon in zip(stat.latitudes, stat.longitudes)]
        ax.scatter([v[0] for v in xy], [v[1] for v in xy], s=2, color=CAT_COLORS.get(cat), zorder=2,
                   label='CAT{:03d} ({} target reports)'.format(cat, len(xy)))

    # Web Mercator: equal distances in north and east direction, axis ranges are extended
    ax.set_aspect('equal', adjustable='datalim')
    ax.apply_aspect()

    images = []  # current OpenStreetMap tiles
    if osm and add_osm_background(ax, cache_dir, max_tiles, images):
        ax.text(0.99, 0.01, '(c) OpenStreetMap contributors', transform=ax.transAxes, ha='right', va='bottom',
                fontsize=8, zorder=3, bbox=dict(facecolor='white', alpha=0.7, edgecolor='none'))

        if show:  # new tiles after zoom or pan in the figure window
            timer = fig.canvas.new_timer(interval=300)
            timer.single_shot = True

            def refresh():
                add_osm_background(ax, cache_dir, max_tiles, images)
                fig.canvas.draw_idle()

            def limits_changed(axes):
                timer.stop()
                timer.start()

            timer.add_callback(refresh)
            ax.callbacks.connect('xlim_changed', limits_changed)
            ax.callbacks.connect('ylim_changed', limits_changed)

    def decimals(limits, convert):  # enough decimals for the visible range
        span = abs(convert(limits[1]) - convert(limits[0]))
        return max(2, int(math.ceil(-math.log10(span / 5))) + 1) if span > 0 else 2

    ax.xaxis.set_major_formatter(FuncFormatter(
        lambda x, pos: '{:.{}f}'.format(to_lon(x), decimals(ax.get_xlim(), to_lon))))
    ax.yaxis.set_major_formatter(FuncFormatter(
        lambda y, pos: '{:.{}f}'.format(to_lat(y), decimals(ax.get_ylim(), to_lat))))
    ax.set_xlabel('Longitude [deg]')
    ax.set_ylabel('Latitude [deg]')
    ax.legend(markerscale=5, loc='upper center', bbox_to_anchor=(0.5, -0.08), ncol=2)

    fig.savefig(filename, dpi=150, bbox_inches='tight')
    print('figure written to {}'.format(filename))

    if show:
        plt.show()


def main(argv):

    parser = argparse.ArgumentParser(description='ASTERIX filtered Mode C statistics and positions')
    parser.add_argument('--framing', help='Framing True or False', required=True)
    parser.add_argument('--bins', help='Number of Mode C histogram bins, default 10. Up to twice as many values are counted per value', type=int, default=10)
    parser.add_argument('--figure', help='Figure file, default filtered_positions.png',
                        default='filtered_positions.png')
    parser.add_argument('--no_show', help='Do not show the figure window', action='store_true')
    parser.add_argument('--no_osm', help='No OpenStreetMap background (needs internet access)', action='store_true')
    parser.add_argument('--osm_cache', help='Folder for the OpenStreetMap tiles, default ~/.cache/jasterix/osm_tiles',
                        default=os.path.join(os.path.expanduser('~'), '.cache', 'jasterix', 'osm_tiles'))
    parser.add_argument('--osm_max_tiles', help='Maximum number of OpenStreetMap tiles, default 36',
                        type=int, default=36)

    args = parser.parse_args()

    assert args.framing == 'True' or args.framing == 'False'
    framing = args.framing == 'True'

    statistics = {}  # cat -> CategoryStatistics

    def process_record(cat, record):
        if cat not in statistics:
            statistics[cat] = CategoryStatistics(cat)
        statistics[cat].add(record)

    record_extractor = RecordExtractor(framing, process_record, filter_func)  # type: RecordExtractor

    for line in sys.stdin:
        if not line.startswith('{'):  # skip log lines
            continue

        record_extractor.find_records(json.loads(line))

    num_kept = sum(stat.num_records for stat in statistics.values())
    print('records: kept {}, skipped {}'.format(num_kept, record_extractor.num_filtered))
    print()

    for cat, stat in sorted(statistics.items()):
        stat.print_mode_c(args.bins)
        stat.print_position()
        print()

    plot_positions(statistics, args.figure, not args.no_show, not args.no_osm, args.osm_cache, args.osm_max_tiles)


if __name__ == "__main__":
    main(sys.argv[1:])
