MH3U Cemu - 120 Equipment Sets + Item Sets - US/EU v32 v0.4 TEST

INSTALL
Close Cemu. Copy the included graphicPacks folder into your Cemu directory,
replacing the existing combined pack. Keep only this combined pack enabled;
disable standalone Item Sets and duplicate older equipment expansions.
The folder retains its old EquipmentSets64 name to replace the existing pack,
but the displayed graphics-pack name and behavior are now 120 Equipment Sets.
This update needs BOTH included files (rules.txt and patch_loadouts.asm).
US and EU v32 select automatically; JP is unsupported. No game/save replacement.

TAVERN FIX
The native Tavern setup configures four rows before selection rendering.
The late frame reset is removed. The existing native selection graphic and
one-row footer extension are retained. This has the v0.3 fix's behavior;
it does not reuse v0.2's incorrect widget receiver lookup.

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

BUILD / VALIDATION
Source is included. Install Source/requirements.txt, provide owned RPX files via
MH3U_US_RPX and MH3U_EU_RPX, then run python Source/build_combined.py.
Use the combined build's patch_loadouts.asm; no asset override is needed.
The native 120-slot controller, all 15 pages/wrapping, cross-page reorder,
registration/reference/deco operations and slot-120 persistence pass execution
checks. Item Sets, Tavern selection and ABI/combined pack checks pass.
All 43 existing hook addresses per region are preserved.
