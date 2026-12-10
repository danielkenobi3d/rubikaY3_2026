from rubikaY3_2026.Professor.assets.male.custom_rig import rigBiped
import pymel.core as pm
import importlib
importlib.reload(rigBiped)
from rubikaY3_2026.elPotato.personal.Romain import facial_rig

def build_biped_rig():
    rig_biped = rigBiped.RigByped()
    rig_biped.build()
    pm.parent('geo', 'rig')
    pm.parent('environment', 'rig')

def custom_rig():
    facial_rig.build_face_setup( 10,
            '/',
            False,
            'geoName',
            .05)
