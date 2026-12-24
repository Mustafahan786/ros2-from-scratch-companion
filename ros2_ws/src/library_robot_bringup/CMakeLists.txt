cmake_minimum_required(VERSION 3.8)
project(library_robot_bringup)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch config worlds maps rviz
  DESTINATION share/${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(test_world_and_map test/test_world_and_map.py)
endif()

ament_package()
