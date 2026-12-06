# Scene-building helpers for video_004 (Empty Fort). Blender 5.2, Cycles CPU.
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.getcwd())          # project folder
PIPE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, PIPE)
import bpy, bmesh, math, mathutils, os, glob
from mathutils import Vector, Euler
TEX=ROOT+"/assets/tex"

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.resolution_x=720; s.render.resolution_y=1280; s.render.fps=30
    return s

def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def coll(name):
    c=bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c

def pbr(name, folder, scale=1.0, tint=None, bump=1.0, rough_mul=1.0, world=True, box=False):
    """Poly Haven texture set -> principled material using object/world coords (no UV dependence)."""
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links
    bsdf=N["Principled BSDF"]
    d=glob.glob(f"{TEX}/{folder}/**/*_diff_1k.jpg",recursive=True)[0]; base=d.replace("_diff_1k.jpg","")
    tc=N.new("ShaderNodeTexCoord"); mp=N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(1/scale,)*3
    L.new(tc.outputs["Object" if not world else "Generated"] if False else tc.outputs["Object"], mp.inputs["Vector"])
    def img(path, col=False):
        t=N.new("ShaderNodeTexImage"); t.image=bpy.data.images.load(path, check_existing=True)
        if not col: t.image.colorspace_settings.name="Non-Color"
        t.projection='BOX'; t.projection_blend=0.25
        L.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    dc=img(base+"_diff_1k.jpg",True)
    col_out=dc.outputs["Color"]
    if tint:
        mix=N.new("ShaderNodeMix"); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'; mix.inputs["Factor"].default_value=1.0
        mix.inputs["B"].default_value=(*tint,1); L.new(col_out,mix.inputs["A"]); col_out=mix.outputs["Result"]
    L.new(col_out,bsdf.inputs["Base Color"])
    r=img(base+"_rough_1k.jpg"); 
    if rough_mul!=1.0:
        mm=N.new("ShaderNodeMath"); mm.operation='MULTIPLY'; mm.inputs[1].default_value=rough_mul; L.new(r.outputs["Color"],mm.inputs[0]); L.new(mm.outputs[0],bsdf.inputs["Roughness"])
    else: L.new(r.outputs["Color"],bsdf.inputs["Roughness"])
    n=img(base+"_nor_gl_1k.jpg"); nm=N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value=bump
    L.new(n.outputs["Color"],nm.inputs["Color"]); L.new(nm.outputs["Normal"],bsdf.inputs["Normal"])
    return m

def flat(name, rgb, rough=0.6, metal=0.0, emit=None, emit_str=0.0, noise=0.08, nscale=3.0):
    """Solid colour material with subtle procedural variation (no flat CG look)."""
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links
    b=N["Principled BSDF"]; b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    if noise>0:
        tc=N.new("ShaderNodeTexCoord"); nz=N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=nscale; nz.inputs["Detail"].default_value=6
        L.new(tc.outputs["Object"],nz.inputs["Vector"])
        mr=N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value=1-noise; mr.inputs["To Max"].default_value=1+noise
        L.new(nz.outputs["Fac"],mr.inputs["Value"])
        mix=N.new("ShaderNodeMix"); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'; mix.inputs["Factor"].default_value=1
        mix.inputs["A"].default_value=(*rgb,1)
        cv=N.new("ShaderNodeCombineColor"); 
        for k in ("Red","Green","Blue"): L.new(mr.outputs["Result"],cv.inputs[k])
        L.new(cv.outputs["Color"],mix.inputs["B"]); L.new(mix.outputs["Result"],b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value=(*rgb,1)
    if emit: b.inputs["Emission Color"].default_value=(*emit,1); b.inputs["Emission Strength"].default_value=emit_str
    return m

def import_glb(path, loc=(0,0,0), rot=(0,0,0), scale=1.0, c=None, name=None):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new=[o for o in bpy.data.objects if o not in before]
    root=bpy.data.objects.new(name or os.path.basename(path)[:30], None); link(root, c)
    for o in new:
        if o.parent is None: o.parent=root
        if c:
            for uc in list(o.users_collection): uc.objects.unlink(o)
            c.objects.link(o)
    root.location=loc; root.rotation_euler=rot; root.scale=(scale,)*3
    return root, new

def box(name, size, loc, mat=None, c=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.active_object; o.name=name; o.scale=size
    bpy.ops.object.transform_apply(scale=True)
    if bevel>0:
        md=o.modifiers.new("bv","BEVEL"); md.width=bevel; md.segments=2
    if mat: o.data.materials.append(mat)
    if c:
        for uc in list(o.users_collection): uc.objects.unlink(o)
        c.objects.link(o)
    return o

def sun(energy=4.0, rot=(math.radians(50),0,math.radians(30)), color=(1,0.92,0.8), angle=1.5):
    l=bpy.data.lights.new("Sun","SUN"); l.energy=energy; l.color=color; l.angle=math.radians(angle)
    o=link(bpy.data.objects.new("Sun",l)); o.rotation_euler=rot; return o

def sky_world(strength=1.0, sun_elev=30, sun_rot=30, haze=None, alt=0):
    w=bpy.data.worlds.new("Sky"); bpy.context.scene.world=w; w.use_nodes=True
    N=w.node_tree.nodes; L=w.node_tree.links; bg=N["Background"]
    sk=N.new("ShaderNodeTexSky")
    try: sk.sky_type='MULTIPLE_SCATTERING'
    except Exception:
        try: sk.sky_type='NISHITA'
        except Exception: pass
    sk.sun_elevation=math.radians(sun_elev); sk.sun_rotation=math.radians(sun_rot)
    try: sk.air_density=1.0; sk.aerosol_density=(haze or 2.0)
    except Exception:
        try: sk.dust_density=(haze or 2.0)
        except Exception: pass
    L.new(sk.outputs["Color"],bg.inputs["Color"]); bg.inputs["Strength"].default_value=strength
    return w, sk

def cam(name="Cam", lens=24, loc=(0,-10,2), target=(0,0,1.5)):
    cd=bpy.data.cameras.new(name); cd.lens=lens; cd.sensor_width=36; cd.sensor_fit='HORIZONTAL'
    cd.clip_start=0.05; cd.clip_end=40000
    o=link(bpy.data.objects.new(name,cd)); o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.camera=o; return o

def look(o, loc, target, roll=0):
    o.location=loc; q=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y'); e=q.to_euler(); 
    if roll: e.rotate_axis('Z',math.radians(roll))
    o.rotation_euler=e

def cycles(samples=24, threshold=0.03, bounces=(3,2,1,8)):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles
    c.device='CPU'; c.samples=samples; c.use_adaptive_sampling=True; c.adaptive_threshold=threshold
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
    try: c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='ACCURATE'
    except Exception: pass
    c.max_bounces=bounces[0]; c.diffuse_bounces=bounces[1]; c.glossy_bounces=bounces[2]; c.transparent_max_bounces=bounces[3]
    c.transmission_bounces=2; c.volume_bounces=0; c.caustics_reflective=False; c.caustics_refractive=False
    c.use_light_tree=True; c.blur_glossy=1.0; c.sample_clamp_indirect=6.0
    s.render.use_persistent_data=True
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    s.render.threads_mode='AUTO'
