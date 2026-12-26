# Hardware (KiCad 10)

Open `minipa70_rev2.kicad_pro` in KiCad 10. The custom footprints are in
`minipa70.pretty/` and are loaded through the project's `fp-lib-table`.

**Important: do NOT run "Update PCB from Schematic" (F8).** The board was built and
edited with scripts. The schematic-parity check therefore reports structural noise
(symbol/footprint field mismatches, net names, and the mounting holes and fiducials,
which are not in the schematic). Running the update would wipe the routing.
Connectivity was checked against the netlist with scripts (see `../tools/`).

Accepted DRC notes in draft 11: `silk_edge_clearance` ×4, `npth_inside_courtyard` ×2,
`silk_over_copper` ×1. No copper violations, no unconnected items. ERC: 0.

Unused footprints in the library (`XT60PW-M_Giris`, `Koaks_Pigtail_RG316`,
`Toroid_T80_2xT50_Dikey`, `Sok_T130_Dikey_2Pin`) are kept as alternatives.
