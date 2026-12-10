"""Execute compiled redirection bridges and real native equipment operations.
Game rendering, keyboard service and Cafe filesystem endpoints are simulated.
Native equipment registration, reference remaps and decoration cleanup execute.
"""
from game_harness import *
from pathlib import Path
import sys,copy
sys.path.insert(0,str(ROOT/'tools'))
from inspect_rpx import sections
from unicorn import UC_HOOK_MEM_WRITE
import os
TEXT=next(s['data'] for s in sections(os.environ.get('MH3U_US_RPX',str(ROOT.parent/'mh3u-inputs/MH3G_Cafe_US.rpx'))) if s['name']=='.text')
SITES=json.loads((ROOT/'equipment-sites-US.json').read_text())
class Equipment(Game):
 def __init__(self,files=None):
  super().__init__(files)
  imports={site:bytes(self.u.mem_read(site,4)) for site in [0x02bdbf18,0x02935b84,0x02bdcef8,0x02bdc56c,0x02bdcff8,0x02bdce88,0x02bdd1ec]}
  self.u.mem_write(0x02000020,TEXT)
  for site,word in imports.items():self.u.mem_write(site,word)
  for a,name in MANIFEST['hooks'].items():
   at=int(a,16);self.write32(at,0x48000000|((SYMS[name]-at)&0x3fffffc))
  for a,word in SITES['patches'].items():self.write32(int(a),word)
  self.u.mem_map(0x4000000,0x10000)
  self.write32(0x101fdb9c,0x11090000)
  self.write32(0x10314578,0x11070000)
  self.copied=[];self.buttons=0;self.repeat=0
  self.u.mem_write(UD+0x4fe0,b'\xff'*1824)
  self.u.mem_write(UD+0x5700,b'\xa5'*0x100)
 def hook(self,uc,address,size,data):
  if address==0x0221a1c8:self.return_(int(bool(self.buttons&self.reg(4))));return
  if address==0x0221a2d8:self.return_(int(bool(self.repeat&self.reg(4))));return
  if address in [0x021f0cb8,0x021f98e4,0x020bfc74]:self.return_(0);return
  if address==0x0219ceb4:self.return_(0x123);return
  if address==0x02146cc0:self.return_(0);return
  if address==0x04007ef8:
   out,source,count=self.reg(3),self.reg(4),self.reg(5);self.u.mem_write(out,bytes(self.u.mem_read(source,count)));self.copied.append((out,source,count));self.return_(out);return
  super().hook(uc,address,size,data)
 def native(self,address,args):
  self.u.reg_write(p.UC_PPC_REG_1,0x1201f000);self.u.reg_write(p.UC_PPC_REG_LR,STOP)
  keep={i:0xabc00000+i for i in range(14,32)}
  for i,v in keep.items():self.u.reg_write(getattr(p,f'UC_PPC_REG_{i}'),v)
  for i,v in enumerate(args,3):self.u.reg_write(getattr(p,f'UC_PPC_REG_{i}'),v)
  try:self.u.emu_start(address,STOP,count=3000000)
  except Exception:
   print("Native failure",hex(address),"PC",hex(self.u.reg_read(p.UC_PPC_REG_PC)),"LR",hex(self.u.reg_read(p.UC_PPC_REG_LR)));raise
  assert self.u.reg_read(p.UC_PPC_REG_PC)==STOP,(hex(address),'budget')
  for i,v in keep.items():assert self.reg(i)==v,(hex(address),'nonvolatile',i)
  return self.reg(3)
 def table(self):return SYMS['equipment_sets']
 def record(self,i):return bytes(self.u.mem_read(self.table()+76*i,76))
checks=[]
g=Equipment();native=UD+0x4fe0;seed=bytes(g.u.mem_read(UD+0x5700,0x100))
assert g.call('equipment_address',[native])==g.table()
assert g.call('equipment_address',[native+119*76])==g.table()+119*76
assert g.call('equipment_address',[native+120*76])==native+120*76
assert g.call('equipment_address',[g.table()])==g.table()
assert g.record(119)[:14]==b'\xff'*14 and g.record(119)[56:].split(b'\0')[0]==b'Set 120'
checks.append('120 records; native and already-redirected address guards; Set 120 default')
for idx in [0,23,24,47,63,99,119]:
 g.u.mem_write(HUNTER+0x98,struct.pack('>7H',11,22,33,44,55,66,77))
 g.native(0x0219cedc,[UD,HUNTER,idx])
 assert g.record(idx)[:56]==struct.pack('>7H',11,22,33,44,55,66,77)+struct.pack('>21H',*([0x123]*21))
assert bytes(g.u.mem_read(UD+0x5700,0x100))==seed
checks.append('Actual native registration at slots 1,24,25,48,64,100,120; all seven gear and 21 deco fields; following data unchanged')
g.call('equipment_tick',[])
assert bytes(g.u.mem_read(native,1824))==bytes(g.u.mem_read(g.table(),1824))
assert g.files and all(p.startswith('mh3u_equipment120_user1_') for p in g.files)
assert bytes(g.u.mem_read(UD+0x5700,0x100))==seed
files=copy.deepcopy(g.files)
h=Equipment(files);h.call('equipment_address',[native]);assert h.record(119)==g.record(119)
checks.append('Compiled Cafe A/B storage write and fresh-runtime reload of slot 120; original 24 mirrored')
# Reference remapping must cover every extended record, not just the native 24.
for i in range(120):g.u.mem_write(g.table()+76*i,struct.pack('>7H',11,22,11,22,11,22,11))
g.native(0x219d138,[UD,HUNTER,11,22])
for i in range(120):assert g.record(i)[:14]==struct.pack('>7H',22,11,22,11,22,11,22)
assert bytes(g.u.mem_read(UD+0x5700,0x100))==seed
checks.append('Real native equipment-reference swap updates all seven indices in all 120 sets')
# Native decoration cleanup across all registrations.
for i in range(120):
 g.half(g.table()+76*i,11);g.u.mem_write(g.table()+76*i+14,struct.pack('>3H',9,10,11))
g.native(0x219cfd0,[UD,HUNTER,11])
for i in range(120):assert g.record(i)[14:20]==bytes(6)
checks.append('Real native decoration cleanup visits all 120 sets')
# Failure rollback and alternating-bank recovery.
g.call('equipment_tick',[]);old=g.record(119);g.fail_write=True;g.half(g.table()+76*119,333);g.call('equipment_tick',[]);assert g.record(119)==old
warning=g.cstring(g.number(SYMS['equipment_warning']));assert 'could not be saved' in warning
recover=Equipment(copy.deepcopy(g.files));recover.call('equipment_address',[native]);assert recover.record(119)==old
checks.append('Short-write rollback; visible warning; valid alternate bank survives damaged write')
# Save boundary must mirror before native serialization, including first 24.
g.fail_write=False;g.half(g.table()+76*23,777);g.u.mem_write(0x11090000+0x40,b'\xa5'*8);dest=0x110a0000
g.native(0x2199d88,[UD,dest]);assert g.half(dest+0x4fa8+76*23)==777
assert bytes(g.u.mem_read(UD+0x5700,0x100))==seed
checks.append('Actual native save-copy barrier includes updated slot 24 and never writes into seed fields')
# Character reset isolates all extras.
g.call('equipment_reset',[1]);g.call('equipment_address',[native]);assert g.record(119)[:14]==b'\xff'*14
checks.append('Character switch does not reuse another character extra registrations')
# Every effective-address bridge must preserve the interrupted native ABI,
# including volatile integer registers and CR/CTR/XER/LR, not just r14-r31.
abi=Equipment();abi.call('equipment_address',[native]);tested=0
for site in SITES['address_bridges']:
 a=int(site['target'],16);w=int(site['word'],16);op=w>>26;rt=(w>>21)&31;ra=(w>>16)&31;imm=w&65535
 values={i:0x12340000+i for i in range(32)};values[1]=0x1201f000
 values[ra]=(UD if imm==0x4fe0 else HUNTER)+119*76
 effective=values[ra]+imm;mapped=abi.table()+effective-native
 for i,v in values.items():abi.u.reg_write(getattr(p,f'UC_PPC_REG_{i}'),v)
 abi.u.reg_write(p.UC_PPC_REG_CR,0x12345678);abi.u.reg_write(p.UC_PPC_REG_CTR,0x87654321);abi.u.reg_write(p.UC_PPC_REG_XER,0);abi.u.reg_write(p.UC_PPC_REG_LR,0x12345670)
 special={r:abi.u.reg_read(r) for r in [p.UC_PPC_REG_CR,p.UC_PPC_REG_CTR,p.UC_PPC_REG_XER,p.UC_PPC_REG_LR]}
 abi.half(mapped,0xfedc);expected=dict(values)
 if op==14:expected[rt]=mapped
 elif op in (40,41):expected[rt]=0xfedc
 elif op==42:expected[rt]=0xfffffedc
 if op in (41,45):expected[ra]=mapped
 abi.u.emu_start(SYMS[site['wrapper']],a+4,count=3000000)
 assert abi.u.reg_read(p.UC_PPC_REG_PC)==a+4
 for i,v in expected.items():assert abi.reg(i)==v,(site['wrapper'],'GPR',i,hex(abi.reg(i)),hex(v))
 for r,v in special.items():assert abi.u.reg_read(r)==v,(site['wrapper'],'special',r,hex(abi.u.reg_read(r)),hex(v),hex(abi.number(values[1]-160+24)))
 if op in (44,45):assert abi.half(mapped)==(values[rt]&65535)
 tested+=1
checks.append(f'All {tested} instruction bridges preserve GPRs, CR, CTR, zero XER, LR and stack; loads/stores/update forms match native semantics')
# Real native count initialization, page wrap and cross-page reorder.
r=Equipment();r.call('equipment_address',[native]);state=LOBBY+0x8000
r.native(0x21f9940,[LOBBY,state,0,0,0]);assert r.u.mem_read(state+5,1)==b'\x78'
r.u.mem_write(state+4,b'\x00');r.repeat=4;r.native(0x21fa7e4,[LOBBY,state]);assert r.u.mem_read(state+4,1)==b'\x70'
r.repeat=8;r.native(0x21fa7e4,[LOBBY,state]);assert r.u.mem_read(state+4,1)==b'\x00'
for i in range(1,15):r.native(0x21fa7e4,[LOBBY,state]);assert r.u.mem_read(state+4,1)==bytes([i*8])
first=struct.pack('>7H',1,2,3,4,5,6,7)+struct.pack('>21H',*([123]*21))+b'First'+bytes(15)
last=struct.pack('>7H',7,6,5,4,3,2,1)+struct.pack('>21H',*([456]*21))+b'Last'+bytes(16)
r.u.mem_write(r.table(),first);r.u.mem_write(r.table()+119*76,last)
r.u.mem_write(state,b'\x01');r.u.mem_write(state+4,b'\x00');r.u.mem_write(state+6,b'\x77');r.buttons=0x10;r.repeat=0
r.native(0x21fb4b8,[LOBBY,state]);assert r.record(0)==last and r.record(119)==first
r.native(0x21996bc,[UD,HUNTER,119]);assert r.record(119)[:14]==b'\xff'*14
assert bytes(r.u.mem_read(UD+0x5700,0x100))==seed
checks.append('Actual native menu initializes 120, reaches all fifteen pages and wraps; native reorder swaps all 76 bytes between slots 1 and 120; unregister clears slot 120')
report={'status':'passed','checks':checks,'limitations':['No Cemu rendered/gameplay verification','Native equipment-equip engine, keyboard and full menu interaction still require live playtest']}
(ROOT/'build/equipment120-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

from storage_cases import run as storage_checks
storage=Equipment()
api={'files':storage.files,'endian':'>','fail':lambda value:setattr(storage,'fail_write',value),'reset':lambda slot:storage.call('equipment_reset',[slot]),'ensure':lambda:storage.call('equipment_address',[native]),'tick':lambda:storage.call('equipment_tick',[]),'get':lambda n:storage.record(n),'put':lambda n,data:storage.u.mem_write(storage.table()+n*76,data),'warning':lambda:storage.number(SYMS['equipment_warning'])}
report,wire=storage_checks(api)
(ROOT/'build/equipment120-storage-validation.json').write_text(json.dumps(report,indent=2)+'\n');(ROOT/'build/equipment120-wire.bin').write_bytes(wire);print(json.dumps(report,indent=2))
