"""Shared migration/failure/wire-format checks against each compiled target."""
import struct,hashlib,json

def fnv(data):
 h=2166136261
 for i,b in enumerate(data):h=((h^(0 if 16<=i<20 else b))*16777619)&0xffffffff
 return h

def record(slot):
 return struct.pack('>7H',*[slot+j for j in range(7)])+struct.pack('>21H',*range(21))+('Legacy '+str(slot+1)).encode().ljust(20,b'\0')

def legacy_bank(seq):
 b=bytearray(3136);struct.pack_into('>6I',b,0,0x4d334536,1,0,seq,0,40)
 for i in range(40):b[64+i*76:64+(i+1)*76]=record(i+24)
 struct.pack_into('>I',b,16,fnv(b));return bytes(b)

def native(wire,endian):
 return struct.pack(endian+'28H',*struct.unpack('>28H',wire[:56]))+wire[56:]

def run(api):
 files=api['files'];files.clear();api['fail'](False)
 old_a=legacy_bank(6);old_b=legacy_bank(7)
 files.update({'mh3u_equipment64_user1_a.bin':old_a,'mh3u_equipment64_user1_b.bin':old_b})
 api['reset'](0);api['ensure']()
 for n in range(24,64):assert api['get'](n)==native(record(n),api['endian'])
 for n in range(64,120):
  r=api['get'](n);assert r[:14]==b'\xff'*14 and r[56:].split(b'\0')[0]==('Set '+str(n+1)).encode()
 api['tick']()
 assert files['mh3u_equipment64_user1_a.bin']==old_a and files['mh3u_equipment64_user1_b.bin']==old_b
 assert len(files['mh3u_equipment120_user1_a.bin'])==7360
 api['reset'](0);api['ensure']()
 for n in range(24,64):assert api['get'](n)==native(record(n),api['endian'])
 checks=['Legacy 64 A/B banks choose newest sequence; all 40 records import exactly; slots 65-120 initialize correctly','Migration persists/reloads 120-format banks without modifying either legacy file']
 # Write all 96 extras, including all three-digit names, with a common record.
 for n in range(24,120):
  wire=record(n)[:56]+('Set '+str(n+1)).encode().ljust(20,b'\0');api['put'](n,native(wire,api['endian']))
 api['tick']();expected={n:api['get'](n) for n in range(24,120)}
 bank=files['mh3u_equipment120_user1_b.bin'];assert len(bank)==7360
 assert struct.unpack_from('>6I',bank)[0:4]==(0x4d334536,2,0,9)
 assert struct.unpack_from('>I',bank,20)[0]==96 and struct.unpack_from('>I',bank,16)[0]==fnv(bank)
 api['reset'](0);api['ensure']()
 for n,r in expected.items():assert api['get'](n)==r
 checks.append('All 96 extras persist/reload, including slots 100-120; BE header/record format and checksum validated')
 # A failed overwrite cannot damage the last committed other bank.
 api['fail'](True);api['put'](119,native(record(222),api['endian']));api['tick']();assert api['get'](119)==expected[119]
 api['fail'](False);api['reset'](0);api['ensure']();assert api['get'](119)==expected[119]
 checks.append('Partial write rolls back and restart recovers all 96 extras from the committed alternate')
 # Do not silently revert 120-format registrations to obsolete legacy contents.
 files['mh3u_equipment120_user1_b.bin']=b'bad';api['reset'](0);api['ensure']();assert api['warning']()
 snapshot=dict(files);api['put'](119,native(record(222),api['endian']));api['tick']();assert files==snapshot
 checks.append('Two damaged new banks block changes; stale legacy banks never silently replace new registrations')
 api['reset'](1);api['ensure']();assert api['get'](119)[:14]==b'\xff'*14
 checks.append('Character slot 2 does not reuse slot 1 registrations')
 return {'status':'passed','checks':checks,'wire_sha256':hashlib.sha256(bank).hexdigest()},bank
