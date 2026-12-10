MH3U 3DS/Azahar - 120 Equipment Sets + Item Sets - US/EU v0.2 TEST

INSTALL / UPDATE
Choose the region matching your game:
US: 00040000000AE400    EU: 00040000000B1D00
Real 3DS: copy that region's luma folder to the SD root, replacing code.bps and
exheader.bin. Keep Luma Enable game patching enabled.
Azahar: Open Mods Location for the game; replace code.bps and exheader.bin in
that title's mod directory. They belong directly beside its romfs folder,
not nested inside another luma/titles tree.
Do not leave an old code.bin override alongside code.bps.
Your existing v0.7/Equipment64 romfs is unchanged: NO RomFS replacement is needed.
The identical working lobby ARC is included for complete installations.
This replaces the earlier code patch; do not stack a second Equipment64 patch.
No executable conversion or save replacement is needed for supported US/EU code.

CAPACITY / STORAGE
Equipment Sets: 120, with native eight-row paging (15 pages).
Item Sets remain at 24. Item inventories and equipment-box capacity are unchanged.
Native save slots 1-24 remain in the character save. Slots 25-120 are stored in:
mh3u_equipment120_user1_a.bin and mh3u_equipment120_user1_b.bin
The user number identifies character slot 1, 2 or 3. Keep both A/B files.
If both new banks are absent, old mh3u_equipment64_user#_[ab].bin files are
imported automatically. Old files are read-only and are not deleted or replaced.
Slots 65-120 start empty. No empty banks or character saves are supplied.
Damaged new banks are never silently replaced by obsolete legacy registrations.
The Cemu and 3DS new-format banks are byte-compatible. Equipment registrations
reference equipment-box positions: transferring banks requires corresponding
box contents/indices. This does not transfer or create weapons/armor/decorations.

TESTING
Back up your save and companion banks before the first run.
Check registration, equipping, rename, reorder and unregister at slots 100/120;
check page 15 and restart/reload. Keep the backup until gameplay testing passes.
Automated native-code tests execute selected game routines with simulated
input, filesystem/kernel, keyboard and GPU endpoints. They are not a live game
or framebuffer test. No claim of live Cemu, Azahar or hardware verification.

On 3DS the companion files are at the SD root. In Azahar they are in its emulated
SD root, alongside existing Item Sets banks. Keep your existing Item Sets files.

VALIDATION / SOURCE
Both regional installed images pass bootstrap, hook, capabilities, native Item
Sets draw/banner/menu checks. Native ARM registration/unregister/reference/deco
and page-15 name resolution checks pass through slot 120. The native movement
path visits all 120 indices and wraps both directions; 4/8-byte stack alignment
and interrupted registers/flags are preserved. SD IPC exact-size/path checks,
legacy import, failure rollback and new-bank persistence pass.
The existing 3DS Tavern renderer passes all four selection states; the Cemu
late-frame-reset bug does not occur on that native path.

Install Source/requirements.txt to build from source, then use:
python Source/build_install.py --code /path/to/decompressed-code.bin --exheader Source/baseline/US/exheader.bin --lobby /path/to/working/ID_lb_eng.arc --out install-US
For EU, use the EU native executable, Source/baseline/EU/exheader.bin, EU working
lobby and --out install-EU. Exact input hashes reject other native revisions.
Generated code.bin is for local verification only; install/distribute code.bps.
