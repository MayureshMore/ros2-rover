cmake_minimum_required(VERSION 3.8)
project(rover_navigation)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

# Goal-list, statistics and results code shared by the script and its tests.
ament_python_install_package(${PROJECT_NAME})

install(PROGRAMS scripts/nav_goal_trials.py DESTINATION lib/${PROJECT_NAME})

install(
  DIRECTORY config launch maps
  DESTINATION share/${PROJECT_NAME}
)

if(BUILD_TESTING)
  # ruff lints the Python (docs/decisions.md), so no ament_flake8 or pep257.
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(test_slam_config test/test_slam_config.py TIMEOUT 120)
  # Starts slam.launch.py against a synthetic scan; needs the installed package.
  ament_add_pytest_test(test_slam_runs test/test_slam_runs.py TIMEOUT 180)
  ament_add_pytest_test(test_nav2_config test/test_nav2_config.py TIMEOUT 120)
  ament_add_pytest_test(test_goal_trials test/test_goal_trials.py TIMEOUT 120)
  # Nav2 with the loopback simulator drives one goal; needs the installed package.
  ament_add_pytest_test(test_nav2_runs test/test_nav2_runs.py TIMEOUT 300)
endif()

ament_package()
