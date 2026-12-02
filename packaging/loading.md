# NeoX asset & script loading (`neox.xml`)

Reference for how the NeoX client resolves resources and Python modules, where
the load order is defined, and how to read and edit that definition.

## `neox.xml`

`neox.xml` is the engine's root configuration file. It is read at startup and
declares engine/runtime settings and, most importantly, the **filesystems** —
the ordered set of mounts the engine searches when it loads any asset or script.

### Locations

Two copies exist and use the same grammar:

| Path | Role |
| --- | --- |
| `<game>\neox.xml` | Ships with the client (the executable's working directory). |
| `<game>\Documents\neox.xml` | Runtime/updated copy; carries post-update and DLC mounts and a higher `<restart version>`. It is the more complete of the two. |

`<game>` is the install directory containing the client executable.

### Encryption

`neox.xml` is stored encrypted. The container is:

```
file = uint32_LE plaintext_length  ||  AES-128-ECB( plaintext padded to a 16-byte multiple )
```

- **Cipher:** AES-128, **ECB** mode, no IV.
- **Key (16 bytes):** `21 40 65 7d 61 36 5e 43 30 64 77 35 71 34 53 57`
  — ASCII `!@e}a6^C0dw5q4SW`.
- **Padding:** zero bytes up to the next 16-byte boundary. The engine reads
  exactly `plaintext_length` bytes and ignores the padding.

**Decrypt:** read the 4-byte little-endian length, AES-128-ECB-decrypt the rest
with the key, truncate to that length.

**Encrypt:** zero-pad the plaintext to a 16-byte multiple, AES-128-ECB-encrypt
with the key, prepend the 4-byte little-endian plaintext length. ECB is
deterministic, so re-encrypting unmodified plaintext reproduces the original
file byte-for-byte.

A reference implementation is provided alongside this document:
`neox_xml_codec.py` (pure Python standard library).

```
python -I neox_xml_codec.py decrypt <game>\neox.xml  neox.xml       # to plaintext
python -I neox_xml_codec.py encrypt  neox.xml  <game>\neox.xml       # back to the client
```

The decrypted reference copy of `<game>\Documents\neox.xml` is provided here as
`neox.xml`.

### Top-level structure

Root element `<ppg3d>`. Sections:

| Element | Intent |
| --- | --- |
| `<packages>` | Engine feature packages to load (e.g. `python3`). |
| `<client>` | Window and client runtime: `ResourceRoot`, resolution, frame-rate limits, crash-dump, trace ports, memory-record modes. |
| `<python>` | Python runtime flags (`Optimize`, `ThreadEnable`). |
| `<render>` | Renderer backend (D3D11/Metal), shadows, shader-cache behavior. |
| `<cocosui>` | CocosUI 2D/UI subsystem: sprite batching, texture threads, font metrics, optional `MergeSprite` atlas groups. |
| `<world>` | 3D world/scene rendering: skinning, shadows, instancing, vegetation, animation threading. |
| `<neox_check version="…"/>` | Engine/platform variant tag (e.g. `PC`). |
| `<log>` | Log file name pattern and rotation (`%WORKDIR%`, `%ROTATE%`). |
| `<profiling>` | Memory/performance monitors. |
| `<filesystems>` | **Resource and script mounts and their search order** (see below). |
| `<wwise>` | Wwise audio memory-pool sizes. |
| `<restart>` | Config `version` token. |

## Filesystems (the load order)

```xml
<filesystems all_npk_list_file="resdb">
  <filesystem name='res'>    ... loaders ... </filesystem>
  <filesystem name='script'> ... loaders ... </filesystem>
</filesystems>
```

- `all_npk_list_file="resdb"` — name of the master manifest enumerating the
  packaged `.npk` archives the filesystems mount.
- Each `<filesystem>` is a named namespace resolved independently:
  - **`res`** — all non-code assets: textures, models, scenes, UI, audio banks, data/config files.
  - **`script`** — Python code modules (the import namespace).

### Loader grammar

```xml
<loader name='TYPE' opener='OPENER' root='PATH' depth='N'/>
```

| Attribute | Values | Meaning |
| --- | --- | --- |
| `name` (type) | `npk` | Mount `.npk` archive(s) found under `root`. |
| | `discrete` | Mount **loose files** on disk under `root`. |
| | `cloud` | On-demand resources fetched and cached under `root`. |
| `opener` | `sys` | Read from the real filesystem. |
| | `asset` | Read from the platform asset bundle (`root` is the bundle-relative name). |
| `root` | path | Directory to mount, with variable substitution (below). |
| `depth` | integer | Directory scan depth under `root`. For `npk`, how deep to search for `.npk` files; for `discrete`, how deep to index loose files. `depth='0'` = the `root` directory itself only, no subdirectories. |

### Path variables

| Variable | Resolves to |
| --- | --- |
| `%WORK_DIR%` / `%WORKDIR%` | The client executable's working directory, `<game>`. |
| `%DOC_DIR%` | The game data directory holding updated/downloaded content, `<game>\Documents`. |
| `%ROTATE%` | Log rotation index (used only in `<log>`). |

### Resolution and override rule

Within a filesystem, loaders are listed in **priority order, highest first**.
To resolve a virtual path, the engine queries loaders **top to bottom and uses
the first one that contains the path**. Therefore:

- **Earlier loaders override later ones** for the same virtual path.
- Patch and overlay mounts (`*_patch`, `gray_*`) and loose (`discrete`) roots
  are placed **above** their base archives so their contents take precedence.
- A virtual path is relative to the loader's `root` (and, for `npk`, is the
  entry path inside the archive).

### `res` order (from `<game>\Documents\neox.xml`)

| # | type | opener | root | depth |
| --- | --- | --- | --- | --- |
| 1 | npk | sys | `%DOC_DIR%\res_dlc_low` | 0 |
| 2 | npk | sys | `%DOC_DIR%\gray_res` | 0 |
| 3 | npk | sys | `%DOC_DIR%\res4` | 2 |
| 4 | npk | sys | `%DOC_DIR%\res3` | 2 |
| 5 | npk | sys | `%DOC_DIR%\res2` | 2 |
| 6 | npk | sys | `%DOC_DIR%\res` | 2 |
| 7 | npk | sys | `%DOC_DIR%\res_silent1` | 4 |
| 8 | npk | sys | `%DOC_DIR%\res_dlc_dress` | 3 |
| 9 | npk | sys | `%DOC_DIR%\res_dlc_scene` | 3 |
| 10 | npk | sys | `%DOC_DIR%\res_dlc_y2` | 3 |
| 11 | npk | sys | `%DOC_DIR%\res_dlc_patch` | 3 |
| 12 | npk | sys | `%DOC_DIR%\res_dlc` | 3 |
| 13 | npk | sys | `%DOC_DIR%\res_silent3_patch` | 2 |
| 14 | npk | sys | `%DOC_DIR%\res_silent3` | 2 |
| 15 | npk | sys | `%DOC_DIR%\res_silent_patch` | 2 |
| 16 | npk | sys | `%DOC_DIR%\res_silent` | 2 |
| 17 | npk | sys | `%WORK_DIR%\res` | 2 |
| 18 | npk | sys | `%WORK_DIR%\res2` | 2 |
| 19 | npk | sys | `%WORK_DIR%\res3` | 2 |
| 20 | npk | sys | `%WORK_DIR%\res4` | 2 |
| 21 | npk | asset | `res` | 2 |
| 22 | cloud | sys | `%DOC_DIR%\res\cloud_thd` | — |
| 23 | discrete | sys | `%DOC_DIR%\res` | 0 |
| 24 | discrete | sys | `%DOC_DIR%\res_silent` | 0 |
| 25 | discrete | sys | `%WORK_DIR%\res` | 0 |

### `script` order (from `<game>\Documents\neox.xml`)

| # | type | opener | root | depth | archive |
| --- | --- | --- | --- | --- | --- |
| 1 | npk | sys | `%DOC_DIR%\gray_script_patch` | 0 | `gray_script_patch.npk` |
| 2 | npk | sys | `%DOC_DIR%\gray_script` | 0 | `gray_script.npk` |
| 3 | discrete | sys | `%DOC_DIR%\script` | 0 | loose files |
| 4 | npk | sys | `%DOC_DIR%\script_patch` | 0 | `script_patch.npk` |
| 5 | npk | sys | `%DOC_DIR%\script` | 0 | `script.npk` |
| 6 | discrete | sys | `%WORK_DIR%\script` | 0 | loose files |
| 7 | npk | sys | `%WORK_DIR%\script` | 0 | `script.npk` (game root) |
| 8 | npk | asset | `script` | 0 | asset bundle |

The `<game>\neox.xml` copy declares the same two filesystems with the same
loader grammar; it omits some of the DLC/`gray_*`/`cloud` `res` mounts present
in the `Documents` copy.

## Packages

- An `.npk` is a NeoX package archive. A single `root` may contain several
  `.npk` files; the engine discovers them under `root` to the loader's `depth`,
  and the `resdb` manifest enumerates the full packaged set.
- An entry inside an `.npk` is addressed by its virtual path (e.g. a script
  module `mbengine/client/AsioGateClient.py`, a resource `ui/...`).
- A `discrete` mount serves the same virtual paths from loose files laid out as
  a directory tree under `root`.

## Looking up the effective load order

1. Decrypt `neox.xml` (prefer `<game>\Documents\neox.xml`; also check
   `<game>\neox.xml`) using the key and container format above, or
   `neox_xml_codec.py`.
2. Read `<filesystems>`. For the namespace of interest (`res` or `script`),
   the `<loader>` list is the search order, highest priority first.
3. Substitute `%WORK_DIR%` → `<game>` and `%DOC_DIR%` → `<game>\Documents`, then
   resolve each `root` on disk to see which archives/folders are actually
   present and participating.
