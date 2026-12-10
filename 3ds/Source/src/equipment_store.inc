/* Shared native Equipment Sets expansion, Wii U/ARM11.
 * First 24 records stay in the native save. Extra 96 use independent A/B banks.
 * Both platforms use identical BE wire records. Legacy 64 banks are read-only.
 */
#include "equipment.h"
#define WORD(a) (*(volatile u32 *)(a))
#define P(a) ((void *)(a))
enum {E_COUNT=120,E_NATIVE=24,E_RECORD=76,E_EXTRA_COUNT=96,E_BYTES=120*76,E_EXTRA=96*76,E_BANK=7360,E_OLD_BANK=3136};
u8 equipment_sets[E_BYTES] __attribute__((aligned(64)));
static u8 saved_extra[E_EXTRA];
static u8 read_banks[2][E_BANK] __attribute__((aligned(64)));
static u8 write_bank[E_BANK] __attribute__((aligned(64)));
static u32 eq_character=3,eq_owner,eq_sequence,eq_retry;
static int eq_initialized,eq_io,eq_bank=-1,eq_migrate;
const char *equipment_warning;
static void copy(void *out,const void *in,u32 n){u8 *d=out;const u8 *s=in;for(u32 i=0;i<n;++i)d[i]=s[i];}
static void clear(void *out,u32 n){u8 *d=out;for(u32 i=0;i<n;++i)d[i]=0;}
static int different(const void *a,const void *b,u32 n){const u8 *x=a,*y=b;for(u32 i=0;i<n;++i)if(x[i]!=y[i])return 1;return 0;}
static u32 hash(const u8 *p,u32 n){u32 h=2166136261u;for(u32 i=0;i<n;++i)h=(h^(i>=16&&i<20?0:p[i]))*16777619u;return h;}
static u32 be32(const u8 *p){return ((u32)p[0]<<24)|((u32)p[1]<<16)|((u32)p[2]<<8)|p[3];}
static void put32(u8 *p,u32 n){p[0]=n>>24;p[1]=n>>16;p[2]=n>>8;p[3]=n;}
static void filename(char *out,int bank,int legacy){const char *p=legacy?"mh3u_equipment64_user#_@.bin":"mh3u_equipment120_user#_@.bin";u32 i=0;do{out[i]=p[i]=='#'?(char)('1'+eq_character):p[i]=='@'?(char)('a'+bank):p[i];}while(p[i++]);}
static void empty(u8 *record,u32 n){clear(record,E_RECORD);for(u32 i=0;i<14;++i)record[i]=255;char *s=(char *)record+56;copy(s,"Set ",4);u32 pos=4;if(n>=100)s[pos++]=(char)('0'+n/100);if(n>=10)s[pos++]=(char)('0'+n/10%10);s[pos]=(char)('0'+n%10);}
static void pack_records(u8 *out,const u8 *in,u32 count){for(u32 i=0;i<count;++i){for(u32 j=0;j<56;j+=2){u16 v=*(const u16 *)(in+i*76+j);out[i*76+j]=v>>8;out[i*76+j+1]=v;}copy(out+i*76+56,in+i*76+56,20);}}
static void unpack_records(u8 *out,const u8 *in,u32 count){for(u32 i=0;i<count;++i){for(u32 j=0;j<56;j+=2)*(u16 *)(out+i*76+j)=(u16)(((u32)in[i*76+j]<<8)|in[i*76+j+1]);copy(out+i*76+56,in+i*76+56,20);}}
static int valid(const u8 *bank,int legacy){u32 n=legacy?E_OLD_BANK:E_BANK,count=legacy?40:E_EXTRA_COUNT,version=legacy?1:2;
 if(be32(bank)!=0x4d334536||be32(bank+4)!=version||be32(bank+8)!=eq_character||be32(bank+20)!=count||be32(bank+16)!=hash(bank,n))return 0;
 for(u32 i=0;i<count;++i){const u8 *r=bank+64+i*E_RECORD;for(u32 j=0;j<7;++j){u32 id=((u32)r[2*j]<<8)|r[2*j+1];if(id!=65535&&id>=1000)return 0;}if(r[75])return 0;}return 1;}
static int read_bank(int n,int legacy){char path[48];u32 size=legacy?E_OLD_BANK:E_BANK;filename(path,n,legacy);clear(read_banks[n],E_BANK);int r=equipment_read_file(path,read_banks[n],size);if(r==-6)return 0;if(r!=(int)size||!valid(read_banks[n],legacy))return -1;return 1;}
static void ensure(void){u32 ud=WORD(EQ_USERDATA);if(!ud)return;
 if(eq_initialized&&eq_owner==ud)return;
 eq_owner=ud;eq_initialized=1;eq_io=eq_migrate=0;eq_bank=-1;eq_sequence=0;equipment_warning=0;
 copy(equipment_sets,P(ud+EQ_NATIVE_OFFSET),E_NATIVE*E_RECORD);
 for(u32 i=24;i<E_COUNT;++i)empty(equipment_sets+i*E_RECORD,i+1);
 copy(saved_extra,equipment_sets+24*E_RECORD,E_EXTRA);
 if(eq_character>2){equipment_warning="Extra equipment sets are unavailable.\r\nNo character slot is bound.";return;}
 int a=read_bank(0,0),b=read_bank(1,0),legacy=0;
 /* Never hide damaged new-format data by falling back to a stale legacy bank. */
 if(!a&&!b){legacy=1;a=read_bank(0,1);b=read_bank(1,1);}
 if(a==1||b==1){int chosen=a==1?0:1;if(a==1&&b==1&&(int)(be32(read_banks[1]+12)-be32(read_banks[0]+12))>0)chosen=1;
  eq_sequence=be32(read_banks[chosen]+12);unpack_records(equipment_sets+24*E_RECORD,read_banks[chosen]+64,legacy?40:E_EXTRA_COUNT);
  if(legacy)eq_migrate=1;else eq_bank=chosen;
 }else if(a||b){equipment_warning="Extra equipment set storage is unavailable.\r\nSlots 25-120 cannot be changed.";return;}
 copy(saved_extra,equipment_sets+24*E_RECORD,E_EXTRA);eq_io=1;
}
void equipment_reset(u32 slot){eq_character=slot<3?slot:3;eq_initialized=eq_io=eq_migrate=0;eq_owner=eq_retry=0;equipment_warning=0;}
u32 equipment_address(u32 address){u32 ud=WORD(EQ_USERDATA);if(!ud)return address;u32 native=ud+EQ_NATIVE_OFFSET;
 if(address<native||address-native>=E_BYTES)return address;
 ensure();return (u32)equipment_sets+address-native;
}
static void mirror(void){if(eq_initialized&&eq_owner==WORD(EQ_USERDATA))copy(P(eq_owner+EQ_NATIVE_OFFSET),equipment_sets,E_NATIVE*E_RECORD);}
void equipment_mirror(void){mirror();}
void equipment_tick(void){if(!eq_initialized||eq_owner!=WORD(EQ_USERDATA))return;
 mirror();u8 *extra=equipment_sets+24*E_RECORD;if(!eq_migrate&&!different(extra,saved_extra,E_EXTRA))return;
 if(!eq_io){copy(extra,saved_extra,E_EXTRA);if(++eq_retry%120==1){eq_initialized=0;ensure();}return;}
 int next=eq_bank==0?1:0;clear(write_bank,E_BANK);
 put32(write_bank,0x4d334536);put32(write_bank+4,2);put32(write_bank+8,eq_character);put32(write_bank+12,eq_sequence+1);put32(write_bank+20,E_EXTRA_COUNT);pack_records(write_bank+64,extra,E_EXTRA_COUNT);put32(write_bank+16,hash(write_bank,E_BANK));
 char path[48];filename(path,next,0);
 if(!equipment_write_file(path,write_bank,E_BANK)){copy(extra,saved_extra,E_EXTRA);equipment_warning="Extra equipment sets could not be saved.\r\nThe last saved extra sets were kept.";return;}
 eq_sequence++;eq_bank=next;eq_migrate=0;copy(saved_extra,extra,E_EXTRA);equipment_warning=0;
}
void equipment_save_barrier(void *ud){if((u32)ud==eq_owner)equipment_tick();}
void equipment_load_done(void *ud){if((u32)ud==WORD(EQ_USERDATA)){eq_initialized=eq_io=0;eq_owner=0;}}
void equipment_invalidate(void){eq_initialized=eq_io=0;eq_owner=0;}
