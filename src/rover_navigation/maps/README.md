# Saved maps

Maps saved with slam_toolbox, one `<name>.pgm` and `<name>.yaml` pair each.
Keep each `.pgm` under 1 MB (a pre-commit hook rejects bigger files).

With `slam.launch.py` running and the map looking complete in RViz:

```bash
ros2 run nav2_map_server map_saver_cli -f src/rover_navigation/maps/<name>
```

Name sim maps after their world (`rover_room_sim`) and real ones after the
room and date.

## `rover_room_sim`

The sim room (`rover_gazebo/worlds/rover_room.sdf`, 6 x 4 m, four obstacles),
mapped on 2026-12-03 with Gazebo headless, the base controller (#8) and
`slam.launch.py`, all on sim time, driven by `scripts/drive_room.py`: turns on
the spot at x = 0, 1.2 and -1.2 m along the clear y = 0 line. Built from
`zp/feat/gazebo` dfb9fbc, `zp/feat/base-controller` d05f9d6 and
`zp/feat/slam-sim` 025af15. To make it again with the full stack:

```bash
ros2 launch rover_gazebo gazebo.launch.py headless:=true
ros2 launch rover_base base_controller.launch.py use_sim_time:=true
ros2 launch rover_navigation slam.launch.py use_sim_time:=true
ros2 run rover_navigation drive_room.py
ros2 run nav2_map_server map_saver_cli -f src/rover_navigation/maps/rover_room_sim --ros-args -p use_sim_time:=true
```
