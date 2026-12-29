
# Local-only input data

The original Sky Block input package is intentionally not committed to GitHub.

To run the server with the original world, extract the user-provided Sky Block resource archive locally and place:

- World folder: incoming/g1048.10161/g1048/ (must contain Anvil .mca region files)
- Game config: incoming/g1048.10161/config.yml

The loader reads those files without modifying them. Player block edits are stored separately under local_lan/data/world_overrides.json.

Do not commit the original APK/XAPK, extracted game assets, native libraries, region data, account database, or admin bootstrap password.