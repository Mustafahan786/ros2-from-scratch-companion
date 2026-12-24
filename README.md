# ROS 2 from Scratch: a visual companion and a capstone robot

[![CI](https://github.com/Mustafahan786/ros2-from-scratch-companion/actions/workflows/ci.yml/badge.svg)](https://github.com/Mustafahan786/ros2-from-scratch-companion/actions/workflows/ci.yml)
![ROS 2 Jazzy](https://img.shields.io/badge/ROS%202-Jazzy-22314E?logo=ros)
![Gazebo Harmonic](https://img.shields.io/badge/Gazebo-Harmonic-F58113)
![Nav2](https://img.shields.io/badge/Nav2-Regulated%20Pure%20Pursuit-0e3d91)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

My study companion to [*ROS 2 from Scratch*](https://www.packtpub.com/en-us/product/ros-2-from-scratch-9781835881415) (Edouard Renard, Packt, 2024), in two parts:

1. **[Visual explainers](https://mustafahan786.github.io/ros2-from-scratch-companion/)**: one animated, interactive page per chapter, each built around a real robot example.
2. **[A capstone robot](#capstone-the-library-robot)**: a library robot in Gazebo that maps the library with SLAM, navigates with Nav2, and fetches books through a custom ROS 2 action. It is built, tested and run end to end in CI.

[![Six of the chapter explainers](docs/assets/explainers.jpg)](https://mustafahan786.github.io/ros2-from-scratch-companion/)

## Chapter explainers

| # | Chapter | What the page shows |
|---|---------|---------------------|
| 1 | [What ROS 2 is](https://mustafahan786.github.io/ros2-from-scratch-companion/ch01/) | Nodes, topics and packages, drawn as a working robot |
| 2 | [Installing and setting up](https://mustafahan786.github.io/ros2-from-scratch-companion/ch02/) | Ubuntu, Jazzy, sourcing, the workspace, step by step |
| 3 | [Core concepts](https://mustafahan786.github.io/ros2-from-scratch-companion/ch03/) | Six ideas wired into one robot cell |
| 4 | [Writing nodes](https://mustafahan786.github.io/ros2-from-scratch-companion/ch04/) | From an empty folder to a running Python and C++ node |
| 5 | [Topics](https://mustafahan786.github.io/ros2-from-scratch-companion/ch05/) | Publishers, subscribers, custom messages, QoS |
| 6 | [Services](https://mustafahan786.github.io/ros2-from-scratch-companion/ch06/) | One request, one answer, and why the client must not block |
| 7 | [Actions](https://mustafahan786.github.io/ros2-from-scratch-companion/ch07/) | Goal, feedback, result, cancel, and the goal state machine |
| 8 | [Parameters](https://mustafahan786.github.io/ros2-from-scratch-companion/ch08/) | Declaring, YAML files, and changing them at run time |
| 9 | [Launch files](https://mustafahan786.github.io/ros2-from-scratch-companion/ch09/) | XML and Python launch files, remaps, namespaces |
| 10 | [TF](https://mustafahan786.github.io/ros2-from-scratch-companion/ch10/) | Frames and transforms, at every moment |
| 11 | [URDF](https://mustafahan786.github.io/ros2-from-scratch-companion/ch11/) | Links, joints, xacro, RViz |
| 12 | [Publishing TFs and packaging the robot](https://mustafahan786.github.io/ros2-from-scratch-companion/ch12/) | robot_state_publisher, a description and a bringup package |
| 13 | [Gazebo](https://mustafahan786.github.io/ros2-from-scratch-companion/ch13/) | Inertia, collisions, plugins, the ros_gz bridge, driving the robot |
| 14 | [What next](https://mustafahan786.github.io/ros2-from-scratch-companion/ch14/) | The roadmap: ros2_control, Nav2, MoveIt 2, lifecycle nodes, executors |

The pages are self-contained HTML in [`docs/`](docs/). They are original summaries and drawings, not the book's text. The book's own code is at [PacktPublishing/ROS-2-from-Scratch](https://github.com/PacktPublishing/ROS-2-from-Scratch). What changed since the book was written is in [notes/updates-since-the-book.md](notes/updates-since-the-book.md).

## Capstone: the library robot

Chapter 14 suggests a library robot as a first real project. This is a small version of it: ask for a book, and the robot drives to its shelf, "picks" it, and brings it to the circulation desk.

<img src="docs/assets/library_map.png" alt="The library map with the charging dock, the circulation desk and the pickup pose of each book" width="640">

```mermaid
flowchart LR
  subgraph Gazebo["Gazebo Harmonic"]
    W[library world] --- R[robot: DiffDrive + gpu_lidar]
  end
  R <-->|ros_gz_bridge<br>/clock /scan /odom /tf /cmd_vel| B((ROS 2))
  B --> SLAM[slam_toolbox<br>mapping]
  B --> NAV[Nav2<br>map_server, AMCL, planner,<br>controller, behaviors, bt_navigator]
  CLI[fetch_book CLI] -->|FetchBook action| FS[fetch_book_server]
  FS -->|NavigateToPose action| NAV
  NAV -->|/cmd_vel| R
```

### What it demonstrates

| Skill | Where |
|-------|-------|
| Custom interfaces (an action and a service) | [`library_interfaces`](ros2_ws/src/library_interfaces) |
| Action server **and** client in one node, multi-threaded executor, reentrant callback group, cancel handling | [`fetch_book_server.py`](ros2_ws/src/library_robot_mission/library_robot_mission/fetch_book_server.py) |
| Parameters, a YAML catalog, a command-line client | [`library_robot_mission`](ros2_ws/src/library_robot_mission) |
| URDF with xacro macros, inertia, Gazebo plugins and a lidar | [`library_robot_description`](ros2_ws/src/library_robot_description) |
| Gazebo world, ros_gz bridge, Python launch files with arguments and conditions | [`library_robot_bringup`](ros2_ws/src/library_robot_bringup) |
| SLAM with slam_toolbox; Nav2 servers and lifecycle managers started one by one | [`slam.launch.py`](ros2_ws/src/library_robot_bringup/launch/slam.launch.py), [`navigation.launch.py`](ros2_ws/src/library_robot_bringup/launch/navigation.launch.py) |
| Tests: unit tests, map and catalog consistency, URDF checks, flake8, pep257 | `test/` in each package |
| CI: colcon build and test, then a headless end-to-end simulation | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |

### Packages

| Package | Contents |
|---------|----------|
| `library_interfaces` | `FetchBook.action` (goal: book id; feedback: stage, distance remaining; result: success, distance, duration), `ListBooks.srv` |
| `library_robot_description` | `library_robot.urdf.xacro`: a 0.32 m differential-drive base, a caster, a 360° lidar, Gazebo `DiffDrive` and `JointStatePublisher` systems |
| `library_robot_bringup` | The world, the map, Nav2 and slam_toolbox parameters, the bridge config, RViz config, launch files |
| `library_robot_mission` | `fetch_book_server` (the FetchBook action server, a Nav2 client) and `fetch_book` (the CLI), with the book catalog in `config/books.yaml` |

### Run it

You need Ubuntu 24.04 with [ROS 2 Jazzy](https://docs.ros.org/en/jazzy/Installation.html).

```bash
git clone https://github.com/Mustafahan786/ros2-from-scratch-companion.git
cd ros2-from-scratch-companion/ros2_ws
sudo rosdep init 2>/dev/null; rosdep update
rosdep install --from-paths src --ignore-src -y
colcon build && source install/setup.bash
```

**1. Map the library** with SLAM, driving with the keyboard:

```bash
ros2 launch library_robot_bringup slam.launch.py
# in a second terminal
ros2 run teleop_twist_keyboard teleop_twist_keyboard
# when the map looks complete
ros2 run nav2_map_server map_saver_cli -f ~/library_map
```

**2. Navigate** on the map (the saved one from step 1, or the one in the repo). Use *2D Goal Pose* in RViz:

```bash
ros2 launch library_robot_bringup navigation.launch.py map:=$HOME/library_map.yaml
```

**3. Fetch a book**:

```bash
ros2 launch library_robot_bringup library_demo.launch.py
# in a second terminal
ros2 run library_robot_mission fetch_book --list
ros2 run library_robot_mission fetch_book ros2-from-scratch
```

```text
[to_shelf] ROS 2 from Scratch (Renard)
[picking] ROS 2 from Scratch (Renard)
[to_desk] ROS 2 from Scratch (Renard)
done: "ROS 2 from Scratch (Renard)" is at the circulation desk (...)
```

Or with Docker, with no ROS installed: `docker build -t library-robot .` then `docker run --rm library-robot /scripts/sim_smoke_test.sh` runs the whole thing headless.

### Continuous integration

Every push to `main` runs two jobs on GitHub Actions, in the `ros:jazzy` container:

1. **Build and test**: `rosdep install`, `colcon build`, `colcon test`.
2. **Simulation**: headless Gazebo, Nav2 and the FetchBook server; [`scripts/sim_smoke_test.sh`](scripts/sim_smoke_test.sh) asks for a book and fails unless it reaches the desk. The robot's path is recorded from TF and plotted on the map.

The latest run's path and logs are on the [`ci-results`](https://github.com/Mustafahan786/ros2-from-scratch-companion/tree/ci-results) branch:

<img src="https://raw.githubusercontent.com/Mustafahan786/ros2-from-scratch-companion/ci-results/simulation/trajectory.png" alt="The robot's path in the latest CI simulation run" width="640">

The world and the map come from one script, [`tools/generate_library.py`](tools/generate_library.py), so they always agree; a test checks that every pickup pose is free and faces its shelf. Mapping the library yourself with SLAM (step 1) gives the same layout.

## Repository layout

```text
docs/                    GitHub Pages site: index + one explainer per chapter
ros2_ws/src/
  library_interfaces/        FetchBook.action, ListBooks.srv
  library_robot_description/ URDF (xacro), display launch, URDF tests
  library_robot_bringup/     world, map, Nav2/SLAM/bridge config, launch files, tests
  library_robot_mission/     FetchBook server and client, catalog, tests
scripts/sim_smoke_test.sh  headless end-to-end test
tools/                     world/map generator, map plot, trajectory recorder
notes/                     updates since the book
Dockerfile, .github/workflows/ci.yml
```

## Possible next steps

- Replace Gazebo's `DiffDrive` with `ros2_control` (`gz_ros2_control` and `diff_drive_controller`), as Chapter 14 recommends for real hardware.
- Add a camera and recognize book spines, so the robot checks it is at the right book.
- Send several books in one trip with Nav2's `NavigateThroughPoses`.

## Credits and license

The book *ROS 2 from Scratch* is by Edouard Renard, © Packt Publishing; this repository is not affiliated with either. The code in this repository is under the [MIT license](LICENSE).

Muhammad Mustafa Khan · Graduate researcher, GIST
