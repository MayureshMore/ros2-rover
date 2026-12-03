"""Record the rover's topics to a bag with one command.

    ros2 run rover_network record_bag [--label NAME] [--out-dir DIR] [-- EXTRA_ROS2_BAG_ARGS]

The bag goes to DIR/rosbag2_<date>_<time>[_NAME] (git ignores rosbag2_*/)
in MCAP format. Stop it with Ctrl-C. Record on the Pi when you can: a bag
recorded on the laptop also records whatever the Wi-Fi drops.
"""

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

# docs/plan.md section 7.2, plus /link_lock (MM-8), slam_toolbox's /map and
# the TF and log topics.
TOPICS = [
    '/cmd_vel',
    '/cmd_vel/teleop',
    '/cmd_vel/nav',
    '/e_stop',
    '/link_lock',
    '/wheel_cmd',
    '/wheel_states',
    '/wheel_debug',
    '/motor_config',
    '/odom',
    '/joint_states',
    '/tf',
    '/tf_static',
    '/scan',
    '/map',
    '/diagnostics',
    '/rosout',
]


def bag_name(now, label=''):
    """rosbag2_<YYYY-MM-DD>_<HHMMSS>[_label], with the label made path-safe."""
    name = now.strftime('rosbag2_%Y-%m-%d_%H%M%S')
    label = re.sub(r'[^A-Za-z0-9_-]+', '-', label).strip('-')
    return f'{name}_{label}' if label else name


def record_command(out_path, extra_args=()):
    """The ros2 bag record command line for the rover's topics."""
    return [
        'ros2',
        'bag',
        'record',
        '--storage',
        'mcap',
        '--output',
        str(out_path),
        '--topics',
        *TOPICS,
        *extra_args,
    ]


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog='record_bag', description='Record the rover topics to an MCAP bag.'
    )
    parser.add_argument('--label', default='', help='appended to the bag name, e.g. a run id')
    parser.add_argument('--out-dir', default='.', help='where the bag folder goes (default: .)')
    # Only what follows "--" goes to ros2 bag, so a typo can't become a topic.
    own, extra = argv, []
    if '--' in argv:
        split = argv.index('--')
        own, extra = argv[:split], argv[split + 1 :]
    args = parser.parse_args(own)
    args.extra = extra
    return args


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    out_path = Path(args.out_dir) / bag_name(datetime.now(), args.label)
    command = record_command(out_path, args.extra)
    print(f'recording {len(TOPICS)} topics to {out_path}', flush=True)
    os.execvp(command[0], command)
