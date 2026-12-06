import bpy
from collections import Counter
s=bpy.data.objects['MilkFrog | skin'];print('VALIDATE',s.data.validate(verbose=True));print('data',s.matrix_world,[(m.name,m.type) for m in s.modifiers]);print('arm rig',bpy.data.objects['MilkFrog_Rig'].matrix_world)
