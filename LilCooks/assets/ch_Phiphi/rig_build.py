from rubikaY3_2026.LilCooks.assets.ch_Phiphi.custom_rig import rigBiped
import pymel.core as pm
import importlib
from rubikaY3_2026.LilCooks.assets.ch_Phiphi.mouth_rig import mouth_rig

importlib.reload(mouth_rig)

importlib.reload(rigBiped)

def build_biped_rig():
    rig_biped = rigBiped.RigByped()
    rig_biped.build()
    pm.parent('geo', 'rig')
    pm.parent('environment', 'rig')

def custom_rig():
    mouth_rig.build()

def custom_finalize():
    pm.reorderDeformers( "C_C_Mouth00_Mouth_rig_shw",  "C_object00_Mouth_rig_skn", "C_Mouth")
if __name__ == "__main__":
    custom_finalize()
