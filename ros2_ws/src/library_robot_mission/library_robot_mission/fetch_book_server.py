"""
FetchBook action server: shelf -> pick -> circulation desk, using Nav2.

The server is itself an action client of Nav2's navigate_to_pose. It runs on a
MultiThreadedExecutor with a reentrant callback group, so it can wait for Nav2
inside its execute callback while feedback, odometry and the clock keep coming.
"""
import math
import os
import threading
import time

from action_msgs.msg import GoalStatus
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseStamped
from library_interfaces.action import FetchBook
from library_interfaces.srv import ListBooks
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import Odometry
import rclpy
from rclpy.action import ActionClient, ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node

from .catalog import load_catalog, yaw_to_quaternion

SUCCEEDED, FAILED, CANCELED = 'succeeded', 'failed', 'canceled'


class FetchBookServer(Node):
    """Fetches books with Nav2 and reports progress as action feedback."""

    def __init__(self):
        super().__init__('fetch_book_server')
        default_books = os.path.join(
            get_package_share_directory('library_robot_mission'), 'config', 'books.yaml')
        self.declare_parameter('books_file', default_books)
        self.declare_parameter('pick_time', 3.0)
        self.declare_parameter('nav_attempts', 3)
        self.declare_parameter('nav_server_timeout', 60.0)

        books_file = self.get_parameter('books_file').value
        self.catalog = load_catalog(books_file)
        self.get_logger().info(
            f'Loaded {len(self.catalog.books)} books from {books_file}')

        self._group = ReentrantCallbackGroup()
        self._busy = False
        self._lock = threading.Lock()
        self._odom_distance = 0.0
        self._last_xy = None

        self._nav = ActionClient(self, NavigateToPose, 'navigate_to_pose',
                                 callback_group=self._group)
        self.create_subscription(Odometry, 'odom', self._on_odom, 10,
                                 callback_group=self._group)
        self.create_service(ListBooks, 'list_books', self._on_list_books,
                            callback_group=self._group)
        self._server = ActionServer(
            self, FetchBook, 'fetch_book',
            execute_callback=self._execute,
            goal_callback=self._on_goal,
            cancel_callback=lambda _: CancelResponse.ACCEPT,
            callback_group=self._group)
        self.get_logger().info('fetch_book action server ready')

    # ----- callbacks -------------------------------------------------------

    def _on_odom(self, msg):
        p = msg.pose.pose.position
        if self._last_xy is not None:
            step = math.hypot(p.x - self._last_xy[0], p.y - self._last_xy[1])
            if step < 0.5:  # ignore jumps, such as a simulation reset
                self._odom_distance += step
        self._last_xy = (p.x, p.y)

    def _on_list_books(self, request, response):
        for book in self.catalog.books.values():
            response.book_ids.append(book.book_id)
            response.titles.append(book.title)
            response.shelves.append(book.shelf)
        return response

    def _on_goal(self, goal_request):
        book = self.catalog.find(goal_request.book_id)
        if book is None:
            self.get_logger().warn(f'Rejected: no book "{goal_request.book_id}"')
            return GoalResponse.REJECT
        with self._lock:
            if self._busy:
                self.get_logger().warn('Rejected: already fetching a book')
                return GoalResponse.REJECT
            self._busy = True
        self.get_logger().info(f'Accepted: fetch "{book.title}"')
        return GoalResponse.ACCEPT

    def _execute(self, goal_handle):
        try:
            return self._fetch(goal_handle)
        finally:
            with self._lock:
                self._busy = False

    # ----- the mission ---------------------------------------------------------

    def _fetch(self, goal_handle):
        book = self.catalog.find(goal_handle.request.book_id)
        start_distance = self._odom_distance
        start_time = self.get_clock().now()

        def finish(outcome, message):
            result = FetchBook.Result()
            result.success = outcome == SUCCEEDED
            result.message = message
            result.distance_travelled = float(self._odom_distance - start_distance)
            result.duration = float((self.get_clock().now() - start_time).nanoseconds * 1e-9)
            if outcome == SUCCEEDED:
                goal_handle.succeed()
            elif outcome == CANCELED:
                goal_handle.canceled()
            else:
                goal_handle.abort()
            self.get_logger().info(
                f'{outcome}: {message} ({result.distance_travelled:.1f} m, '
                f'{result.duration:.1f} s)')
            return result

        outcome = self._navigate(goal_handle, book.pickup, 'to_shelf', book.title)
        if outcome != SUCCEEDED:
            return finish(outcome, f'could not reach shelf {book.shelf}')

        self._feedback(goal_handle, 'picking', book.title, 0.0)
        if not self._wait_sim_time(goal_handle, self.get_parameter('pick_time').value):
            return finish(CANCELED, 'canceled while picking the book')

        desk = self.catalog.desk
        outcome = self._navigate(goal_handle, desk, 'to_desk', book.title)
        if outcome != SUCCEEDED:
            return finish(outcome, f'could not reach the {desk.name}')
        return finish(SUCCEEDED, f'"{book.title}" is at the {desk.name}')

    def _navigate(self, goal_handle, place, stage, title):
        """Send one Nav2 goal, retrying if Nav2 rejects or aborts it."""
        attempts = self.get_parameter('nav_attempts').value
        attempt, rejections = 1, 0
        while attempt <= attempts:
            if not self._nav.wait_for_server(
                    timeout_sec=self.get_parameter('nav_server_timeout').value):
                self.get_logger().error('Nav2 navigate_to_pose is not available')
                return FAILED
            self.get_logger().info(
                f'{stage}: going to {place.name} ({place.x:.2f}, {place.y:.2f}), '
                f'attempt {attempt}/{attempts}')
            send = self._nav.send_goal_async(
                self._pose(place),
                feedback_callback=lambda fb: self._feedback(
                    goal_handle, stage, title, fb.feedback.distance_remaining))
            if not self._wait_future(send, 10.0) or not send.result().accepted:
                # bt_navigator rejects goals until its lifecycle manager activates it
                rejections += 1
                if rejections > 30:
                    self.get_logger().error('Nav2 keeps rejecting the goal')
                    return FAILED
                self.get_logger().warn('Nav2 did not accept the goal (not active yet?)')
                time.sleep(3.0)
                continue
            nav_goal = send.result()
            result = nav_goal.get_result_async()
            while not result.done():
                if goal_handle.is_cancel_requested:
                    nav_goal.cancel_goal_async()
                    self._wait_future(result, 10.0)
                    return CANCELED
                time.sleep(0.05)
            status = result.result().status
            if status == GoalStatus.STATUS_SUCCEEDED:
                return SUCCEEDED
            self.get_logger().warn(f'Nav2 ended with status {status}')
            attempt += 1
            time.sleep(1.0)
        return FAILED

    # ----- helpers ---------------------------------------------------------------

    def _pose(self, place):
        goal = NavigateToPose.Goal()
        pose = PoseStamped()
        pose.header.frame_id = 'map'  # stamp 0: use the latest transform
        pose.pose.position.x = place.x
        pose.pose.position.y = place.y
        q = yaw_to_quaternion(place.yaw)
        pose.pose.orientation.x, pose.pose.orientation.y = q[0], q[1]
        pose.pose.orientation.z, pose.pose.orientation.w = q[2], q[3]
        goal.pose = pose
        return goal

    def _feedback(self, goal_handle, stage, title, distance_remaining):
        feedback = FetchBook.Feedback()
        feedback.stage = stage
        feedback.book_title = title
        feedback.distance_remaining = float(distance_remaining)
        goal_handle.publish_feedback(feedback)

    def _wait_future(self, future, timeout):
        end = time.monotonic() + timeout
        while not future.done() and time.monotonic() < end:
            time.sleep(0.02)
        return future.done()

    def _wait_sim_time(self, goal_handle, seconds):
        """Wait in the node's clock (simulation time); False if canceled."""
        end = self.get_clock().now().nanoseconds + int(seconds * 1e9)
        while self.get_clock().now().nanoseconds < end:
            if goal_handle.is_cancel_requested:
                return False
            time.sleep(0.05)
        return True


def main(args=None):
    rclpy.init(args=args)
    node = FetchBookServer()
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    try:
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
