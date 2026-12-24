# pomodoro_timer

![test](https://github.com/Sota578/pomodoro_timer/actions/workflows/test.yml/badge.svg)

ROS 2（Python）で動作するポモドーロタイマーパッケージです。
トピックやコマンドから操作でき、通知機能・タスクごとの時間設定・詳細な統計記録に対応しています。

## 主な機能

- **日本語／英語コマンド制御**（開始・一時停止・再開・スキップ・リセット・通知オン／オフ）
- **タスクごとの時間設定・自動保存**（作業時間・小休憩・大休憩の秒数を動的に登録・上書き）
- **4サイクルごとの大休憩自動切り替え**
- **通知機能（オン／オフ切り替え対応）**
  - `/pomodoro/notify` トピックへの配信、ターミナルベル音、Ubuntu デスクトップ通知（`notify-send` がある環境）
  - 実行中のコマンドまたは起動時パラメータで通知なし（ミュート）に切り替え可能
- **詳細な統計の自動保存・配信**
  - 合計作業秒数、累計サイクル数、タスク別作業秒数
  - スキップ数、完了率（`完了サイクル ÷ (完了サイクル + スキップ数)`）
  - 日別（`YYYY-MM-DD`）の作業秒数・完了サイクル数、当日の合計

## トピック一覧

| トピック名 | 型 | 方向 | 内容 |
| --- | --- | --- | --- |
| `/pomodoro/cmd` | `std_msgs/msg/String` | Subscribe | 操作コマンドを受信 |
| `/pomodoro/task` | `std_msgs/msg/String` | Subscribe | タスク名の切り替え、または JSON でタスク別時間を登録 |
| `/pomodoro/state` | `std_msgs/msg/String` | Publish | 現在の状態（`待機中` / `作業中` / `小休憩` / `大休憩` / `一時停止`） |
| `/pomodoro/remaining_sec` | `std_msgs/msg/Int32` | Publish | 残り秒数 |
| `/pomodoro/stats` | `std_msgs/msg/String` | Publish | 詳細統計情報（JSON） |
| `/pomodoro/notify` | `std_msgs/msg/String` | Publish | 作業・休憩終了時の通知メッセージ（通知オン時のみ） |

## パラメータ一覧

| パラメータ名 | デフォルト値 | 内容 |
| --- | --- | --- |
| `timer_period` | `1.0` | タイマー更新周期（秒） |
| `default_work` | `1500` | デフォルト作業時間（秒） |
| `default_short_break` | `300` | デフォルト小休憩時間（秒） |
| `default_long_break` | `900` | デフォルト大休憩時間（秒） |
| `cycles_before_long_break` | `4` | 大休憩に入るまでのサイクル数 |
| `stats_file` | `/tmp/pomodoro_stats.json` | 統計・タスク設定の保存先ファイル |
| `enable_notify` | `true` | 通知の有効（`true`）／無効（`false`） |

## ビルドと起動

```bash
$ cd　~/ros2_ws
$ colcon build --packages-select pomodoro_timer
$ source install/setup.bash
$ ros2 run pomodoro_timer pomodoro_node
```

## 使い方

### 開始 / 再開
```bash
$ ros2 topic pub --once /pomodoro/cmd std_msgs/msg/String "{data: '開始'}"
```
### 一時停止
```bash
$ ros2 topic pub --once /pomodoro/cmd std_msgs/msg/String "{data: '一時停止'}"
```
### スキップ（作業中のスキップは統計のスキップ数にカウントされます）
```bash
$ ros2 topic pub --once /pomodoro/cmd std_msgs/msg/String "{data: 'スキップ'}"
```
### リセット
```bash
$ ros2 topic pub --once /pomodoro/cmd std_msgs/msg/String "{data: 'リセット'}"
```
### 通知オフ / オン
```bash
$ ros2 topic pub --once /pomodoro/cmd std_msgs/msg/String "{data: '通知オフ'}"
$ ros2 topic pub --once /pomodoro/cmd std_msgs/msg/String "{data: '通知オン'}"
```
### 起動時に通知をオフ（ミュート）にする場合
```bash
$ ros2 run pomodoro_timer pomodoro_node --ros-args -p enable_notify:=false
```

### 新しいタスクの時間を登録して切り替える場合
```bash
$ ros2 topic pub --once /pomodoro/task std_msgs/msg/String "{data: '{\"task\": \"英語\", \"work\": 10, \"short_break\": 5, \"long_break\": 15}'}"
```

### タスク名だけを送って切り替える場合
```bash
$ ros2 topic pub --once /pomodoro/task std_msgs/msg/String "{data: 'ROS学習'}"
```

### 現在の状態
```bash
$ ros2 topic echo /pomodoro/state
```

### 残りの秒数
```bash
$ ros2 topic echo /pomodoro/remaining_sec
```

### 通知の確認
```bash
$ ros2 topic echo /pomodoro/notify
```
### 詳細統計の確認（省略せず全文表示）
```bash
$ ros2 topic echo /pomodoro/stats --full-length
```

## テストの実行
```bash
$ cd　~/ros2_ws
$ source install/setup.bash
$ pytest src/pomodoro_timer/test/test_pomodoro.py
```
## 動作環境
Ubuntu 24.04

ROS 2 Jazzy Jalisco

## 著作権とライセンス
このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。

© 2026 Sota Ito
