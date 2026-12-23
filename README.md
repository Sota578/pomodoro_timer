# pomodoro_timer
[![ROS 2 Test](https://github.com/Sota578/pomodoro_timer/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/Sota578/pomodoro_timer/actions/workflows/test.yml)

タスク別プロファイル・統計記録・日本語コマンドに対応した ROS 2 用ポモドーロタイマーパッケージです。

## 機能
- 日本語／英語のコマンド制御（`開始`, `一時停止`, `再開`, `スキップ`, `リセット`）
- タスクごとの作業時間・休憩時間の自動切り替え（例: `ROS学習`, `課題作成`）
- 4サイクルごとの自動休憩
- 合計作業秒数・累計サイクル数・タスク別秒数の自動保存と配信

## トピック一覧
### Subscribe
| トピック名 | 型 | 内容 |
| --- | --- | --- |
| `/pomodoro/cmd` | `std_msgs/msg/String` | 操作コマンド（`開始`, `一時停止`, `再開`, `スキップ`, `リセット`） |
| `/pomodoro/task` | `std_msgs/msg/String` | 現在のタスク名の切り替え |

### Publish
| トピック名 | 型 | 内容 |
| --- | --- | --- |
| `/pomodoro/state` | `std_msgs/msg/String` | 現在の状態（`待機中`, `作業中`, `小休憩`, `大休憩`, `一時停止`） |
| `/pomodoro/remaining_sec` | `std_msgs/msg/Int32` | 残り秒数 |
| `/pomodoro/stats` | `std_msgs/msg/String` | 作業統計 |

## 実行方法
```bash
$ cd ~/ros2_ws
$ colcon build --packages-select pomodoro_timer
$ source install/setup.bash
$ ros2 run pomodoro_timer pomodoro_node
```
## 別の端末で操作する例：
```bash
$ ros2 topic echo /pomodoro/state
$ ros2 topic pub --once /pomodoro/task std_msgs/msg/String "{data: 'ROS学習'}"
$ ros2 topic pub --once /pomodoro/cmd std_msgs/msg/String "{data: '開始'}"
```
## テストの実行
```bash
$ cd ~/ros2_ws
$ source install/setup.bash
$ pytest -v src/pomodoro_timer/test/test_pomodoro.py
```
## 動作環境
Ubuntu 24.04

ROS 2 Jazzy Jalisco

## 著作権とライセンス
このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。

© 2026 Sota Ito
