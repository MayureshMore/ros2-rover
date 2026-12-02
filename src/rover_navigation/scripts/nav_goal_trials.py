#!/usr/bin/env python3
"""Run the Nav2 goal trials and write results/nav_goals/<run_id>.csv and .json.

    ros2 run rover_navigation nav_goal_trials.py --env sim --driver ZP \\
        --goals src/rover_navigation/config/nav_goals/rover_room_sim.yaml

Needs Nav2 running (navigation.launch.py). Protocol (plan section 6, final in
L-2): a fixed start pose, each goal sent once, in order, from wherever the
previous goal ended; success means Nav2 reports SUCCEEDED within the time
limit (120 s). The final position error is the distance from the goal to the
robot's own map->base_link estimate when the goal ends. Whether sim trials
should use Gazebo's true pose instead is settled in L-2; this script records
which source it used.

On the real rover, run it only with SP present and the rover clear
(CLAUDE.md section 2.11): it sends motion goals.
"""

import argparse
import datetime
import math
import os
import time
from pathlib import Path

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from rclpy.duration import Duration
from rclpy.parameter import Parameter
from rclpy.time import Time
from rover_navigation.goal_trials import (
    git_commit,
    load_goals,
    summarise,
    trial_row,
    write_results,
)
from tf2_ros import Buffer, TransformException, TransformListener


def pose_stamped(navigator, pose):
    msg = PoseStamped()
    msg.header.frame_id = 'map'
    msg.header.stamp = navigator.get_clock().now().to_msg()
    msg.pose.position.x = pose.x
    msg.pose.position.y = pose.y
    msg.pose.orientation.z = math.sin(pose.yaw / 2)
    msg.pose.orientation.w = math.cos(pose.yaw / 2)
    return msg


def robot_xy(navigator, tf_buffer, timeout_s=1.0):
    """The robot's map->base_link position, or None if the transform isn't available."""
    try:
        t = tf_buffer.lookup_transform(
            'map', 'base_link', Time(), timeout=Duration(seconds=timeout_s)
        )
    except TransformException as e:
        navigator.warn(f'no map->base_link: {e}')
        return None
    return t.transform.translation.x, t.transform.translation.y


def run_goal(navigator, tf_buffer, goal, time_limit_s):
    """Send one goal; return (result name, seconds taken, final error in m or None)."""
    start = time.monotonic()
    if not navigator.goToPose(pose_stamped(navigator, goal)):
        return 'REJECTED', 0.0, None
    timed_out = False
    while not navigator.isTaskComplete():
        rclpy.spin_once(navigator, timeout_sec=0.1)
        if time.monotonic() - start > time_limit_s:
            navigator.cancelTask()
            timed_out = True
    elapsed = time.monotonic() - start
    result = navigator.getResult()
    name = 'TIMEOUT' if timed_out else TaskResult(result).name
    xy = robot_xy(navigator, tf_buffer)
    error = None if xy is None else math.hypot(xy[0] - goal.x, xy[1] - goal.y)
    return name, elapsed, error


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--goals', required=True, help='goal list YAML (config/nav_goals/)')
    parser.add_argument('--env', required=True, choices=['sim', 'real'])
    parser.add_argument('--driver', required=True, help='initials of who ran it, e.g. ZP')
    parser.add_argument('--time-limit', type=float, default=120.0, help='seconds per goal')
    parser.add_argument('--limit', type=int, default=0, help='run only the first N goals')
    parser.add_argument(
        '--nav2-params',
        default='src/rover_navigation/config/nav2_params.yaml',
        help='the params file Nav2 was launched with (recorded only)',
    )
    parser.add_argument('--localizer', default='amcl', help="node Nav2 waits for ('amcl')")
    parser.add_argument('--out', default='results/nav_goals', help='output directory')
    parser.add_argument('--notes', default='')
    parser.add_argument('--use-sim-time', action='store_true')
    args, ros_args = parser.parse_known_args()

    map_name, start, goals = load_goals(args.goals)
    if args.limit:
        goals = goals[: args.limit]

    rclpy.init(args=ros_args)
    navigator = BasicNavigator('nav_goal_trials')
    if args.use_sim_time:
        navigator.set_parameters([Parameter('use_sim_time', value=True)])
    tf_buffer = Buffer()
    TransformListener(tf_buffer, navigator)

    navigator.setInitialPose(pose_stamped(navigator, start))
    navigator.waitUntilNav2Active(localizer=args.localizer)

    rows = []
    for i, goal in enumerate(goals, start=1):
        result, elapsed, error = run_goal(navigator, tf_buffer, goal, args.time_limit)
        rows.append(trial_row(i, args.env, goal, result, elapsed, error))
        navigator.info(f'goal {i}/{len(goals)} ({goal.x}, {goal.y}): {result} in {elapsed:.1f} s')

    date = datetime.datetime.now().astimezone()
    run_id = f'{args.env}_{map_name or "map"}_{date:%Y%m%d_%H%M%S}_{args.driver.lower()}'
    meta = {
        'run_id': run_id,
        'commit': git_commit(Path(args.goals).resolve().parent),
        'config': {
            'goals': os.path.relpath(args.goals),
            'nav2_params': args.nav2_params,
        },
        'date': date.isoformat(timespec='seconds'),
        'driver': args.driver,
        'env': args.env,
        'map': map_name,
        'time_limit_s': args.time_limit,
        'final_error_source': 'map->base_link estimate',
        'summary': summarise(rows),
        'notes': args.notes,
    }
    csv_path, json_path = write_results(args.out, run_id, rows, meta)
    navigator.info(f'wrote {csv_path} and {json_path}: {meta["summary"]}')
    navigator.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
