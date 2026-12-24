# SPDX-FileCopyrightText: 2026 Sota Ito
# SPDX-License-Identifier: BSD-3-Clause
import json
import os
import tempfile
import time

import pytest
import rclpy
from std_msgs.msg import Int32, String

from pomodoro_timer.pomodoro_node import PomodoroNode


@pytest.fixture
def ros_context():
    rclpy.init()
    yield
    if rclpy.ok():
        rclpy.shutdown()


def spin_until(node, helper_node, condition, timeout_sec=3.0):
    end_time = time.time() + timeout_sec
    while time.time() < end_time:
        rclpy.spin_once(node, timeout_sec=0.02)
        rclpy.spin_once(helper_node, timeout_sec=0.02)
        if condition():
            return True
    return False


def test_pomodoro_transitions_and_stats(ros_context):
    with tempfile.TemporaryDirectory() as tmpdir:
        stats_path = os.path.join(tmpdir, 'stats.json')

        node = PomodoroNode()
        node.tp = 0.05
        node.cbl = 4
        node.sf = stats_path
        node.dp = {'work': 2, 'short_break': 1, 'long_break': 3}
        node.profiles = {
            'ROS学習': {'work': 2, 'short_break': 1, 'long_break': 3},
        }
        node.create_timer(node.tp, node.tm_cb)

        helper = rclpy.create_node('test_helper')
        received = {'state': None, 'remaining': None, 'stats': None}

        helper.create_subscription(
            String,
            '/pomodoro/state',
            lambda msg: received.__setitem__('state', msg.data),
            10,
        )
        helper.create_subscription(
            Int32,
            '/pomodoro/remaining_sec',
            lambda msg: received.__setitem__('remaining', msg.data),
            10,
        )
        helper.create_subscription(
            String,
            '/pomodoro/stats',
            lambda msg: received.__setitem__('stats', json.loads(msg.data)),
            10,
        )

        pub_cmd = helper.create_publisher(String, '/pomodoro/cmd', 10)
        pub_task = helper.create_publisher(String, '/pomodoro/task', 10)

        try:
            assert spin_until(node, helper, lambda: received['state'] == '待機中')

            for bad_cmd in ('一時停止', 'スキップ', 'invalid_cmd'):
                pub_cmd.publish(String(data=bad_cmd))
                spin_until(node, helper, lambda: False, timeout_sec=0.15)
                assert received['state'] == '待機中'

            pub_task.publish(String(data='ROS学習'))
            spin_until(
                node,
                helper,
                lambda: received['stats']
                and received['stats'].get('タスク') == 'ROS学習',
            )
            pub_cmd.publish(String(data='開始'))
            assert spin_until(node, helper, lambda: received['state'] == '作業中')

            pub_cmd.publish(String(data='一時停止'))
            assert spin_until(node, helper, lambda: received['state'] == '一時停止')
            pub_cmd.publish(String(data='再開'))
            assert spin_until(node, helper, lambda: received['state'] == '作業中')

            assert spin_until(
                node, helper, lambda: received['state'] == '小休憩', timeout_sec=2.0
            )

            pub_cmd.publish(String(data='リセット'))
            assert spin_until(node, helper, lambda: received['state'] == '待機中')

            assert os.path.exists(stats_path)
            with open(stats_path, 'r', encoding='utf-8') as f:
                saved = json.load(f)
            assert saved['completed_cycles'] >= 1
            assert saved['tasks'].get('ROS学習', 0) >= 1

        finally:
            helper.destroy_node()
            node.destroy_node()
