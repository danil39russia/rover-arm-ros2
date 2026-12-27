from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, Shutdown
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    cfg = Path(get_package_share_directory('rover_arm')) / 'config'
    sim = {'use_sim_time': True}
    topics = ['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
              '/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model']
    topics += [f'/arm/arm_{i}@std_msgs/msg/Float64]gz.msgs.Double' for i in range(1,7)]
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true'),
        ExecuteProcess(cmd=['gz','sim','-s','-r',str(cfg/'lab.sdf')],
                       output='screen', on_exit=Shutdown()),
        ExecuteProcess(cmd=['gz','sim','-g'], condition=IfCondition(LaunchConfiguration('gui'))),
        Node(package='ros_gz_bridge',executable='parameter_bridge',arguments=topics,
             parameters=[sim],output='screen'),
        Node(package='robot_state_publisher',executable='robot_state_publisher',
             parameters=[sim,{'robot_description':(cfg/'robot.urdf').read_text()}]),
        Node(package='rviz2',executable='rviz2',arguments=['-d',str(cfg/'lab.rviz')],
             parameters=[sim],condition=IfCondition(LaunchConfiguration('gui')))
    ])
