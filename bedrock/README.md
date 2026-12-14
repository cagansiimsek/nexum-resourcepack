# Nexum Bedrock pack (generated)

Built by `tools/build_bedrock.py` from the Java pack v2.23.0. 279 Geyser item mappings, 261 icons.
Do not edit by hand: re-run the tool after each new Java pack.

    python3 -I tools/build_bedrock.py releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.23.0.zip <path to the Skygrind repo>

## Go-live steps (Ops)

1. Copy `nexum-bedrock.mcpack` to `plugins/Geyser-Spigot/packs/` on the server.
2. Copy `custom_mappings/nexum_items.json` to `plugins/Geyser-Spigot/custom_mappings/` (create the folder if missing).
3. `config.yml` of Geyser needs `enable-custom-content: true` (it is already set).
4. Restart the server (Geyser reads packs and mappings at start only).
5. Check the Geyser log: no "Failed to load custom item" lines. Join from Bedrock and look at a custom item.

A new Java pack version gives a new Bedrock pack version (same pack identity), so Bedrock clients download the update.
Stage 1 gives every custom item its own icon and name. It does not add 3D models, armour looks or animations on Bedrock.
`report.json` lists what was mapped and what was not.
