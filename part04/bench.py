"""An indexing transfer station. SI units except for the original STEP and STL files."""
import math
from pathlib import Path
import mujoco as mj
import numpy as np
base=Path(__file__).parent

def v(x):return ' '.join(str(round(float(a),8)) for a in x)
def model(start, camera):
    surfaces={'snow':'.87 .91 .94','silver':'.53 .62 .70','graphite':'.095 .155 .205','black':'.048 .071 .09','blue':'.04 .32 .63','teal':'.02 .68 .64','amber':'1 .32 .042','dim':'.28 .39 .45','green':'.43 .88 .55','wood':'.76 .74 .67'}
    assets=''.join(f'<material name="{k}" rgba="{color} 1" specular=".32" shininess=".46"/>' for k,color in surfaces.items())
    assets+=''.join(f'<mesh name="{s}" file="{s}.stl" scale=".001 .001 .001"/>' for s in ('pedestal','proximal','distal','head','cartridge'))
    def deco(kind,sz,x,c,extra=''):
        return f'<geom type="{kind}" material="{c}" pos="{v(x)}" size="{v(sz)}" contype="0" conaffinity="0" density="0" group="2" {extra}/>'
    def box(sz,x,c):return deco('box',sz,x,c)
    def cyl(r,h,x,c,ex=''):return deco('cylinder',(r,h),x,c,ex)
    def mesh(name,x,c):return deco('mesh',[.01],x,c,f'mesh="{name}"')
    def ring(x,y,z,r,n=6):
        return ''.join(cyl(.003,.0012,(x+r*math.cos(t),y+r*math.sin(t),z),'silver') for t in np.arange(n)*2*np.pi/n)
    world=box((.52,.361,.03),(-.055,0,-.094),'graphite')+box((.52,.36,.006),(-.055,0,-.059),'silver')
    for i in range(-9,10):
        for j in range(-6,7):
            world+=cyl(.0022,.0004,(i*.052-.05,j*.052,-.0529),'dim')
    for sign in (-1,1):
        world+=box((.52,.006,.008),(-.055,sign*.362,-.088),'teal')
        for j in [-1,1]:
            world+=box((.030,.030,.31),(-.055+sign*.454,.302*j,-.41),'dim')
        world+=box((.47,.009,.028),(-.048,-.17+sign*.078,-.022),'graphite')
        world+=box((.47,.008,.003),(-.048,-.17+sign*.078,.008),'silver')
        world+=box((.47,.002,.004),(-.048,-.17+sign*.088,-.019),'teal')
    world+=box((.47,.068,.009),(-.048,-.17,-.010),'black')
    for x in np.arange(-.5,.422,.036):
        world+=cyl(.016,.066,(x,-.17,-.0163),'silver','euler="1.5707963 0 0"')
    for side in [-1,1]:
        world+=box((.005,.011,.033),(-.083,-.17+side*.081,.034),'blue')
        world+=box((.006,.012,.003),(-.083,-.17+side*.081,.068),'teal')
    world+=box((.222,.105,.022),(.046,.174,-.03),'graphite')
    world+=box((.22,.103,.004),(.046,.174,-.004),'dim')
    for j,x in enumerate([-.09,.046,.182]):
        world+=box((.053,.065,.0002),(x,.174,.0001),'teal' if j==1 else 'silver')
        world+=box((.043,.055,.0002),(x,.174,.00035),'graphite')
        for side in [-1,1]:
            world+=box((.005,.053,.009),(x+side*.046,.174,.009),'teal' if j==1 else 'silver')
        if j!=1:
            world+=mesh('cartridge',(x,.174,.0205),'blue')
    for y in [-.29,.294]:
        world+=box((.033,.035,.08),(-.495,y,.018),'dim')
        world+=cyl(.023,.006,(-.495,y,.10),'black')
        world+=cyl(.017,.015,(-.495,y,.122),'teal')
    world+=box((.086,.078,.030),(-.26,0,-.024),'graphite')
    for x in (-.33,-.19):
        for y in (-.064,.064):world+=cyl(.006,.003,(x,y,.009),'silver')
    world+=mesh('pedestal',(-.26,0,.111),'snow')
    world+=cyl(.061,.012,(-.26,0,.224),'graphite')+cyl(.055,.004,(-.26,0,.24),'teal')
    for y in np.arange(-.03,.031,.009):world+=box((.002,.002,.024),(-.194,y,.071),'graphite')
    world+=box((.002,.034,.015),(-.194,0,.156),'blue')
    shoulder=mesh('proximal',(.125,0,0),'snow')+cyl(.037,.01,(0,0,.025),'silver')+cyl(.032,.002,(0,0,.036),'graphite')+ring(0,0,.039,.025)
    shoulder+=box((.074,.001,.006),(.125,-.041,.002),'blue')+cyl(.039,.003,(.25,0,.02),'graphite')
    elbow=mesh('distal',(.1,0,0),'snow')+cyl(.033,.012,(0,0,.026),'graphite')+cyl(.03,.004,(0,0,.04),'teal')+ring(0,0,.044,.023)
    elbow+=cyl(.032,.008,(.2,0,.029),'blue')+cyl(.023,.009,(.2,0,.045),'graphite')+ring(.2,0,.038,.028)
    for y in (-.035,.035):
        elbow+=box((.05,.001,.006),(.08,y,0),'blue')
        for i in range(4):elbow+=box((.002,.001,.01),(.147+i*.007,y,0),'graphite')
    wrist=mesh('head',(0,0,0),'blue')+cyl(.012,.155,(0,0,.157),'silver')+cyl(.017,.006,(0,0,.313),'graphite')
    wrist+=cyl(.026,.008,(0,0,.023),'graphite')+cyl(.022,.003,(0,0,.032),'teal')
    wrist+=box((.0015,.035,.008),(.029,0,0),'black')+box((.0015,.018,.002),(.030,0,0),'green')
    fingers=''
    for name,s in [('L',1),('R',-1)]:
        fingers+=f'''<body pos="0 {s*.046} -.041"><joint name="{name}" type="slide" axis="0 {-s} 0" range="0 .035"/>
        <geom name="pad{name}" type="box" size=".016 .006 .018" mass=".040" material="graphite"/>
        {box((.015,.004,.021),(0,.006*s,.004),'silver')}
        {box((.015,.001,.004),(0,.010*s,.006),'blue')}
        <site name="touch{name}" type="box" size=".017 .0068 .019" rgba="0 0 0 0"/></body>'''
    xml=f'''<mujoco model="Indexing station"><compiler meshdir="{base/'parts'}" angle="radian"/>
    <option timestep=".001" integrator="implicitfast" cone="elliptic" impratio="20"/>
    <visual><global offwidth="1280" offheight="720"/><headlight ambient=".36 .36 .4" diffuse=".47 .47 .47"/>
    <quality shadowsize="4096"/><map znear=".005"/></visual>
    <asset>{assets}</asset><default><joint damping=".1" armature=".005"/><geom friction=".65 .002 .0001" solref=".005 1"/></default>
    <worldbody><light pos=".7 -.4 1.7" dir="-.45 .25 -1" diffuse=".59 .59 .59"/>
    {camera}
    <geom type="plane" name="floor" size="0 0 .05" pos="0 0 -.73" material="dim"/>{world}
    <geom name="tray" type="box" pos=".046 .174 -.026" size=".221 .104 .026" rgba="0 0 0 0"/>
    <geom name="base" type="box" pos="-.26 0 .119" size=".059 .056 .115" rgba="0 0 0 0"/>
    <body name="arm" pos="-.26 0 .265"><joint name="shoulder" axis="0 0 1"/>
    <geom type="box" pos=".125 0 0" size=".147 .037 .019" mass=".85" rgba="0 0 0 0"/>{shoulder}
      <body name="link2" pos=".25 0 .043"><joint name="elbow" axis="0 0 1"/>
        <geom type="box" pos=".1 0 0" size=".119 .035 .020" mass=".55" rgba="0 0 0 0"/>{elbow}
        <body name="wrist" pos=".20 0 -.143"><joint name="z" type="slide" axis="0 0 1" range="-.12 .005"/>
          <joint name="w" axis="0 0 1"/>
          <geom type="cylinder" pos="0 0 .155" size=".012 .155" mass=".09" rgba="0 0 0 0"/>
          <geom type="box" size=".029 .056 .017" mass=".11" rgba="0 0 0 0"/>{wrist}
          <site name="tcp" pos="0 0 -.041" size=".001" rgba="0 0 0 0"/>{fingers}
        </body></body></body>
    <body name="shuttle" pos="0 -.17 -.004"><joint name="feed" type="slide" axis="1 0 0"/>
      <geom name="carrier" type="box" size=".073 .062 .004" mass=".50" material="graphite"/>
      {box((.003,.062,.0002),(-.069,0,.004),'teal')}{box((.003,.062,.0002),(.069,0,.004),'teal')}
    </body>
    <body name="piece" pos="{start} -.17 .0201"><freejoint/>
      <geom name="payload" type="box" size=".023 .020 .020" mass=".1" rgba="0 0 0 0"/>
      {mesh('cartridge',(0,0,0),'amber')}
      {cyl(.007,.001,(0,0,.014),'graphite')}{cyl(.004,.0005,(0,0,.015),'silver')}
    </body></worldbody>
    <sensor><touch name="L" site="touchL"/><touch name="R" site="touchR"/></sensor>
    <actuator><position joint="shoulder" kp="350" kv="16"/><position joint="elbow" kp="150" kv="6"/>
      <position joint="z" kp="7000" kv="110"/><position joint="w" kp="20" kv="1"/>
      <position joint="L" kp="1400" kv="13" forcerange="-3 3"/><position joint="R" kp="1400" kv="13" forcerange="-3 3"/>
      <position joint="feed" kp="2000" kv="67"/></actuator></mujoco>'''
    return mj.MjModel.from_xml_string(xml)
