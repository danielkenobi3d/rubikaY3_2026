from rubikaY3_2026.LilCooks.assets.prp_house_Fridge import rigSquashBendTwist
import importlib
importlib.reload(rigSquashBendTwist)

my_rig = rigSquashBendTwist.RigSquashBendTwist()
my_rig.create_point_base('C_fridge00_reference_pnt', 'C_fridge01_reference_pnt', geometry='fridge_base')
print(my_rig.geometry)