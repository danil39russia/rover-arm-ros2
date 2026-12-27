"""Common geometry for Gazebo and robot_state_publisher."""
from pathlib import Path
import xml.etree.ElementTree as ET

cfg = Path(__file__).parent / 'config'
world = ET.fromstring("""<world name="lab">
<physics name="step" type="ignored"><max_step_size>0.001</max_step_size><real_time_factor>1</real_time_factor></physics>
<gravity>0 0 -9.81</gravity>
<light name="sun" type="directional"><pose>0 0 8 0 0 0</pose><diffuse>1 1 1 1</diffuse><direction>0.3 0.2 -1</direction></light>
<model name="floor"><static>true</static><link name="ground">
<collision name="floor"><geometry><plane><normal>0 0 1</normal></plane></geometry></collision>
<visual name="floor_paint"><geometry><plane><normal>0 0 1</normal><size>100 100</size></plane></geometry></visual>
</link></model></world>""")
S = ET.SubElement
for lib, name in [('physics','Physics'), ('user-commands','UserCommands'),
                  ('scene-broadcaster','SceneBroadcaster'), ('imu','Imu')]:
    S(world,'plugin',filename=f'gz-sim-{lib}-system',name='gz::sim::systems::'+name)
model = S(world,'model',name='wildthumper')
S(model,'pose').text='0 0 0.082 0 0 0'
robot = ET.Element('robot',name='wildthumper')
S(robot,'link',name='base_link')
zero='0 0 0'
navy='0.075 0.15 0.23 1'
amber='1 0.43 0.045 1'
steel='0.45 0.62 0.69 1'

def part(name,parent,xyz,size,m,color,axis=None,limit=None):
    wheel=len(size)==2
    rot='-1.57079632679 0 0' if wheel else zero
    if wheel:
        r,h=size
        a=m*(3*r*r+h*h)/12
        inertia=(a,m*r*r/2,a)
        center=zero
    else:
        x,y,z=size
        inertia=tuple(m*t/12 for t in (y*y+z*z,x*x+z*z,x*x+y*y))
        center=f'0 0 {z/2}' if parent else zero
    joint=name.removesuffix('_link')+'_joint'
    for sdf,root in [(True,model),(False,robot)]:
        link=S(root,'link',name=name)
        if sdf:
            S(link,'pose',relative_to=parent or '__model__').text=xyz+' '+zero
        def pose(element,angles=zero):
            if sdf:
                S(element,'pose').text=center+' '+angles
            else:
                S(element,'origin',xyz=center,rpy=angles)
        inert=S(link,'inertial')
        pose(inert)
        tensor=dict(zip(('ixx','iyy','izz'),map(str,inertia)),ixy='0',ixz='0',iyz='0')
        if sdf:
            S(inert,'mass').text=str(m)
            mat=S(inert,'inertia')
            for k,v in tensor.items():
                S(mat,k).text=v
        else:
            S(inert,'mass',value=str(m))
            S(inert,'inertia',**tensor)
        for tag in ('collision','visual'):
            obj=S(link,tag,name=name+'_'+tag)
            pose(obj,rot)
            geom=S(obj,'geometry')
            shape='cylinder' if wheel else 'box'
            dims=dict(radius=str(r),length=str(h)) if wheel else dict(size=' '.join(map(str,size)))
            if name.startswith('arm_') and tag=='collision':
                # Leave space for the hinge at both ends of each housing.
                dims['size']=f'{x} {y} {z-.024}'
            if sdf:
                g=S(geom,shape)
                for k,v in dims.items():
                    S(g,k).text=v
            else:
                S(geom,shape,**dims)
            if tag=='visual':
                if sdf:
                    material=S(obj,'material')
                    for key in ('ambient','diffuse'):
                        S(material,key).text=color
                else:
                    S(S(obj,'material',name=name+'_paint'),'color',rgba=color)
        if name.startswith('arm_'):
            cap=S(link,'visual',name=name+'_hub')
            sphere=S(S(cap,'geometry'),'sphere')
            if sdf:
                S(sphere,'radius').text=str(x*.49)
                S(S(cap,'material'),'diffuse').text=steel
            else:
                sphere.set('radius',str(x*.49))
                S(S(cap,'material',name=name+'_silver'),'color',rgba=steel)
        if sdf and not parent:
            sensor=S(link,'sensor',name='imu_sensor',type='imu')
            S(sensor,'always_on').text='true'
            S(sensor,'update_rate').text='1000'
        if not parent and sdf:
            continue
        kind='fixed' if not axis else ('continuous' if wheel and not sdf else 'revolute')
        j=S(root,'joint',name=joint,type=kind)
        if sdf:
            S(j,'parent').text=parent
            S(j,'child').text=name
        else:
            S(j,'parent',link=parent or 'base_link')
            S(j,'child',link=name)
            S(j,'origin',xyz=xyz)
        if axis:
            bounds=dict(lower=str(-limit),upper=str(limit),effort='8',velocity='1.2') if limit else dict(effort='5',velocity='35')
            if sdf:
                ax=S(j,'axis')
                S(ax,'xyz').text=axis
                lim=S(ax,'limit')
                for k,v in bounds.items():
                    S(lim,k).text=v
            else:
                S(j,'axis',xyz=axis)
                S(j,'limit',**bounds)

part('chassis',None,zero,(.42,.24,.09),4.8,navy)
for side,y in [('left',.155),('right',-.155)]:
    for row,x in [('front',.16),('mid',0),('rear',-.16)]:
        part(row+'_'+side+'_wheel_link','chassis',f'{x} {y} -0.02',(.06,.055),.19,'0.055 0.06 0.07 1','0 1 0')
part('mount','chassis','0 0 .045',(.11,.11,.035),.24,steel)
parent='mount'
height=.035
for i,(axis,w,h,m,limit) in enumerate(zip('zyyzyz',[.068,.046,.039,.034,.029,.024],
        [.07,.155,.135,.055,.05,.06],[.16,.19,.14,.065,.05,.035],[2.8,.85,.68,2.7,.75,2.9]),1):
    name=f'arm_{i}'
    part(name,parent,f'0 0 {height}',(w,w,h),m,amber if i%2==0 else navy,
         '0 1 0' if axis=='y' else '0 0 1',limit)
    parent,height=name,h
    p=S(model,'plugin',filename='gz-sim-joint-position-controller-system',
        name='gz::sim::systems::JointPositionController')
    for k,v in dict(joint_name=name+'_joint',topic='/arm/'+name,use_velocity_commands='true',
                    cmd_max='1.2',cmd_min='-1.2').items():
        S(p,k).text=v
state=S(model,'plugin',filename='gz-sim-joint-state-publisher-system',name='gz::sim::systems::JointStatePublisher')
S(state,'topic').text='/joint_states'
model.append(ET.parse(cfg/'drive.xml').getroot())
sdf=ET.Element('sdf',version='1.9')
sdf.append(world)
for tree,file in [(sdf,'lab.sdf'),(robot,'robot.urdf')]:
    ET.indent(tree)
    ET.ElementTree(tree).write(cfg/file,encoding='utf-8')

