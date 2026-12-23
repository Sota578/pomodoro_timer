# SPDX-FileCopyrightText: 2026 Sota Ito
# SPDX-License-Identifier: BSD-3-Clause

import json, os, rclpy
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
        dp = {'ROS学習': {'work': 1500, 'short_break': 300, 'long_break': 900}, '課題作成': {'work': 1800, 'short_break': 300, 'long_break': 900}}
        self.declare_parameter('task_profiles_json', json.dumps(dp, ensure_ascii=False))
        self.tp = float(self.get_parameter('timer_period').value)
        self.cbl = int(self.get_parameter('cycles_before_long_break').value)
        self.sf = str(self.get_parameter('stats_file').value)
        self.dp = {'work': int(self.get_parameter('default_work').value), 'short_break': int(self.get_parameter('default_short_break').value), 'long_break': int(self.get_parameter('default_long_break').value)}
        try: self.profiles = json.loads(str(self.get_parameter('task_profiles_json').value))
        except Exception: self.profiles = {}
        self.st, self.prev, self.task, self.rem, self.cyc = '待機中', None, 'デフォルト', 0, 0
        self.stats = self._ld()
        self.ps = self.create_publisher(String, '/pomodoro/state', 10)
        self.pr = self.create_publisher(Int32, '/pomodoro/remaining_sec', 10)
        self.pt = self.create_publisher(String, '/pomodoro/stats', 10)
        self.create_subscription(String, '/pomodoro/cmd', self.cmd_cb, 10)
        self.create_subscription(String, '/pomodoro/task', self.task_cb, 10)
        self.create_timer(self.tp, self.tm_cb)
        self._pub()

    def _pf(self):
        p = self.profiles.get(self.task, {}) if isinstance(self.profiles, dict) else {}
        return {k: int(p.get(k, self.dp[k])) for k in ('work', 'short_break', 'long_break')}

    def _ld(self):
        try:
            if os.path.exists(self.sf): return json.load(open(self.sf, encoding='utf-8'))
        except Exception: pass
        return {'total_work_sec': 0, 'completed_cycles': 0, 'tasks': {}}

    def _sv(self):
        try:
            os.makedirs(os.path.dirname(self.sf) or '.', exist_ok=True)
            json.dump(self.stats, open(self.sf, 'w', encoding='utf-8'), ensure_ascii=False)
        except Exception: pass

    def task_cb(self, msg):
        t = msg.data.strip()
        if t:
            self.task = t
            if self.st == '待機中': self.rem = 0
            self._pub()

    def cmd_cb(self, msg):
        c = msg.data.strip().lower()
        if c in ('start', '開始', '再開'):
            if self.st == '待機中': self.st, self.rem = '作業中', self._pf()['work']
            elif self.st == '一時停止' and self.prev: self.st, self.prev = self.prev, None
        elif c in ('pause', '一時停止', '停止') and self.st in ('作業中', '小休憩', '大休憩'):
            self.prev, self.st = self.st, '一時停止'
        elif c in ('skip', 'スキップ', '次へ') and self.st in ('作業中', '小休憩', '大休憩'):
            self._adv()
        elif c in ('reset', 'リセット'):
            self.st, self.prev, self.rem, self.cyc = '待機中', None, 0, 0
            self._sv()
        else:
            self.get_logger().warn(f'無視: {c}')
        self._pub()

    def _adv(self):
        p = self._pf()
        if self.st == '作業中':
            self.cyc += 1
            self.stats['completed_cycles'] = self.stats.get('completed_cycles', 0) + 1
            self._sv()
            if self.cyc % self.cbl == 0: self.st, self.rem = '大休憩', p['long_break']
            else: self.st, self.rem = '小休憩', p['short_break']
        else:
            self.st, self.rem = '作業中', p['work']

    def tm_cb(self):
        if self.st in ('作業中', '小休憩', '大休憩'):
            if self.st == '作業中':
                self.stats['total_work_sec'] += 1
                ts = self.stats.setdefault('tasks', {})
                ts[self.task] = ts.get(self.task, 0) + 1
            self.rem -= 1
            if self.rem <= 0: self._adv()
        self._pub()

    def _pub(self):
        self.ps.publish(String(data=self.st))
        self.pr.publish(Int32(data=max(0, self.rem)))
        d = {'タスク': self.task, 'サイクル': self.cyc, '合計秒': self.stats['total_work_sec'], '累計サイクル': self.stats['completed_cycles'], 'タスク別': self.stats['tasks']}
        self.pt.publish(String(data=json.dumps(d, ensure_ascii=False)))

def main(args=None):
    rclpy.init(args=args)
    n = PomodoroNode()
    try: rclpy.spin(n)
    except KeyboardInterrupt: pass
    finally: n._sv(); n.destroy_node(); rclpy.shutdown()

if __name__ == '__main__':
    main()
