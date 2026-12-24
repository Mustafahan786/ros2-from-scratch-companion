#!/usr/bin/env python3
"""
Save Nav2's global and local costmaps, with the latest scan, as one PNG.

Used by the CI simulation test to show what Nav2 "saw" at the end of a run.

Usage:
    python3 tools/snapshot_costmaps.py --out costmaps.png
"""
import argparse
import math
import time

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from nav_msgs.msg import OccupancyGrid  # noqa: E402
import rclpy  # noqa: E402
from rclpy.node import Node  # noqa: E402
from rclpy.parameter import Parameter  # noqa: E402
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy  # noqa: E402
from rclpy.time import Time  # noqa: E402
from sensor_msgs.msg import LaserScan  # noqa: E402
from tf2_ros import Buffer, TransformException, TransformListener  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--timeout', type=float, default=20.0)
    a = ap.parse_args()
    rclpy.init()
    node = Node('costmap_snapshot',
                parameter_overrides=[Parameter('use_sim_time', Parameter.Type.BOOL, True)])
    got = {}
    latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                         reliability=ReliabilityPolicy.RELIABLE)
    for name in ('global_costmap', 'local_costmap'):
        node.create_subscription(OccupancyGrid, f'/{name}/costmap',
                                 lambda m, n=name: got.__setitem__(n, m), latched)
    node.create_subscription(LaserScan, '/scan', lambda m: got.__setitem__('scan', m),
                             QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT))
    buf = Buffer()
    TransformListener(buf, node)
    end = time.monotonic() + a.timeout
    while time.monotonic() < end and len(got) < 3:
        rclpy.spin_once(node, timeout_sec=0.2)
    for _ in range(10):
        rclpy.spin_once(node, timeout_sec=0.1)

    fig, axes = plt.subplots(1, 2, figsize=(14, 6.5), dpi=90)
    for ax, name in zip(axes, ('global_costmap', 'local_costmap')):
        ax.set_title(name)
        m = got.get(name)
        if m is None:
            ax.text(0.5, 0.5, 'not received', ha='center')
            continue
        w, h, r = m.info.width, m.info.height, m.info.resolution
        ox, oy = m.info.origin.position.x, m.info.origin.position.y
        grid = [[(v if v >= 0 else -20) for v in m.data[j * w:(j + 1) * w]] for j in range(h)]
        ax.imshow(grid, origin='lower', cmap='magma_r', vmin=-20, vmax=100,
                  extent=(ox, ox + w * r, oy, oy + h * r))
        frame = m.header.frame_id
        scan = got.get('scan')
        if scan is not None:
            try:
                tf = buf.lookup_transform(frame, scan.header.frame_id, Time())
                tx, ty = tf.transform.translation.x, tf.transform.translation.y
                q = tf.transform.rotation
                yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
                xs, ys = [], []
                for k, d in enumerate(scan.ranges):
                    if scan.range_min < d < scan.range_max:
                        ang = yaw + scan.angle_min + k * scan.angle_increment
                        xs.append(tx + d * math.cos(ang))
                        ys.append(ty + d * math.sin(ang))
                ax.plot(xs, ys, '.', color='#00c8ff', ms=2, label=f'scan ({scan.header.frame_id})')
                ax.plot(tx, ty, 'o', color='#3ddc84', ms=8, label='lidar')
                ax.legend(loc='upper right', fontsize=8)
            except TransformException as err:
                ax.text(0.02, 0.02, f'no TF {frame} <- {scan.header.frame_id}: {err}'[:90],
                        transform=ax.transAxes, fontsize=7, color='red')
        ax.set_aspect('equal')
    fig.tight_layout()
    fig.savefig(a.out)
    print('wrote', a.out, 'with', sorted(got))
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
