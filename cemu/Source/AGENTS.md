# MH3U Item Sets project instructions

Explicit user requirement: reuse existing in-game UI whenever it already
provides the requested graphic, lettering, font styling or behavior. Do not
recreate, approximate or replace it with a custom look. This applies to both
Wii U/Cemu and 3DS work.

The pouch banner must use the game's existing parchment Item Pouch / Blade /
Gunner banner and its baked lettering. It is NOT a generic brown title bar
with a runtime font. The Wii U asset is GUI/lobby/myh_p_title_n, backed by
GUI/Texture/lobby/td_M_v_c8_00_ID_eng. The stock Item Box owns its
uIDLobbyMyhTitle at root+350. US 02688C68 / EU 02688BE0 are its stock display
and pouch-selection helper. Reuse that widget/helper, with no asset override.

Before changing a native UI path, inspect the actual graphic and native caller.
A function accepting text/selector arguments is not evidence that it owns the
requested UI. Verify native widget type, original resource and caller behavior.
Do not present mocked callback tests as rendered-game verification.

Preserve Item List title and paging, save/loadout format, View Mode, model
rotation, rename, and room/Tavern behavior. Do not change 3DS during a Cemu-only
task. Never require live tests of an input archive that fails native cache bounds.

Do not use animation-count timeouts to restore shared menu geometry. Apply the
correct shape on the first draw, retain it while the menu owns the frame,
and restore it explicitly before a new page reuses that frame or the box closes.
