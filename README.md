# Wild Thumper 6×6 с шестикоординатным манипулятором

[Видеодемонстрация, 16 с](evidence/demo.mp4) · [Результат проверки](evidence/check.txt) · [Протокол и вопросы к защите](REPORT.md)

Проект рассчитан на симуляцию. Gazebo Harmonic моделирует физику, ArduRover SITL управляет колёсами через ArduPilotPlugin, ROS 2 Humble управляет рукой. В RViz2 система отсчёта привязана к базе. Движение по площадке видно в Gazebo.

## Быстрый запуск на подготовленном компьютере

В трёх вкладках PowerShell из каталога проекта выполните по одной команде. Нужен локальный образ Podman `localhost/rover-humble:lab`, уже созданный в WSL Ubuntu. В Git образ не входит.

1. `wsl bash lab.sh sim` собирает пакет и открывает Gazebo и RViz2. Дождитесь появления модели. В дереве Gazebo дважды нажмите wildthumper, приблизьте колесом мыши.
2. `wsl bash lab.sh sitl` открывает MAVProxy. Дождитесь инициализации EKF и GPS. Команды приведены ниже.
3. `wsl bash lab.sh demo` запускает циклическое движение руки. В четвёртой вкладке во время езды можно выполнить `wsl bash lab.sh check`.

Для остановки сначала верните RC в нейтраль и выполните disarm. Затем нажмите Ctrl+C в терминалах, при необходимости выполните `wsl bash lab.sh stop`. При каждом новом запуске создаётся чистая копия исходников.

## Чистая установка на Ubuntu 22.04 amd64

Начните с [ROS 2 Humble Desktop и ros-dev-tools](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html) и [Gazebo Harmonic](https://gazebosim.org/docs/harmonic/install_ubuntu/). Нужен репозиторий OSRF. Используйте сборку моста для Harmonic в отдельном окружении без моста Fortress.

```bash
sudo apt update
sudo apt install git cmake build-essential python3-pip libgz-sim8-dev rapidjson-dev \
  libopencv-dev libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev \
  ros-humble-ros-gzharmonic-bridge ros-humble-robot-state-publisher ros-humble-rviz2
python3 -m pip install --user 'MAVProxy==1.8.75' 'numpy<2'
export PATH="$HOME/.local/bin:$PATH"
mkdir -p 3rdparty
touch 3rdparty/COLCON_IGNORE
git clone https://github.com/ArduPilot/ardupilot_gazebo 3rdparty/ardupilot_gazebo
git -C 3rdparty/ardupilot_gazebo checkout 08b6199d7bfd16a984ed91b5bfb494533ad2720b
GZ_VERSION=harmonic cmake -S 3rdparty/ardupilot_gazebo -B 3rdparty/ardupilot_gazebo/build
cmake --build 3rdparty/ardupilot_gazebo/build --target ArduPilotPlugin -j4
```

Используйте готовый исполняемый файл [ArduRover SITL для Linux x86_64](https://firmware.ardupilot.org/Rover/stable/SITL_x86_64_linux_gnu/), в испытании применялась версия 4.7.3. Сохраните его как `3rdparty/ardurover`. Если уже собран ArduPilot из исходников в 3rdparty/ardupilot, скрипт автоматически ищет build/sitl/bin/ardurover при пустой переменной ARDUROVER.

```bash
chmod +x 3rdparty/ardurover *.sh
source /opt/ros/humble/setup.bash
python3 verify.py
gz sdf -k src/rover_arm/config/lab.sdf
colcon build
./start.sh
```

Во втором терминале из корня проекта выполните `ARDUROVER="$PWD/3rdparty/ardurover" ./sitl-start.sh`. В третьем выполните `source install/setup.bash && ros2 run rover_arm demo`. Для запуска без окон используйте `./start.sh gui:=false`.

## Показ в MAVProxy

Введите команды по одной. Если появляется Gyros inconsistent, дождитесь завершения калибровки и повторите arm throttle. В эксперименте разрешение получено примерно через 24 секунды времени симуляции.

```text
mode MANUAL
rc 1 1500
rc 3 1500
arm throttle
```

После ARMED включите demo, затем введите `rc 3 1580`. Через три секунды выполните `rc 3 1500`. Для заднего хода подайте `rc 3 1420` на три секунды. Для небольшого поворота при движении можно кратко подать `rc 1 1580`. Завершите показ командами

```text
rc 1 1500
rc 3 1500
disarm
```

## Диагностика ROS 2

В отдельном терминале с подключённым install/setup.bash проверьте состояние и TF. Для check поддерживайте движение всех приводов десять секунд. Для одиночной команды сначала остановите demo через Ctrl+C.

```bash
ros2 topic echo --once /joint_states
ros2 run tf2_ros tf2_echo base_link arm_6
ros2 run rover_arm check
ros2 topic pub --once /arm/arm_2 std_msgs/msg/Float64 '{data: 0.55}'
```

Если время застыло, проверьте подключение JSON на UDP 9002, журнал sitl/rover.log и наличие libArduPilotPlugin.so. При собственной сборке плагина задайте AP_PLUGIN_DIR. Для регенерации описаний после изменения геометрии выполните `python3 src/rover_arm/model.py`, затем verify.py и colcon build. Оба описания уже включены в репозиторий.
