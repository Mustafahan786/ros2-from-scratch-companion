# Updates since the book

*ROS 2 from Scratch* (2024) targets ROS 2 Jazzy and Gazebo Harmonic. Things I ran into, or that changed since it was written, as of December 2026:

## Releases

- **ROS 1 Noetic reached end of life on May 31, 2025.** New projects should start on ROS 2.
- **ROS 2 Jazzy Jalisco** (the book's version) is a long-term release, supported until **May 2029**.
- **Kilted Kaiju** was released in May 2025 (a short-term release).
- **Lyrical Luth**, the next long-term release, came out on **May 22, 2026**, for Ubuntu 26.04, supported until May 2031.

## ros2_control

- In Jazzy, `diff_drive_controller` only accepts **`geometry_msgs/TwistStamped`** on `~/cmd_vel`. `teleop_twist_keyboard` sends plain `Twist` by default, so run it as:

  ```bash
  ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
    -p stamped:=true -r /cmd_vel:=/diff_drive_controller/cmd_vel
  ```

  (The capstone in this repo uses Gazebo's own `DiffDrive` system, which takes `Twist` on `/cmd_vel`.)

## Nav2 with Gazebo

- Every Nav2 node needs `use_sim_time: true`, and Gazebo's `/clock` must be bridged to ROS 2; otherwise TF lookups fail with extrapolation errors.
- Check the robot frame. In `nav2_bringup`'s default `nav2_params.yaml`, AMCL uses `base_footprint`, while `bt_navigator`, the costmaps and the behavior server use `base_link`. This robot's odometry publishes `odom -> base_footprint`, so every server here is set to `base_footprint`.
- MPPI, the default controller in recent `nav2_params.yaml`, is CPU-heavy. The capstone uses Regulated Pure Pursuit so the headless simulation runs comfortably on a CI runner.
