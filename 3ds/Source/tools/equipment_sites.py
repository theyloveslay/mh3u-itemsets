"""ARM11 Equipment Sets bridges, verified against the owned regional code."""
from pathlib import Path
import struct,json
ROOT=Path(__file__).resolve().parents[1]
ADDRESSES=[0x3d3540,0x3d3788,0x3f3f30,0x3f53e0,0x613c1c,0x613f54,0x61418c,0x6141fc,0x615674,0x6156e4,0x615c14,0x615c84,0x616134,0x616158,0x616180,0x6163d8,0x616444,0x975668,0x9757ec,0x998ff0,0x999a2c,0x99a364,0x99a96c,0x99be64,0x99d8a8]
def arm_imm(w):
 n=w&255;r=((w>>8)&15)*2;return ((n>>r)|(n<<(32-r)))&0xffffffff if r else n

def generate(code,us):
 def word(a):return struct.unpack_from('<I',code,a-0x100000)[0]
 asm=['.syntax unified','.arm','.text'];hooks={};patches={};evidence=[]
 def save(label):
  asm.extend([f'.global {label}',f'.type {label},%function',label+':','push {r0-r12,lr}','mrs r12,apsr','push {r12}','sub sp,sp,#4','mov r4,sp','bic sp,sp,#7'])
 def restore():asm.extend(['mov sp,r4','add sp,sp,#4','pop {r12}','msr APSR_nzcvq,r12','pop {r0-r12,lr}'])
 for a in ADDRESSES:
  w=word(a);assert code[a-0x100000-4:a-0x100000+8]==us[a-0x100000-4:a-0x100000+8],hex(a)
  assert (w&0xfff00000)==0xe2800000,hex(w)
  rd=w>>12&15;rn=w>>16&15;label=f'eq_address_{a:08x}';hooks[a]=label
  save(label)
  # Retrieve the interrupted source from the saved r0-r12 array (SP+8).
  asm.extend([f'ldr r0,[r4,#{8+rn*4}]',f'add r0,r0,#{arm_imm(w)}','bl equipment_address',f'str r0,[r4,#{8+rd*4}]'])
  restore();asm.extend(['ldr pc,[pc,#-4]',f'.word 0x{a+4:x}'])
  evidence.append({'site':hex(a),'word':hex(w),'rn':rn,'rd':rd,'immediate':arm_imm(w),'handler':label})
 # One read uses hunter+4F00 with two halfword offsets. Redirect its base,
 # retaining the exact partial-base convention expected by the native code.
 a=0x5ffb78;w=word(a);assert w==struct.unpack_from('<I',us,a-0x100000)[0];label='eq_partial_005ffb78';hooks[a]=label
 save(label);asm.extend(['ldr r0,[r4,#8]','add r0,r0,#0x4f00','add r0,r0,#0xa8','bl equipment_address','sub r0,r0,#0xa8','str r0,[r4,#8]']);restore();asm.extend(['ldr pc,[pc,#-4]',f'.word 0x{a+4:x}'])
 # Mutation checkpoints mirror the native 24 before any other subsystem sees
 # changed references; the save-copy checkpoint also commits extra records.
 for a,callee in [(0x999018,'equipment_mirror'),(0x99a4b0,'equipment_mirror'),(0x99bf30,'equipment_mirror'),(0x99d8dc,'equipment_mirror'),(0x99dd20,'equipment_invalidate'),(0x99dd94,'equipment_tick')]:
  assert word(a)==struct.unpack_from('<I',us,a-0x100000)[0];label=f'eq_checkpoint_{a:08x}';hooks[a]=label
  save(label);asm.append('bl '+callee);restore();asm.extend([f'.word 0x{word(a):08x}','ldr pc,[pc,#-4]',f'.word 0x{a+4:x}'])
 # No inventory/pouch counts are touched. These are solely set menu bounds,
 # the eight-row name renderer and all-set reference/deco scans.
 counts=[0x3f3f00,0x613ec0,0x6155b4,0x615814,0x615b34,0x6160c0,0x616390,0x99bf28,0x99bf68,0x99d8d4,0x99ce5c,0x99d1a0]
 for a in counts:
  w=word(a);assert arm_imm(w)==24 and w&0x0ff00000==0x03500000,hex(a)
  assert w==struct.unpack_from('<I',us,a-0x100000)[0]
  patches[a]=(w&0xfffff000)|120
 for a in [0x613ec4,0x6155b8,0x61581c,0x615b38,0x6160c8]:
  w=word(a);assert arm_imm(w) in [23,24] and (w&0x0fe00000)==0x03a00000
  patches[a]=(w&0xfffff000)|119
 a=0x60c1d0;assert word(a)==0xe3a02018;patches[a]=0xe3a02078
 # Keep first-24 character initialization/serialization loops at 24.
 asm.append('.ltorg');result={'hooks':hooks,'patches':patches,'address_bridges':evidence}
 (ROOT/'src/equipment_bridges.S').write_text('\n'.join(asm)+'\n');return result
