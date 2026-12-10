"""Native ARM registration/reference operations plus compiled 64-set bridges.
File transport/keyboard/GPU endpoints are fixtures; no live Azahar run implied.
"""
from pathlib import Path
import sys,struct,json
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE,arm_const as a
from elftools.elf.elffile import ELFFile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from equipment_sites import generate
code=Path(sys.argv[1]).read_bytes();us=Path(sys.argv[2] if len(sys.argv)>2 else sys.argv[1]).read_bytes();sites=generate(code,us)
u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.mem_map(0x100000,0xd00000);u.mem_write(0x100000,code)
u.mem_map(0x1800000,0x100000);u.mem_map(0x2000000,0x600000);u.mem_map(0x2f00000,0x100000)
u.reg_write(a.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(a.UC_ARM_REG_FPEXC,0x40000000)
with open(ROOT/'build/loadouts-arm.elf','rb') as f:
 elf=ELFFile(f)
 for s in elf.iter_sections():
  if s['sh_flags']&2 and s['sh_size']:u.mem_write(s['sh_addr'],s.data())
 syms={s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols()}
UD=0x2000000;HUNTER=UD+24;NATIVE=UD+0x4fc0;SEEDS=UD+0x56e0;STACK=0x2ffe000;STOP=0x2fff000
files={};fail=False

def word(addr,value=None):
 if value is not None:u.mem_write(addr,struct.pack('<I',value&0xffffffff))
 return int.from_bytes(u.mem_read(addr,4),'little')
def half(addr,value=None):
 if value is not None:u.mem_write(addr,struct.pack('<H',value&65535))
 return int.from_bytes(u.mem_read(addr,2),'little')
def reg(n):return u.reg_read(getattr(a,'UC_ARM_REG_R'+str(n)))
def string(p):return bytes(u.mem_read(p,200)).split(b'\0')[0].decode()
def ret(v):u.reg_write(a.UC_ARM_REG_R0,v&0xffffffff);u.reg_write(a.UC_ARM_REG_PC,u.reg_read(a.UC_ARM_REG_LR))
def callback(uc,pc,size,user):
 global fail
 if pc==syms['equipment_read_file']:
  name=string(reg(0));body=files.get(name)
  if body is None:ret(-6)
  else:u.mem_write(reg(1),body[:reg(2)]);ret(min(len(body),reg(2)))
 elif pc==syms['equipment_write_file']:
  files[string(reg(0))]=bytes(u.mem_read(reg(1),100 if fail else reg(2)));ret(not fail)
 elif pc==0x2f00100:ret(0)
 elif pc in [0x10ad38,0x10c610]:
  dest,source,n=reg(0),reg(1),reg(2);u.mem_write(dest,bytes(u.mem_read(source,n)));ret(dest)
u.hook_add(UC_HOOK_CODE,callback)
for at,name in sites['hooks'].items():word(at,0xea000000|(((syms[name]-at-8)>>2)&0xffffff))
for at,w in sites['patches'].items():word(at,w)
word(0xc43360,UD);word(UD+0x14,HUNTER);word(0xc406a0,0x2300000);word(0x2300000,0x2310000);word(0x2310000+0x8c,0x2f00100)
u.mem_write(NATIVE,b'\xff'*1824);u.mem_write(SEEDS,b'\xa5'*128)
def call(addr,args=[],budget=3000000):
 if isinstance(addr,str):addr=syms[addr]
 u.reg_write(a.UC_ARM_REG_SP,STACK);u.reg_write(a.UC_ARM_REG_LR,STOP)
 keep={n:0x12340000+n for n in range(4,12)}
 for n,v in keep.items():u.reg_write(getattr(a,'UC_ARM_REG_R'+str(n)),v)
 for n,v in enumerate(args):
  if n<4:u.reg_write(getattr(a,'UC_ARM_REG_R'+str(n)),v)
  else:word(STACK+4*(n-4),v)
 u.emu_start(addr,STOP,count=budget)
 assert u.reg_read(a.UC_ARM_REG_PC)==STOP,(hex(addr),'budget')
 assert u.reg_read(a.UC_ARM_REG_SP)==STACK
 for n,v in keep.items():assert reg(n)==v,(hex(addr),'GPR',n)
 return reg(0)
checks=[];call('equipment_reset',[0]);table=call('equipment_address',[NATIVE]);seed=bytes(u.mem_read(SEEDS,128))
assert call('equipment_address',[NATIVE+119*76])==table+119*76
assert bytes(u.mem_read(table+119*76+56,8))==b'Set 120\0'
gear=[11,22,33,44,55,66,77];u.mem_write(HUNTER+0x98,struct.pack('<7H',*gear))
for item in gear:
 for j in range(3):half(HUNTER+0x1130+item*16+j*2,0x120+j)
for n in [0,23,24,47,63,99,119]:
 call(0x99a34c,[UD,HUNTER,n]);record=bytes(u.mem_read(table+n*76,56))
 assert record[:14]==struct.pack('<7H',*gear)
 assert record[14:]==struct.pack('<21H',*([0x120,0x121,0x122]*7))
assert bytes(u.mem_read(SEEDS,128))==seed
checks.append('Native registration at slots 1,24,25,48,64,100,120; all gear and decoration fields; no seed overlap')
call('equipment_tick');saved=bytes(u.mem_read(table+119*76,76));assert files
assert all(v[:4]==b'M3E6' and len(v)==7360 for v in files.values())
body=next(iter(files.values()));assert body[64:78]==struct.pack('>7H',*gear)
call('equipment_reset',[0]);assert call('equipment_address',[NATIVE])==table;assert bytes(u.mem_read(table+119*76,76))==saved
checks.append('Extra records survive reset/reload; companion header and halfwords match Cemu byte order')
for n in range(120):u.mem_write(table+n*76,struct.pack('<7H',11,22,11,22,11,22,11))
call(0x99be4c,[UD,HUNTER,11,22])
for n in range(120):assert bytes(u.mem_read(table+n*76,14))==struct.pack('<7H',22,11,22,11,22,11,22)
checks.append('Native index remap updates all seven fields of all 120 equipment sets')
for n in range(120):half(table+n*76,11)
call(0x99d88c,[UD,HUNTER,11])
for n in range(120):assert bytes(u.mem_read(table+n*76+14,6))==bytes(6)
checks.append('Native decoration cleanup reaches slot 120')
call('equipment_tick');old=bytes(u.mem_read(table+119*76,76));fail=True;half(table+119*76,321);call('equipment_tick');assert bytes(u.mem_read(table+119*76,76))==old
call('equipment_reset',[0]);call('equipment_address',[NATIVE]);assert bytes(u.mem_read(table+119*76,76))==old
checks.append('Failed write rolls back and valid alternate bank reloads after a truncated write')
fail=False;call(0x998fd4,[UD,HUNTER,119]);assert bytes(u.mem_read(table+119*76,14))==b'\xff'*14
checks.append('Native unregister clears slot 120')
# Execute native eight-row name drawing on the eighth page, without
# allocating more than the original eight GUI rows.
WIDGET=0x2400000;ROOT_STATE=0x2410000;names=[]
word(WIDGET+0x450,ROOT_STATE);u.mem_write(ROOT_STATE+0x39c+0x1c,b'\x0e')
for i in range(8):word(WIDGET+0x1ec+i*4,0x2420000+i*256)
def render_cb(uc,pc,size,user):
 if pc in [0x535f7c,0x535ba4,0x93a588]:ret(0)
 elif pc==0x526e74:
  pointer=word(u.reg_read(a.UC_ARM_REG_SP));names.append(bytes(u.mem_read(pointer,20)));ret(0)
 elif pc==0x93a484:word(reg(0),0);ret(0)
 elif pc==0x522aa4:ret(0)
u.hook_add(UC_HOOK_CODE,render_cb)
call(0x3f3ecc,[WIDGET]);assert len(names)==8
assert names==[bytes(u.mem_read(table+n*76+56,20)) for n in range(112,120)]
state=ROOT_STATE;call(0x60c1a8,[0,state,0,0,0]);assert u.mem_read(state+5,1)==b'\x78'
checks.append('Native eight-row renderer resolves page 15 names through slot 120; native menu initializes 120-slot bounds')
# Execute the native movement path and wrap helper across every slot/page.
# Input and sound endpoints are fixtures; index/page/row arithmetic is native.
nav_direction=8
def nav_cb(uc,pc,size,user):
 if pc==0x5cff40:ret(nav_direction)
 elif pc==0x2d44c8:ret(0)
u.hook_add(UC_HOOK_CODE,nav_cb)
nav=0x2440000;u.mem_write(nav,bytes(64));u.mem_write(nav+5,b'\x78')
for step in range(1,121):
 u.reg_write(a.UC_ARM_REG_SP,STACK);u.reg_write(a.UC_ARM_REG_R4,nav);u.reg_write(a.UC_ARM_REG_R5,nav+8);u.reg_write(a.UC_ARM_REG_R8,6);u.reg_write(a.UC_ARM_REG_R11,0)
 u.emu_start(0x613d34,0x613d88,count=300000)
 selected=step%120
 assert bytes(u.mem_read(nav+4,1))==bytes([selected])
 assert bytes(u.mem_read(nav+0x1c,2))==bytes([selected//8,selected%8])
nav_direction=4
u.reg_write(a.UC_ARM_REG_SP,STACK);u.reg_write(a.UC_ARM_REG_R4,nav);u.reg_write(a.UC_ARM_REG_R5,nav+8);u.reg_write(a.UC_ARM_REG_R8,6);u.reg_write(a.UC_ARM_REG_R11,0)
u.emu_start(0x613d34,0x613d88,count=300000)
assert bytes(u.mem_read(nav+4,1))==b'\x77' and bytes(u.mem_read(nav+0x1c,2))==b'\x0e\x07'
checks.append('Native selection path visits all 120 slots and 15 pages, wraps forward to slot 1 and backward to slot 120')
# Verify every bridge on both possible native SP alignments. Native leaf
# functions sometimes have a 4-byte-aligned stack; the C call must realign.
for ent in sites['address_bridges']:
 u.ctl_remove_cache(0x100000,0xe00000)
 addr=int(ent['site'],16);rn,rd=ent['rn'],ent['rd'];imm=ent['immediate']
 for misalign in [0,4]:
  sp=STACK-misalign;values={i:0x12340000+i for i in range(13)};values[rn]=NATIVE+119*76+56-imm
  for n,v in values.items():u.reg_write(getattr(a,'UC_ARM_REG_R'+str(n)),v)
  u.reg_write(a.UC_ARM_REG_SP,sp);u.reg_write(a.UC_ARM_REG_LR,STOP);cpsr=u.reg_read(a.UC_ARM_REG_CPSR);u.reg_write(a.UC_ARM_REG_CPSR,(cpsr&0x0fffffff)|0xa0000000);flags=u.reg_read(a.UC_ARM_REG_CPSR)&0xf8000000
  try:u.emu_start(syms[ent['handler']],addr+4,count=300000)
  except Exception as e:raise RuntimeError((ent,misalign,hex(u.reg_read(a.UC_ARM_REG_PC)),hex(u.reg_read(a.UC_ARM_REG_SP)))) from e
  expected=dict(values);expected[rd]=table+119*76+56
  for n,v in expected.items():assert reg(n)==v,(hex(addr),'ABI',n,hex(reg(n)),hex(v))
  assert u.reg_read(a.UC_ARM_REG_SP)==sp and u.reg_read(a.UC_ARM_REG_LR)==STOP
  assert u.reg_read(a.UC_ARM_REG_CPSR)&0xf8000000==flags
checks.append('All ARM address bridges preserve registers/flags/LR and realign 4- or 8-byte native stacks')
assert bytes(u.mem_read(SEEDS,128))==seed
result={'status':'passed','source':str(sys.argv[1]),'checks':checks,'limitations':['Native input/keyboard/rendering and SD service endpoints are simulated or untested in game']}
(ROOT/'build/equipment120-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

from storage_cases import run as storage_checks
def set_failure(value):
 global fail
 fail=value
api={'files':files,'endian':'<','fail':set_failure,'reset':lambda slot:call('equipment_reset',[slot]),'ensure':lambda:call('equipment_address',[NATIVE]),'tick':lambda:call('equipment_tick'),'get':lambda n:bytes(u.mem_read(table+n*76,76)),'put':lambda n,data:u.mem_write(table+n*76,data),'warning':lambda:word(syms['equipment_warning'])}
report,wire=storage_checks(api)
(ROOT/'build/equipment120-storage-validation.json').write_text(json.dumps(report,indent=2)+'\n');(ROOT/'build/equipment120-wire.bin').write_bytes(wire);print(json.dumps(report,indent=2))
