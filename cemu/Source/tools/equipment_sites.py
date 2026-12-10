"""Generate verified, per-region effective-address bridges for Equipment Sets.
Native input, preview, equip, keyboard and reference-remap code stays native.
"""
from pathlib import Path
import struct,json,sys,hashlib,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_rpx import sections
ROOT=Path(__file__).resolve().parents[1]
US=Path(os.environ.get('MH3U_US_RPX',str(Path(__file__).resolve().parents[2]/'mh3u-inputs/MH3G_Cafe_US.rpx')))
EU=Path(os.environ.get('MH3U_EU_RPX',str(Path(__file__).resolve().parents[2]/'upload/MH3G_Cafe_EU(1).rpx')))
def generate(region):
 assert hashlib.sha256(US.read_bytes()).hexdigest()=='39f04242e113c807e5e9a25b85c8f4c5a1130f9b55d1b8d2facca650f4605236'
 if region=='EU':assert hashlib.sha256(EU.read_bytes()).hexdigest()==json.loads((ROOT/'regions/EU_v32.json').read_text())['source_rpx_sha256']
 us=next(s for s in sections(US) if s['name']=='.text');target=next(s for s in sections(US if region=='US' else EU) if s['name']=='.text')
 base=us['addr'];data=us['data'];code=target['data']
 def word(a):return struct.unpack_from('>I',data,a-base)[0]
 def mapped(a):
  b=a if region=='US' else a-0x88
  assert struct.unpack_from('>I',code,b-target['addr'])[0]==word(a),(hex(a),hex(b))
  # All expansion targets lie in the verified common post-update code range.
  assert code[b-target['addr']:b-target['addr']+12]==data[a-base:a-base+12],hex(a)
  return b
 sites=[]
 for a in range(0x2190000,0x2705664,4):
  if not (0x2190000<=a<0x21a0000 or 0x21f9000<=a<0x2203000 or 0x26a7d94<=a<0x26a8000 or 0x27042e0<=a<0x2705664):continue
  w=word(a);op=w>>26;imm=w&65535
  if op in [14,40,41,42,44,45] and 0x4fa8<=imm<=0x4fe0:sites.append(a)
 sites.extend([0x0265f82c,0x026887e8,0x0274ac10])
 assembly=['.text','.balign 4'];hooks={};patches={};evidence=[]
 for a in sites:
  w=word(a);op=w>>26;rt=(w>>21)&31;ra=(w>>16)&31;imm=w&65535;at=mapped(a);name=f'eq_address_{a:08x}';hooks[at]=name
  assert ra not in [0,1] and rt!=1
  assembly.extend([f'.global {name}',name+':','stwu 1,-160(1)','stw 0,8(1)','mflr 0','stw 0,12(1)','mfcr 0','stw 0,16(1)','mfctr 0','stw 0,20(1)','mfxer 0','stw 0,24(1)','stmw 2,32(1)',f'addi 3,{ra},{imm}','bl equipment_address','stw 3,28(1)','lwz 0,24(1)','mtxer 0','lwz 0,20(1)','mtctr 0','lwz 0,16(1)','mtcr 0','lwz 0,12(1)','mtlr 0','lwz 0,8(1)','lmw 2,32(1)'])
  if op==14:assembly.append(f'lwz {rt},28(1)')
  else:
   assert not(op in [41,45] and rt==12)
   assembly.append('lwz 12,28(1)')
   assembly.append(f'{ {40:"lhz",41:"lhz",42:"lha",44:"sth",45:"sth"}[op]} {rt},0(12)')
   if op in [41,45]:assembly.append(f'mr {ra},12')
   if rt!=12 and not(op in [41,45] and ra==12):assembly.append('lwz 12,72(1)')
  assembly.extend(['addi 1,1,160',f'b eq_native_{at+4:08x}'])
  evidence.append({'US':hex(a),'target':hex(at),'word':hex(w),'wrapper':name})
 # Mirror native entries immediately after mutation, including character
 # initialization and inventory changes that occur outside an Item Box frame.
 for a in [0x02199774,0x0219cfbc,0x0219d014,0x0219d1c4]:
  at=mapped(a);name=f'eq_sync_{a:08x}';hooks[at]=name
  assembly.extend([f'.global {name}',name+':','stwu 1,-160(1)','stw 0,8(1)','mflr 0','stw 0,12(1)','mfcr 0','stw 0,16(1)','mfctr 0','stw 0,20(1)','mfxer 0','stw 0,24(1)','stmw 2,32(1)','bl equipment_mirror','lwz 0,24(1)','mtxer 0','lwz 0,20(1)','mtctr 0','lwz 0,16(1)','mtcr 0','lwz 0,12(1)','mtlr 0','lwz 0,8(1)','lmw 2,32(1)','addi 1,1,160',f'.long 0x{word(a):08x}',f'b eq_native_{at+4:08x}'])
 # Counts in reference/decorations scans and the Equipment Sets controllers.
 counts=[]
 for a in list(range(0x219c300,0x219d1d4,4))+list(range(0x21fa8fc,0x21fbff0,4)):
  w=word(a);op=w>>26;imm=w&65535
  if op in [10,11] and imm==24:counts.append((a,120))
 # Selection-state count, navigation clamps, and the list's page total.
 counts.extend([(0x21f9968,120),(0x21fac28,119),(0x21fb064,119),(0x21fb2e8,119),(0x21fb9f8,119),(0x21fbe18,119),(0x26a7dd4,15)])
 for a,n in counts:
  at=mapped(a);patches[at]=(word(a)&0xffff0000)|n
 # Tavern: configure four rows at its native call, before selection drawing.
 at=mapped(0x02687e1c);assert word(0x02687e1c)==0x38a00003;patches[at]=0x38a00004
 # Two verified native character-copy boundaries. Save before fixed hunter
 # serialization; invalidate our RAM table after native character import.
 for a,name,kind in [(0x2199d88,'eq_save_entry','save'),(0x2199dd4,'eq_load_entry','load')]:
  at=mapped(a);hooks[at]=name
  # Save all argument registers; preserve native r3-r10 and original LR.
  assembly.extend([f'.global {name}',name+':','stwu 1,-64(1)','mflr 0','stw 0,60(1)','stmw 3,8(1)'] if False else [])
  # Explicit 3..10 saves fit the Cafe outgoing caller frame.
  assembly.extend([f'.global {name}',name+':','stwu 1,-64(1)','mflr 0','stw 0,60(1)']+[f'stw {r},{8+4*(r-3)}(1)' for r in range(3,11)])
  if kind=='save':assembly.append('bl equipment_save_barrier')
  assembly.extend([f'lwz {r},{8+4*(r-3)}(1)' for r in range(3,11)])
  if kind=='load':
   assembly.extend(['bl eq_original_load','stw 3,44(1)','lwz 3,8(1)','bl equipment_load_done','lwz 3,44(1)'])
   # Native function's return is void; keep r3 as original native return via
   # a separate saved slot for compatibility with its callers.
  assembly.extend(['lwz 0,60(1)','mtlr 0','addi 1,1,64'])
  if kind=='save':assembly.extend([f'.long 0x{word(a):08x}',f'b eq_native_{at+4:08x}'])
  else:assembly.append('blr');assembly.extend(['.global eq_original_load','eq_original_load:',f'.long 0x{word(a):08x}',f'b eq_native_{at+4:08x}'])
 (ROOT/'src/eq_trampolines.s').write_text('\n'.join(assembly)+'\n')
 result={'region':region,'hooks':hooks,'patches':patches,'address_bridges':evidence,'US_sha256':hashlib.sha256(US.read_bytes()).hexdigest(),'target_sha256':hashlib.sha256((US if region=='US' else EU).read_bytes()).hexdigest()}
 (ROOT/f'equipment-sites-{region}.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':generate(sys.argv[1] if len(sys.argv)>1 else 'US')
