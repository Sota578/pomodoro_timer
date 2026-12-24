# SPDX-FileCopyrightText: 2026 Sota Ito
# SPDX-License-Identifier: BSD-3-Clause

import json
import os
import tempfile
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32, String

from pomodoro_timer.pomodoro_node import PomodoroNode


class _TestHelper(Node):
    def __init__(self):
        super().__init__('test_pomodoro_helper')
        self.state = None
        self.remaining = None
        self.stats = None
        self.notifications = []

        self.cmd_pub = self.create_publisher(String, '/pomodoro/cmd', 10)
        self.task_pub = self.create_publisher(String, '/pomodoro/task', 10)

        self.create_subscription(String, '/pomodoro/state', self._state_cb, 10)
        self.create_subscription(Int32, '/pomodoro/remaining_sec', self._rem_cb, 10)
        self.create_subscription(String, '/pomodoro/stats', self._stats_cb, 10)
        self.create_subscription(String, '/pomodoro/notify', self._notify_cb, 10)

    def _state_cb(self, msg):
        self.state = msg.data

    def _rem_cb(self, msg):
        self.remaining = msg.data

    def _stats_cb(self, msg):
        try:
            self.stats = json.loads(msg.data)
        except json.JSONDecodeError:
            pass

    def _notify_cb(self, msg):
        self.notifications.append(msg.data)


def _spin_for(executor, sec: float):
    end = time.time() + sec
    while time.time() < end:
        executor.spin_once(timeout_sec=0.05)


def test_pomodoro_features():
    rclpy.init()
    tmp_dir = tempfile.TemporaryDirectory()
    stats_path = os.path.join(tmp_dir.name, 'test_stats.json')

    node = PomodoroNode()
    node.sf = stats_path
    node.stats = node._ld()
    node.profiles = {}
    node.enable_notify = True

    helper = _TestHelper()
    executor = rclpy.executors.SingleThreadedExecutor()
    executor.add_node(node)
    executor.add_node(helper)

    try:
        _spin_for(executor, 0.2)

        task_payload = json.dumps(
            {'task': '英語', 'work': 10, 'short_break': 5, 'long_break': 15},
            ensure_ascii=False,
        )
        helper.task_pub.publish(String(data=task_payload))
        _spin_for(executor, 0.2)

        assert helper.stats is not None
        assert helper.stats['タスク'] == '英語'
        assert helper.stats['現在の設定']['work'] == 10
        assert helper.stats['現在の設定']['short_break'] == 5
        assert helper.stats['現在の設定']['long_break'] == 15

        helper.cmd_pub.publish(String(data='開始'))
        _spin_for(executor, 0.2)

        assert helper.state == '作業中'
        assert helper.remaining is not None and helper.remaining <= 10

        helper.notifications.clear()
        helper.cmd_pub.publish(String(data='スキップ'))
        _spin_for(executor, 0.2)

        assert helper.state == '小休憩'
        assert len(helper.notifications) >= 1
        assert helper.stats['スキップ数'] == 1
        assert '完了率' in helper.stats
        assert '今日の作業秒' in helper.stats
        assert '日別' in helper.stats

        helper.cmd_pub.publish(String(data='通知オフ'))
        _spin_for(executor, 0.2)
        assert helper.stats['通知'] is False

        helper.notifications.clear()
        helper.cmd_pub.publish(String(data='スキップ'))
        _spin_for(executor, 0.2)

        assert helper.state == '作業中'
        assert len(helper.notifications) == 0

    finally:
        executor.shutdown()
        helper.destroy_node()
        node.destroy_node()
        rclpy.shutdown()
        tmp_dir.cleanup()
