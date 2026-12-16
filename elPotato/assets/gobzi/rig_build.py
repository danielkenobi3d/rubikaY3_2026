from rubikaY3_2026.elPotato.assets.gobzi.custom_rig import rigBiped
from RMPY.rig import rigSquashBendTwist
import pymel.core as pm
import importlib
importlib.reload(rigBiped)
from rubikaY3_2026.elPotato.personal.Romain import facial_rig

def build_biped_rig():
    rig_biped = rigBiped.RigByped()
    rig_biped.build()
    my_rig = rigSquashBendTwist.RigSquashBendTwist()
    my_rig.create_point_base('C_bodySquash00_reference_pnt', 'C_bodySquash01_reference_pnt',
                             geometry=['PM3D_Cube3D1', 'PM3D_Sphere3D1_1'])
    pm.parent('GRP_mesh', 'rig')
    pm.parent('environment', 'rig')

def custom_rig():
    facial_rig.build_face_setup( 10,
            'Z:/__03-CLASSE_ANIM_Y3/_proj_26/CHAUD/_PROJECT/assets/chara/gobzi/textures/v01',
            False,
            'geoName',
            .05)

    pm.parent('GRP_face_geo', 'rig')

if __name__ == "__main__":
    facial_rig.create_ref_points()

