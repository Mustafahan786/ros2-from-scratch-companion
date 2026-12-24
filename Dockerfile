# The capstone workspace, built and ready to run, on ROS 2 Jazzy.
#   docker build -t library-robot .
#   docker run --rm -it library-robot            # a shell with the workspace sourced
#   docker run --rm library-robot /scripts/sim_smoke_test.sh   # headless end-to-end test
FROM ros:jazzy
SHELL ["/bin/bash", "-c"]

WORKDIR /ws
COPY ros2_ws/src ./src
RUN apt-get update \
 && rosdep update --rosdistro jazzy \
 && rosdep install --from-paths src --ignore-src -y --rosdistro jazzy \
 && apt-get install -y --no-install-recommends python3-matplotlib \
 && rm -rf /var/lib/apt/lists/*
RUN source /opt/ros/jazzy/setup.bash && colcon build

COPY scripts /scripts
COPY tools /tools
RUN echo "source /ws/install/setup.bash" >> /root/.bashrc
ENV LIBGL_ALWAYS_SOFTWARE=1
CMD ["bash"]
