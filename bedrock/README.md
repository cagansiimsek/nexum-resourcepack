# Nexum Bedrock pack (generated)

Built by `tools/build_bedrock.py` from the Java pack v2.32.0 (Bedrock pack version 2.32.1). 308 Geyser item mappings,
290 icons, 199 3D models (199 attachables). Do not edit by hand: re-run the tool after each new Java pack.

    python3 -I tools/build_bedrock.py releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.32.0.zip <path to the Skygrind repo>

## Go-live steps (Ops)

1. Copy `nexum-bedrock.mcpack` to `plugins/Geyser-Spigot/packs/` on the server.
2. Copy `custom_mappings/nexum_items.json` to `plugins/Geyser-Spigot/custom_mappings/` (create the folder if missing).
3. `config.yml` of Geyser needs `enable-custom-content: true` (it is already set).
4. Download the extension GeyserDisplayEntity (id `geyserdisplayentity`, version 1.0.14, Geyser API 2.12, AGPL) from the
   GitHub releases page of that project and put the jar in `plugins/Geyser-Spigot/extensions/` (create the folder if missing).
5. Restart the server (Geyser reads packs, mappings and extensions at start only).
6. Check the Geyser log: no "Failed to load custom item" lines and the extension is listed as loaded. Join from Bedrock and
   look at a trophy, the ledger desk, a hat and a held pickaxe (see "Check in game" below).

A new build gets a new Bedrock pack version (Java patch number + 1, same pack identity), so Bedrock clients download
the update. Bump `BEDROCK_REV` in the tool when only the Bedrock side changed.

## What Bedrock players see

- Every custom item keeps its flat icon in inventories, chests and menus (stage 1).
- The 199 Java models made of elements also get a real 3D look through an attachable: held in the main or off hand
  (first and third person) and, with the GeyserDisplayEntity extension, as item displays in the world (trophies, ledger desk,
  hats, effect pieces, spirits, speech-bubble parchment items). Display transforms from the Java model are copied into the
  animations; the head-slot animation uses the display context the plugin uses (fixed for displays, head for hats, none for spirits).
- Models with several textures get one stitched texture each (stacked top to bottom).
- Not converted: text displays (the speech-bubble text lines), BetterModel boss models, armour trims or animations of items.
  Light emission (glowing parts) of Java elements is dropped.

## Check in game (not verified without a Bedrock client)

The geometry, uv and rotation conversion follows the java2bedrock rules (mirror x, swap east/west, flip up/down uv). The
numbers that place a model (`BASE_POS` in the tool: head slot centre, hand centre) are best guesses. If a model sits too high
or low in the head slot or in the hand, change `BASE_POS` once, bump `BEDROCK_REV`, rebuild. `previews/bedrock-3d-check.png`
shows the converted geometry drawn back from the Bedrock json next to the Java render.

`report.json` lists what was mapped and converted and what was not.
