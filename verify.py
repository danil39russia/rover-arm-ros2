"""Check both descriptions and the conservative static tipping margin."""
import xml.etree.ElementTree as ET
from pathlib import Path
import math

cfg = Path(__file__).parent/'src/rover_arm/config'
sdf = ET.parse(cfg/'lab.sdf').find(".//model[@name='wildthumper']")
urdf = ET.parse(cfg/'robot.urdf').getroot()
def index(root,tag):
    return {e.get('name'):e for e in root.findall(tag)}

links=index(sdf,'link')
assert set(links)==set(index(urdf,'link'))-{'base_link'}
parents={}
for name,j in index(sdf,'joint').items():
    u=index(urdf,'joint')[name]
    child=j.findtext('child')
    assert child not in parents and child==u.find('child').get('link')
    parents[child]=j.findtext('parent')
    assert parents[child]==u.find('parent').get('link')
    assert links[child].findtext('pose').split()[:3]==u.find('origin').get('xyz').split()
    if j.get('type')!='fixed':
        assert j.findtext('axis/xyz')==u.find('axis').get('xyz')
assert sdf.find("joint[@name='mount_joint']").get('type')=='fixed'
mass=moment=0
for name,link in links.items():
    seen=set()
    cur=name
    while cur!='chassis':
        assert cur not in seen
        seen.add(cur)
        cur=parents[cur]
    m=float(link.findtext('inertial/mass'))
    inertia=[float(link.findtext('inertial/inertia/i'+a+a)) for a in 'xyz']
    assert m>0 and min(inertia)>0 and max(inertia)*2<=sum(inertia)
    mass+=m
    if name.startswith('arm_'):
        moment+=m*.525
assert mass>0 and moment/mass<.155
drive=sdf.findall(".//control")
assert len(drive)==6
for c in drive:
    assert ('left' if c.get('channel')=='0' else 'right') in c.findtext('jointName')
assert len(sdf.findall("plugin[@name='gz::sim::systems::JointPositionController']"))==6
print(f'{len(links)} physical links, {mass:.3f} kg. Static lateral margin >= {(.155-moment/mass)*1000:.1f} mm')
# Lower bound for every arm point above the deck. Axes 1/4/6 preserve
# local Z. Only the last two housings can tilt past the horizontal.
clearance=.035+.07+.155*math.cos(.85)+.19*math.cos(.85+.68)+.11*math.cos(.85+.68+.75)-.05
assert clearance>0
print(f'Distal clearance above deck >= {clearance*1000:.1f} mm')
