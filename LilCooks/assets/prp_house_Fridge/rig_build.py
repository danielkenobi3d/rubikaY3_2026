from RMPY.rig import rigWorld
from RMPY.rig import rigFromHierarchy
import pymel.core as pm
from rubikaY3_2026.LilCooks.assets.prp_house_Fridge import rigSquashBendTwist
import importlib
importlib.reload(rigSquashBendTwist)
def build_rig():
    my_rig = rigSquashBendTwist.RigSquashBendTwist()
    my_rig.create_point_base('C_fridge00_reference_pnt', 'C_fridge01_reference_pnt', geometry='fridge_base')
    print(my_rig.geometry)
    rig_world = rigWorld.RigWorld()
    my_rig = rigFromHierarchy.RigFromHierarchy()
    my_rig.create_point_base(*pm.ls('C_fridge00_reference_pnt'))
    my_rig.set_parent(rig_world)
    pm.parent('geo', 'rig')
    pm.parent('environment', 'rig')
