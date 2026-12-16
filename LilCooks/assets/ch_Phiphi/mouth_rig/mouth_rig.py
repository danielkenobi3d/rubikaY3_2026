from RMPY.rig.biped.rig import arm
from RMPY.rig import rigOutput
import maya.mel as mel
from builder.pipeline import environment
from RMPY.core import data_save_load
from RMPY.creators import shrinkWrap
import pymel.core as pm
from rubikaY3_2026.LilCooks.assets.ch_Phiphi.mouth_rig import pinPoints
import importlib
importlib.reload(pinPoints)
def buildWrap():
    # rig_output = rigOutput.RigOutput()
    # env = environment.Environment()
    # data_save_load.load_skin_cluster('C_Mouth')

    shrink_wrap = shrinkWrap.ShrinkWrap()
    shrink_wrap.geo_base('C_Mouth', target = 'C_Head')
    shrink_wrap.node.projection.set(4)
    shrink_wrap.load('C_C_Mouth00_Mouth_rig_shw')


def save_data():
    shrink_wrap = shrinkWrap.ShrinkWrap.by_node('C_Mouth')
    shrink_wrap.save()


def build():
    list_of_points = pm.ls('C_mouth00_reference_pnt')
    attach_points = pinPoints.PinPoints()
    attach_points.create_point_base(*list_of_points, geometry='C_Head')

    buildWrap()



if __name__=='__main__':
    save_data()




