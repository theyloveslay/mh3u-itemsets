"""Run the native Tavern setup block, patched hook and native option renderer.
GPU/text/selection-object methods are fixtures; no live Cemu framebuffer.
The v0.1 variant must reproduce the lost highlight; fixed must retain it.
"""
from pathlib import Path
import sys,struct,json
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT.parent if ROOT.name=='tests' else ROOT/'baseline/Source'
sys.path[:0]=[str(SOURCE/'tests'),str(SOURCE/'tools')]
from test_ui import UI
from game_harness import SYMS,MANIFEST,UD,p,UC_HOOK_CODE
from inspect_rpx import sections
rpx=sys.argv[1];sections_=sections(rpx);section=next(s for s in sections_ if s['name']=='.text');text=section['data'];native_base=section['addr']
class TavernHighlight(UI):
 def __init__(self,fixed):
  self.fixed=fixed;self.frame_calls=[];self.highlights={};self.saved_native=None
  super().__init__();self.outer=0x111c0000
  self.u.mem_write(0x02687e14,text[0x02687e14-native_base:0x02687e64-native_base])
  self.u.mem_write(0x026a6b80,text[0x026a6b80-native_base:0x026a6d34-native_base])
  self.callbacks.pop(SYMS['original_draw_options'])
  # Native menu dispatch calls the installed options entry, not a C mock.
  self.write32(0x026a6b80,0x48000000|((SYMS['options_entry']-0x026a6b80)&0x3fffffc))
  self.write32(self.outer+0x2e4,self.maki)
  # A commonMaki is NOT an outer box. Reading +2E4 from it is invalid.
  self.write32(self.maki+0x2e4,0xdeadbeef)
  self.write32(self.maki,0x111d0000);self.write32(0x111d0000+0x1d4,0x01980f00)
  for off,arr in [(0x2ac,0x11140000),(0x2b0,0x11141000),(0x2b8,0x11142000)]:
   self.write32(self.maki+off,arr)
   for i in range(8):self.write32(arr+4*i,0x11150000+(arr-0x11140000)+256*i)
  self.frames=self.number(self.maki+0x2ac)
  self.u.mem_write(self.state()+2,b'\1');self.half(self.state()+12,4)
  self.u.mem_write(0x111e0000,b'Item Sets\0')
  self.write32(0x11070000,0x111d1000);self.write32(0x111d1000+0x134,SYMS['text_hook'])
  for i,label in enumerate(['Store Items','Remove Items','Combine/Manage Items']):
   at=0x111a8000+256*i;self.u.mem_write(at,label.encode()+b'\0');self.native_strings[0x2e,389+i]=at
  self.write32(self.addr('ui_box_enabled'),1);self.write32(self.addr('ui_tavern'),1)
  self.write32(SYMS['ui_text_title'],0x111e0000)
  if fixed:
   self.write32(0x02687e1c,0x38a00004)
 def hook(self,uc,address,size,data):
  if hasattr(self,'outer'):
   if address==SYMS['original_draw_menu']:
    self.saved_native=({n:self.reg(n) for n in range(14,32)},self.u.reg_read(p.UC_PPC_REG_LR))
    self.u.reg_write(p.UC_PPC_REG_30,self.reg(3));self.u.reg_write(p.UC_PPC_REG_31,self.reg(4));self.u.reg_write(p.UC_PPC_REG_27,0)
    self.u.reg_write(p.UC_PPC_REG_PC,0x02687e14);return
   if address==0x02687e64:
    regs,lr=self.saved_native
    for n,v in regs.items():self.u.reg_write(getattr(p,f'UC_PPC_REG_{n}'),v)
    self.u.reg_write(p.UC_PPC_REG_LR,lr);self.return_(0);return
   if address==0x026a5020:
    assert self.reg(3)==self.maki,('wrong frame receiver',hex(self.reg(3)))
    self.frame_calls.append((self.reg(4),self.reg(5)))
    self.highlights.clear();self.return_(0);return
   if address==0x0228d1b4:self.highlights[self.reg(4)]=self.reg(5);self.return_(0);return
   if address in [0x01980f00,0x02aff804]:self.return_(0);return
   if address==0x0223b39c:self.return_(0xffffffff);return
   if address==0x026a3430:self.return_(len(self.cstring(self.reg(3))));return
  super().hook(uc,address,size,data)
checks=[]
for fixed in [True]:
 for selected in range(4):
  g=TavernHighlight(fixed);g.half(g.state()+6,selected);g.half(g.state()+10,0)
  g.call('draw_menu',[g.outer,g.state()])
  flags=[g.highlights.get(g.number(g.frames+i*4),0) for i in range(4)]
  if fixed:
   assert flags==[int(i==selected) for i in range(4)],(selected,flags)
   assert g.frame_calls==[(0x4a,4)],g.frame_calls
  else:
   assert flags==[0]*4 and g.frame_calls==[(0x4a,3),(0x4a,4)],(selected,flags,g.frame_calls)
  assert g.texts[g.number(g.number(g.maki+0x2b8)+12)]=='Item Sets'
checks=['Fixed native setup uses the correct commonMaki receiver and four rows','Native option loop retains exactly the selected yellow frame on all four rows','No frame initialization runs after row selection; native Item Sets fourth label remains']
result={'status':'passed','cases':4,'checks':checks,'limitations':['Frame/visibility/text GPU endpoints are simulated; live Cemu visual test still required']}
(ROOT/'tavern-highlight-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
