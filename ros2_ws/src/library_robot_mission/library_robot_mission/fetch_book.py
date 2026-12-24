"""
Command-line client: ask the robot to fetch a book.

Run it like this:
    ros2 run library_robot_mission fetch_book --list
    ros2 run library_robot_mission fetch_book ros2-from-scratch
"""
import argparse
import sys

from library_interfaces.action import FetchBook
from library_interfaces.srv import ListBooks
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.utilities import remove_ros_args


class FetchBookClient(Node):
    """Sends one FetchBook goal and prints its progress."""

    def __init__(self):
        super().__init__('fetch_book_client')
        self._client = ActionClient(self, FetchBook, 'fetch_book')
        self._stage = None

    def list_books(self, timeout):
        client = self.create_client(ListBooks, 'list_books')
        if not client.wait_for_service(timeout_sec=timeout):
            print('list_books service not available', file=sys.stderr)
            return 1
        future = client.call_async(ListBooks.Request())
        rclpy.spin_until_future_complete(self, future, timeout_sec=timeout)
        res = future.result()
        if res is None:
            return 1
        for book_id, title, shelf in zip(res.book_ids, res.titles, res.shelves):
            print(f'{book_id:32s} shelf {shelf:14s} {title}')
        return 0

    def fetch(self, book_id, timeout):
        if not self._client.wait_for_server(timeout_sec=timeout):
            print('fetch_book action server not available', file=sys.stderr)
            return 1
        goal = FetchBook.Goal()
        goal.book_id = book_id
        send = self._client.send_goal_async(goal, feedback_callback=self._on_feedback)
        rclpy.spin_until_future_complete(self, send, timeout_sec=30.0)
        handle = send.result()
        if handle is None or not handle.accepted:
            print(f'Goal rejected: is "{book_id}" in the catalog (try --list)?',
                  file=sys.stderr)
            return 1
        result_future = handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future, timeout_sec=timeout)
        if not result_future.done():
            print(f'No result after {timeout:.0f} s, canceling', file=sys.stderr)
            handle.cancel_goal_async()
            return 1
        result = result_future.result().result
        print(f'{"done" if result.success else "failed"}: {result.message} '
              f'({result.distance_travelled:.1f} m in {result.duration:.1f} s)')
        return 0 if result.success else 1

    def _on_feedback(self, msg):
        fb = msg.feedback
        if fb.stage != self._stage:
            self._stage = fb.stage
            print(f'[{fb.stage}] {fb.book_title}')
        if fb.stage != 'picking':
            self.get_logger().info(f'{fb.distance_remaining:.2f} m to go',
                                   throttle_duration_sec=5.0)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Ask the library robot to fetch a book.')
    parser.add_argument('book_id', nargs='?', help='a book id, see --list')
    parser.add_argument('--list', action='store_true', help='list the known books')
    parser.add_argument('--timeout', type=float, default=600.0,
                        help='seconds to wait for the server and the result')
    args = parser.parse_args(remove_ros_args(argv if argv is not None else sys.argv)[1:])
    if not args.list and not args.book_id:
        parser.error('give a book id, or --list')

    rclpy.init()
    node = FetchBookClient()
    try:
        if args.list:
            return node.list_books(args.timeout)
        return node.fetch(args.book_id, args.timeout)
    except KeyboardInterrupt:
        return 130
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    sys.exit(main())
