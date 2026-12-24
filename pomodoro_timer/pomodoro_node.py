# SPDX-FileCopyrightText: 2026 Sota Ito
# SPDX-License-Identifier: BSD-3-Clause

from datetime import date
import json
import os
import shutil
import subprocess

import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32, String


class PomodoroNode(Node):
    def __init__(self):
        super().__init__('pomodoro_node')
        self.declare_parameter('timer_period', 1.0)
        self.declare_parameter('default_work', 1500)
        self.declare_parameter('default_short_break', 300)
        self.declare_parameter('default_long_break', 900)
        self.declare_parameter('cycles_before_long_break', 4)
        self.declare_parameter('stats_file', '/tmp/pomodoro_stats.json')
        self.declare_parameter('enable_notify', True)

        dp = {
            'ROS学習': {'work': 1500, 'short_break': 300, 'long_break': 900},
            '課題作成': {'work': 1800, 'short_break': 300, 'long_break': 900},
        }
        self.declare_parameter('task_profiles_json', json.dumps(dp, ensure_ascii=False))

        self.tp = float(self.get_parameter('timer_period').value)
        self.cbl = int(self.get_parameter('cycles_before_long_break').value)
        self.sf = str(self.get_parameter('stats_file').value)
        self.enable_notify = bool(self.get_parameter('enable_notify').value)
        self.dp = {
            'work': int(self.get_parameter('default_work').value),
            'short_break': int(self.get_parameter('default_short_break').value),
            'long_break': int(self.get_parameter('default_long_break').value),
        }
        try:
            self.profiles = json.loads(str(self.get_parameter('task_profiles_json').value))
            if not isinstance(self.profiles, dict):
                self.profiles = {}
        except Exception:
            self.profiles = {}

        self.st, self.prev, self.task, self.rem, self.cyc = '待機中', None, 'デフォルト', 0, 0
        self.stats = self._ld()

        saved_profiles = self.stats.get('profiles', {})
        if isinstance(saved_profiles, dict):
            self.profiles.update(saved_profiles)

        self.ps = self.create_publisher(String, '/pomodoro/state', 10)
        self.pr = self.create_publisher(Int32, '/pomodoro/remaining_sec', 10)
        self.pt = self.create_publisher(String, '/pomodoro/stats', 10)
        self.pn = self.create_publisher(String, '/pomodoro/notify', 10)

        self.create_subscription(String, '/pomodoro/cmd', self.cmd_cb, 10)
        self.create_subscription(String, '/pomodoro/task', self.task_cb, 10)
        self.create_timer(self.tp, self.tm_cb)
        self._pub()

    def _today_key(self):
        return date.today().isoformat()

    def _today_stats(self):
        daily = self.stats.setdefault('daily', {})
        key = self._today_key()
        entry = daily.setdefault(key, {'work_sec': 0, 'completed_cycles': 0})
        return entry

    def _pf(self):
        p = self.profiles.get(self.task, {}) if isinstance(self.profiles, dict) else {}
        return {k: int(p.get(k, self.dp[k])) for k in ('work', 'short_break', 'long_break')}

    def _ld(self):
        default_stats = {
            'total_work_sec': 0,
            'completed_cycles': 0,
            'skipped_count': 0,
            'tasks': {},
            'daily': {},
            'profiles': {},
        }
        try:
            if os.path.exists(self.sf):
                with open(self.sf, encoding='utf-8') as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    for k, v in default_stats.items():
                        loaded.setdefault(k, v)
                    return loaded
        except Exception:
            pass
        return default_stats

    def _sv(self):
        try:
            self.stats['profiles'] = self.profiles
            os.makedirs(os.path.dirname(self.sf) or '.', exist_ok=True)
            with open(self.sf, 'w', encoding='utf-8') as f:
                json.dump(self.stats, f, ensure_ascii=False)
        except Exception:
            pass

    def _notify(self, title: str, message: str):
        if not self.enable_notify:
            self.get_logger().info(f'[通知オフ] {title}: {message}')
            return

        self.pn.publish(String(data=f'{title}: {message}'))
        self.get_logger().info(f'\a[通知] {title} - {message}')

        if shutil.which('notify-send') is not None:
            try:
                subprocess.run(
                    ['notify-send', title, message],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except OSError:
                pass

    def _set_task_profile(self, name: str, data: dict):
        current = self.profiles.get(name, {})
        updated = {}
        for key in ('work', 'short_break', 'long_break'):
            val = data.get(key, current.get(key, self.dp[key]))
            try:
                sec = int(val)
                if sec <= 0:
                    raise ValueError
                updated[key] = sec
            except (TypeError, ValueError):
                self.get_logger().warn(f'{key} の値が不正です（正の整数を指定）: {val}')
                updated[key] = int(current.get(key, self.dp[key]))
        self.profiles[name] = updated
        self._sv()
        self.get_logger().info(f'タスク「{name}」の時間を設定しました: {updated}')

    def task_cb(self, msg):
        raw = msg.data.strip()
        if not raw:
            return

        if raw.startswith('{'):
            try:
                data = json.loads(raw)
                name = str(data.get('task', self.task)).strip()
                if not name:
                    self.get_logger().warn('タスク名が空です')
                    return
                self._set_task_profile(name, data)
                self.task = name
                if self.st == '待機中':
                    self.rem = 0
                self._pub()
                return
            except json.JSONDecodeError:
                self.get_logger().warn(f'JSONの解析に失敗しました: {raw}')
                return

        self.task = raw
        if self.st == '待機中':
            self.rem = 0
        self._pub()

    def cmd_cb(self, msg):
        c = msg.data.strip().lower()
        if c in ('start', '開始', '再開'):
            if self.st == '待機中':
                self.st, self.rem = '作業中', self._pf()['work']
            elif self.st == '一時停止' and self.prev:
                self.st, self.prev = self.prev, None
        elif c in ('pause', '一時停止', '停止') and self.st in ('作業中', '小休憩', '大休憩'):
            self.prev, self.st = self.st, '一時停止'
        elif c in ('skip', 'スキップ', '次へ') and self.st in ('作業中', '小休憩', '大休憩'):
            if self.st == '作業中':
                self.stats['skipped_count'] = self.stats.get('skipped_count', 0) + 1
                self._sv()
            self._adv(skipped=True)
        elif c in ('reset', 'リセット'):
            self.st, self.prev, self.rem, self.cyc = '待機中', None, 0, 0
            self._sv()
        elif c in ('notify_on', '通知オン'):
            self.enable_notify = True
            self.get_logger().info('通知をオンにしました')
        elif c in ('notify_off', '通知オフ'):
            self.enable_notify = False
            self.get_logger().info('通知をオフにしました')
        else:
            self.get_logger().warn(f'無視: {c}')
        self._pub()

    def _adv(self, skipped: bool = False):
        p = self._pf()
        if self.st == '作業中':
            if not skipped:
                self.cyc += 1
                self.stats['completed_cycles'] = self.stats.get('completed_cycles', 0) + 1
                today = self._today_stats()
                today['completed_cycles'] = today.get('completed_cycles', 0) + 1
                self._sv()
            if self.cyc > 0 and self.cyc % self.cbl == 0 and not skipped:
                self.st, self.rem = '大休憩', p['long_break']
                self._notify('ポモドーロタイマー', f'{self.cbl}サイクル達成！大休憩に入りましょう。')
            else:
                self.st, self.rem = '小休憩', p['short_break']
                self._notify('ポモドーロタイマー', '作業終了です！小休憩に入りましょう。')
        else:
            self.st, self.rem = '作業中', p['work']
            self._notify('ポモドーロタイマー', '休憩終了です！作業を再開しましょう。')

    def tm_cb(self):
        if self.st in ('作業中', '小休憩', '大休憩'):
            if self.st == '作業中':
                self.stats['total_work_sec'] += 1
                ts = self.stats.setdefault('tasks', {})
                ts[self.task] = ts.get(self.task, 0) + 1
                today = self._today_stats()
                today['work_sec'] = today.get('work_sec', 0) + 1
            self.rem -= 1
            if self.rem <= 0:
                self._adv(skipped=False)
        self._pub()

    def _pub(self):
        self.ps.publish(String(data=self.st))
        self.pr.publish(Int32(data=max(0, self.rem)))

        completed = self.stats.get('completed_cycles', 0)
        skipped = self.stats.get('skipped_count', 0)
        total_attempts = completed + skipped
        completion_rate = round((completed / total_attempts) * 100.0, 1) if total_attempts > 0 else 0.0
        today = self._today_stats()

        d = {
            'タスク': self.task,
            '現在の設定': self._pf(),
            'サイクル': self.cyc,
            '合計秒': self.stats['total_work_sec'],
            '累計サイクル': completed,
            'スキップ数': skipped,
            '完了率': f'{completion_rate}%',
            '今日の作業秒': today.get('work_sec', 0),
            '今日の完了サイクル': today.get('completed_cycles', 0),
            'タスク別': self.stats.get('tasks', {}),
            '日別': self.stats.get('daily', {}),
            '通知': self.enable_notify,
        }
        self.pt.publish(String(data=json.dumps(d, ensure_ascii=False)))


def main(args=None):
    rclpy.init(args=args)
    n = PomodoroNode()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    finally:
        n._sv()
        n.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
