#!/usr/bin/env python3
"""Record the robot's path in the map frame (TF map -> base_footprint) to a CSV.

Used by the CI simulation test; stop it with Ctrl+C or SIGINT.

Usage:
    python3 tools/record_trajectory.py --out run.csv
"""
import argparse
import csv
import signal

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.time import Time
from tf2_ros import Buffer, TransformException, TransformListener


class Recorder(Node):

    def __init__(self, path):
        super().__init__('trajectory_recorder',
                         parameter_overrides=[Parameter('use_sim_time', Parameter.Type.BOOL, True)])
        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, self)
        self.file = open(path, 'w', newline='')
        self.writer = csv.writer(self.file)
        self.writer.writerow(['t', 'x', 'y'])
        self.last = None
        self.create_timer(0.2, self.sample)

    def sample(self):
        try:
            tf = self.buffer.lookup_transform('map', 'base_footprint', Time())
        except TransformException:
            return
        p = tf.transform.translation
        if self.last is None or abs(p.x - self.last[0]) + abs(p.y - self.last[1]) > 0.02:
            t = tf.header.stamp.sec + tf.header.stamp.nanosec * 1e-9
            self.writer.writerow([f'{t:.2f}', f'{p.x:.3f}', f'{p.y:.3f}'])
            self.file.flush()
            self.last = (p.x, p.y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    rclpy.init()
    node = Recorder(args.out)
    signal.signal(signal.SIGTERM, lambda *_: rclpy.try_shutdown())
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    node.file.close()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
