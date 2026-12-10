import json
import os
import re
import maya.cmds as cmds

WINDOW_NAME = "chara_face_tool"
REF_GRP = "GRP_reference_points_face"
GEO_GRP = "GRP_face_geo"

try:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    SCRIPT_DIR = cmds.internalVar(userScriptDir=True)

REF_JSON_PATH = os.path.join(SCRIPT_DIR, "face_ref_points.json")

PLANE_DATA = {
    "l_eye": {"pos": (-1, 2, 0), "ctrl_offset": (0, 0.8, 0), "folder": "l_eye", "mat": "MAT_chara_l_eye"},
    "r_eye": {"pos": (1, 2, 0), "ctrl_offset": (0, 0.8, 0), "folder": "r_eye", "mat": "MAT_chara_r_eye"},
    "mouth": {"pos": (0, 0, 0), "ctrl_offset": (0, -0.8, 0), "folder": "mouth", "mat": "MAT_chara_mouth"},
}

SHRINKWRAP_ATTRS = (
    "continuity",
    "smoothUVs",
    "keepBorder",
    "boundaryRule",
    "keepHardEdge",
    "propagateEdgeHardness",
    "keepMapBorders",
)


def find_exr_sequence(folder):
    if not os.path.isdir(folder):
        return None

    sequences = {}
    for filename in os.listdir(folder):
        match = re.match(r"^(.*?)(\d+)\.exr$", filename, re.IGNORECASE)
        if match:
            key = (match.group(1), len(match.group(2)))
            sequences.setdefault(key, []).append((int(match.group(2)), filename))

    if not sequences:
        return None

    _, items = max(sequences.items(), key=lambda x: len(x[1]))
    items.sort(key=lambda x: x[0])

    return {
        "pattern": os.path.join(folder, items[0][1]).replace("\\", "/"),
        "first": items[0][0],
        "last": items[-1][0],
    }


def create_ref_points(use_json=False):
    saved_data = {}
    if use_json:
        if not os.path.isfile(REF_JSON_PATH):
            cmds.warning(f"[Chara Face] JSON file not found: {REF_JSON_PATH}")
            return
        with open(REF_JSON_PATH, "r") as f:
            saved_data = json.load(f)

    cmds.undoInfo(openChunk=True, chunkName="Create Face Reference Points")
    try:
        grp = REF_GRP if cmds.objExists(REF_GRP) else cmds.group(empty=True, name=REF_GRP)
        refs = []

        for name, data in PLANE_DATA.items():
            ref_name = f"REF_{name}"
            exists = cmds.objExists(ref_name)
            loc = ref_name if exists else cmds.spaceLocator(name=ref_name)[0]

            if cmds.listRelatives(loc, parent=True) != [grp]:
                cmds.parent(loc, grp)

            if name in saved_data:
                cmds.setAttr(f"{loc}.translate", *saved_data[name]["pos"], type="double3")
                cmds.setAttr(f"{loc}.rotate", *saved_data[name]["rot"], type="double3")
                cmds.setAttr(f"{loc}.scale", *saved_data[name]["scl"], type="double3")
            elif not exists:
                cmds.setAttr(f"{loc}.translate", *data["pos"], type="double3")

            cmds.setAttr(f"{loc}.localScale", 0.3, 0.3, 0.3, type="double3")
            cmds.setAttr(f"{loc}.overrideEnabled", True)
            cmds.setAttr(f"{loc}.overrideColor", 17)
            refs.append(loc)

        cmds.select(refs, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True)


def save_ref_points():
    ref_data = {}
    for name in PLANE_DATA:
        ref_name = f"REF_{name}"
        if cmds.objExists(ref_name):
            ref_data[name] = {
                "pos": cmds.xform(ref_name, query=True, worldSpace=True, translation=True),
                "rot": cmds.xform(ref_name, query=True, worldSpace=True, rotation=True),
                "scl": cmds.xform(ref_name, query=True, worldSpace=True, scale=True),
            }

    if not ref_data:
        cmds.warning("[Chara Face] No REF_* points found in scene to save.")
        return

    with open(REF_JSON_PATH, "w") as f:
        json.dump(ref_data, f, indent=4)

    print(f"[Chara Face] Reference points saved to: {REF_JSON_PATH}")


def get_spawn_transform(name, default_pos):
    ref_name = f"REF_{name}"
    if cmds.objExists(ref_name):
        pos = cmds.xform(ref_name, query=True, worldSpace=True, translation=True)
        rot = cmds.xform(ref_name, query=True, worldSpace=True, rotation=True)
        scl = cmds.xform(ref_name, query=True, worldSpace=True, scale=True)
        return pos, (rot[0] + 90, rot[1], rot[2]), scl
    return default_pos, (90, 0, 0), (1, 1, 1)


def set_shadow_flags(geo_name):
    flags = {"castsShadows": False, "receiveShadows": True, "aiSelfShadows": False}
    for shape in cmds.listRelatives(geo_name, shapes=True, fullPath=True) or []:
        for attr, value in flags.items():
            if cmds.attributeQuery(attr, node=shape, exists=True):
                cmds.setAttr(f"{shape}.{attr}", value)


def create_material(name, sequence):
    shader = cmds.shadingNode("aiStandardSurface", asShader=True, name=name)
    sg = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name=f"{name}_sg")
    cmds.connectAttr(f"{shader}.outColor", f"{sg}.surfaceShader", force=True)

    file_node = cmds.shadingNode("file", asTexture=True, isColorManaged=True, name=f"{name}_file")
    place_node = cmds.shadingNode("place2dTexture", asUtility=True, name=f"{name}_place2d")
    cmds.defaultNavigation(connectToExisting=True, source=place_node, destination=file_node)

    cmds.setAttr(f"{file_node}.fileTextureName", sequence["pattern"], type="string")
    cmds.setAttr(f"{file_node}.useFrameExtension", True)
    cmds.connectAttr(f"{file_node}.outColor", f"{shader}.baseColor", force=True)

    for ch in ("R", "G", "B"):
        cmds.connectAttr(f"{file_node}.outAlpha", f"{shader}.opacity{ch}", force=True)

    return sg, file_node


def apply_shrinkwrap(geo_name, target_geo, offset=0.005):
    existing_sw = [d for d in (cmds.listHistory(geo_name) or []) if cmds.nodeType(d) == "shrinkWrap"]
    if existing_sw:
        cmds.delete(existing_sw)

    target_shapes = cmds.listRelatives(target_geo, shapes=True, noIntermediate=True) or []
    if not target_shapes:
        return None

    sw = cmds.deformer(geo_name, type="shrinkWrap", name=f"{geo_name}_shrinkwrap")[0]
    cmds.setAttr(f"{sw}.projection", 4)
    cmds.setAttr(f"{sw}.closestIfNoIntersection", True)
    cmds.setAttr(f"{sw}.offset", offset)
    cmds.setAttr(f"{sw}.targetSmoothLevel", 1)

    if cmds.attributeQuery("shapePreservationEnable", node=sw, exists=True):
        cmds.setAttr(f"{sw}.shapePreservationEnable", True)
        cmds.setAttr(f"{sw}.shapePreservationSteps", 4)
        cmds.setAttr(f"{sw}.shapePreservationReprojection", 1)

    cmds.connectAttr(f"{target_shapes[0]}.worldMesh[0]", f"{sw}.targetGeom", force=True)
    for attr in SHRINKWRAP_ATTRS:
        cmds.connectAttr(f"{target_shapes[0]}.{attr}", f"{sw}.{attr}", force=True)

    return sw


def create_controller(name, offset, sequence, parent_plane, sw_node=None, sw_enabled=False, sw_offset=0.005):
    ctrl = cmds.spaceLocator(name=f"CTRL_{name}")[0]
    cmds.parent(ctrl, parent_plane, relative=True)
    cmds.setAttr(f"{ctrl}.translate", offset[0], 0, -offset[1], type="double3")
    cmds.setAttr(f"{ctrl}.localScale", 0.25, 0.25, 0.25, type="double3")
    cmds.makeIdentity(ctrl, apply=True, translate=True, rotate=True, scale=True)

    for attr in ("tx", "ty", "tz", "rx", "ry", "rz", "sx", "sy", "sz"):
        cmds.setAttr(f"{ctrl}.{attr}", lock=True, keyable=False, channelBox=False)

    cmds.addAttr(
        ctrl,
        longName="image_index",
        niceName="Image Index",
        attributeType="long",
        minValue=sequence["first"],
        maxValue=sequence["last"],
        defaultValue=sequence["first"],
        keyable=True,
    )
    cmds.addAttr(
        ctrl,
        longName="activate",
        niceName="Shrinkwrap",
        attributeType="bool",
        defaultValue=sw_enabled,
        keyable=True,
    )
    cmds.addAttr(
        ctrl,
        longName="offset",
        niceName="Offset",
        attributeType="float",
        defaultValue=sw_offset,
        keyable=True,
    )

    cmds.setAttr(f"{ctrl}.activate", sw_enabled)
    cmds.setAttr(f"{ctrl}.offset", sw_offset)

    if sw_node and cmds.objExists(sw_node):
        cmds.connectAttr(f"{ctrl}.activate", f"{sw_node}.envelope", force=True)
        cmds.connectAttr(f"{ctrl}.offset", f"{sw_node}.offset", force=True)

    return ctrl


def build_face_setup(subdivisions, texture_root, use_shrinkwrap, target_geo, sw_offset, close_ui=False):
    if not texture_root or not os.path.isdir(texture_root):
        cmds.warning("[Chara Face] Invalid texture root folder.")
        return False

    has_valid_target = bool(target_geo and cmds.objExists(target_geo))
    if use_shrinkwrap and not has_valid_target:
        cmds.warning("[Chara Face] Invalid or missing target geometry for Shrinkwrap.")
        return False

    if not cmds.pluginInfo("mtoa", query=True, loaded=True):
        cmds.loadPlugin("mtoa", quiet=True)

    cmds.undoInfo(openChunk=True, chunkName="Create Chara Face")
    try:
        geo_grp = GEO_GRP if cmds.objExists(GEO_GRP) else cmds.group(empty=True, name=GEO_GRP)
        ctrls = []

        for name, data in PLANE_DATA.items():
            seq = find_exr_sequence(os.path.join(texture_root, data["folder"]))
            if not seq:
                cmds.warning(f"[Chara Face] No EXR sequence found in: {data['folder']}")
                continue

            pos, rot, scl = get_spawn_transform(name, data["pos"])
            plane = cmds.polyPlane(
                name=f"GEO_{name}",
                width=1,
                height=1,
                subdivisionsX=subdivisions,
                subdivisionsY=subdivisions,
                constructionHistory=True,
            )[0]

            cmds.parent(plane, geo_grp)
            cmds.setAttr(f"{plane}.translate", *pos, type="double3")
            cmds.setAttr(f"{plane}.rotate", *rot, type="double3")
            cmds.setAttr(f"{plane}.scale", *scl, type="double3")
            set_shadow_flags(plane)

            sw_node = apply_shrinkwrap(plane, target_geo, sw_offset) if has_valid_target else None
            sg, file_node = create_material(data["mat"], seq)
            cmds.sets(plane, edit=True, forceElement=sg)

            ctrl = create_controller(
                name=name,
                offset=data["ctrl_offset"],
                sequence=seq,
                parent_plane=plane,
                sw_node=sw_node,
                sw_enabled=use_shrinkwrap and has_valid_target,
                sw_offset=sw_offset,
            )
            cmds.connectAttr(f"{ctrl}.image_index", f"{file_node}.frameExtension", force=True)
            ctrls.append(ctrl)

        if cmds.objExists(REF_GRP):
            cmds.delete(REF_GRP)

        if ctrls:
            cmds.select(ctrls, replace=True)

        if close_ui and cmds.window(WINDOW_NAME, exists=True):
            cmds.deleteUI(WINDOW_NAME)

        return True
    finally:
        cmds.undoInfo(closeChunk=True)


def show_ui():
    if cmds.window(WINDOW_NAME, exists=True):
        cmds.deleteUI(WINDOW_NAME)

    win = cmds.window(WINDOW_NAME, title="Chara Face Setup", sizeable=False, width=360)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnOffset=("both", 10))
    cmds.separator(height=2, style="none")

    cmds.frameLayout(label="1. Reference Points", marginWidth=8, marginHeight=8)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=4)
    cmds.button(
        label="Create Reference Points",
        height=28,
        backgroundColor=(0.55, 0.50, 0.30),
        command=lambda *_: create_ref_points(use_json=False),
    )
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=1, columnAttach=[(1, "right", 2), (2, "left", 2)])
    cmds.button(
        label="Save Refs (JSON)",
        width=160,
        height=24,
        backgroundColor=(0.42, 0.42, 0.30),
        command=lambda *_: save_ref_points(),
    )
    cmds.button(
        label="Load Refs (JSON)",
        width=160,
        height=24,
        backgroundColor=(0.42, 0.42, 0.30),
        command=lambda *_: create_ref_points(use_json=True),
    )
    cmds.setParent("..")
    cmds.setParent("..")
    cmds.setParent("..")

    cmds.frameLayout(label="2. Geometry & Textures", marginWidth=8, marginHeight=8)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=6)
    subdiv_slider = cmds.intSliderGrp(
        label="Subdivisions",
        field=True,
        minValue=1,
        maxValue=50,
        value=10,
        columnWidth3=(75, 45, 195),
    )

    def browse(*_):
        folder = cmds.fileDialog2(fileMode=3, dialogStyle=2, caption="Select Texture Root")
        if folder:
            cmds.textFieldButtonGrp(path_field, edit=True, text=os.path.normpath(folder[0]))

    path_field = cmds.textFieldButtonGrp(
        label="Textures",
        buttonLabel="...",
        columnWidth3=(75, 205, 35),
        buttonCommand=browse,
    )
    cmds.setParent("..")
    cmds.setParent("..")

    cmds.frameLayout(label="3. Shrinkwrap", marginWidth=8, marginHeight=8)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=6)

    def get_selected_geo(*_):
        sel = cmds.ls(selection=True, type="transform")
        if sel and cmds.listRelatives(sel[0], shapes=True, type="mesh"):
            cmds.textFieldButtonGrp(target_field, edit=True, text=sel[0])
        else:
            cmds.warning("[Chara Face] Please select a valid mesh.")

    target_field = cmds.textFieldButtonGrp(
        label="Target Geo",
        buttonLabel="Get",
        columnWidth3=(75, 205, 35),
        buttonCommand=get_selected_geo,
    )
    sw_check = cmds.checkBox(
        label="Enable Shrinkwrap by Default",
        value=False,
        changeCommand=lambda state: cmds.floatSliderGrp(offset_slider, edit=True, enable=state),
    )
    offset_slider = cmds.floatSliderGrp(
        label="Offset",
        field=True,
        enable=False,
        minValue=0.0,
        maxValue=0.5,
        value=0.005,
        precision=3,
        columnWidth3=(75, 45, 195),
    )
    cmds.setParent("..")
    cmds.setParent("..")

    def get_ui_args():
        return (
            cmds.intSliderGrp(subdiv_slider, query=True, value=True),
            cmds.textFieldButtonGrp(path_field, query=True, text=True),
            cmds.checkBox(sw_check, query=True, value=True),
            cmds.textFieldButtonGrp(target_field, query=True, text=True),
            cmds.floatSliderGrp(offset_slider, query=True, value=True),
        )

    cmds.rowLayout(numberOfColumns=2, adjustableColumn=1, columnAttach=[(1, "right", 2), (2, "left", 2)])
    cmds.button(
        label="Create",
        width=168,
        height=34,
        backgroundColor=(0.35, 0.55, 0.35),
        command=lambda *_: build_face_setup(*get_ui_args(), close_ui=False),
    )
    cmds.button(
        label="Create & Close",
        width=168,
        height=34,
        backgroundColor=(0.35, 0.45, 0.60),
        command=lambda *_: build_face_setup(*get_ui_args(), close_ui=True),
    )
    cmds.setParent("..")
    cmds.separator(height=4, style="none")

    cmds.showWindow(win)


show_ui()