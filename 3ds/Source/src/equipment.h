#ifndef EQUIPMENT_SETS_H
#define EQUIPMENT_SETS_H
#include "loadouts.h"
u32 equipment_address(u32);
void equipment_reset(u32);
void equipment_tick(void);
void equipment_save_barrier(void *);
void equipment_load_done(void *);
int equipment_read_file(const char *,void *,u32);
int equipment_write_file(const char *,const void *,u32);
extern const char *equipment_warning;
#endif
