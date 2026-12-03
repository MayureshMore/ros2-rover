cmake_minimum_required(VERSION 3.8)
project(rover_gazebo)

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY config launch worlds
  DESTINATION share/${PROJECT_NAME}
)

if(BUILD_TESTING)
  # ruff lints the Python (docs/decisions.md), so no ament_flake8 or pep257.
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(test_sim_config test/test_sim_config.py TIMEOUT 120)
  # Starts Gazebo headless and drives the rover (ZP-2's done-when).
  ament_add_pytest_test(test_sim_drives test/test_sim_drives.py TIMEOUT 300)
endif()

ament_package()
