#!/usr/bin/env bash
# End-to-end test of the capstone, with no screen:
#   headless Gazebo + Nav2 + the FetchBook server, then fetch one book
#   and check that the robot brings it to the circulation desk.
# Usage (from the repo root, after building ros2_ws):
#   source ros2_ws/install/setup.bash
#   scripts/sim_smoke_test.sh [book_id]
set -u
BOOK="${1:-ros2-from-scratch}"
OUT="${OUT_DIR:-/tmp/library_sim}"
mkdir -p "$OUT"

echo "== starting the simulation, Nav2 and the FetchBook server (headless)"
ros2 launch library_robot_bringup library_demo.launch.py \
  headless:=true rviz:=false pick_time:=1.0 > "$OUT/launch.log" 2>&1 &
LAUNCH_PID=$!

python3 "$(dirname "$0")/../tools/record_trajectory.py" --out "$OUT/trajectory.csv" \
  > "$OUT/recorder.log" 2>&1 &
REC_PID=$!

echo "== fetching '$BOOK'"
timeout 1200 ros2 run library_robot_mission fetch_book "$BOOK" --timeout 1100 2>&1 \
  | tee "$OUT/fetch.log"
RC=${PIPESTATUS[0]}

echo "== snapshot of what Nav2 sees, and the scan's header"
timeout 20 ros2 topic list > "$OUT/topics.txt" 2>&1 || true
timeout 15 ros2 topic echo --once /scan --field header > "$OUT/scan_header.txt" 2>&1 || true
timeout 40 python3 "$(dirname "$0")/../tools/snapshot_costmaps.py" --out "$OUT/costmaps.png" \
  > "$OUT/snapshot.log" 2>&1 || true

kill -INT "$REC_PID" 2>/dev/null || true
kill -INT "$LAUNCH_PID" 2>/dev/null || true
sleep 10
kill -9 "$LAUNCH_PID" 2>/dev/null || true
pkill -9 -f "gz sim" 2>/dev/null || true
pkill -9 -f ruby 2>/dev/null || true

if [ "$RC" -eq 0 ]; then echo "== PASS: the book reached the desk"; else echo "== FAIL ($RC)"; fi
exit "$RC"
