# Pocket for Linux x86-64

Extract **Pocket-Linux.zip** into a new directory on a filesystem that allows execution. Use these commands from its `Pocket-Linux` directory.

```sh
sha256sum --quiet --check SHA256SUMS.txt
./desktop.sh
```

The desktop launcher opens a browser on a private loopback address. Use `./desktop.sh --no-browser` to print the address without opening the browser. Keep the terminal open while working. Press Ctrl+C to stop the server.

## Run individual tools

```sh
./pocket.sh --find spreadsheet
./pocket.sh --describe doc.xlsx_create
./pocket.sh doc.xlsx_create --example --out example.xlsx
./pocket.sh doc.docx_create --args '{"title":"Notes","paragraphs":["First day."]}' --out notes.docx
printf '%s\n' '{"values":[2,4,6]}' | ./pocket.sh math.summary
```

The CLI runs locally. Relative output paths use the current directory. Existing files are preserved. For private data, prefer standard input or `--input` over command-line arguments.

For a host with local stdio MCP support, choose the **absolute path to mcp.sh** as the command with no arguments. This launcher uses the bundled runtime. The generic plugin configuration inside `Pocket/` still targets a separately installed Python. Public data routes require network access and a host authorized for those reads.

## Compatibility

This build targets Debian 13 on x86-64. It includes CPython 3.13.5. No system Python, pip installation, account setup or administrator permissions are needed for local execution. It requires `/bin/sh`, the x86-64 Linux dynamic loader, glibc 2.38 or newer, and compatible system libraries. These include OpenSSL 3.4 or newer with the 3.x ABI, zlib, Expat, bzip2, liblzma and libuuid. A desktop browser is required for the graphical interface. Older distributions, musl Linux and ARM machines need a different build. The generic Pocket archive can be used with a compatible installed Python instead.

If extraction lost executable permissions, run the following after verifying the package.

```sh
chmod +x desktop.sh pocket.sh mcp.sh runtime/bin/python3.13
```

Move the directory as a unit and invoke the launchers directly. Do not place a launcher symlink in another directory. The launchers resolve the interpreter from their own directory, ignore Python environment variables and skip site packages and bytecode writes. This is an application runtime. Several optional Python integrations, development files and tests are omitted.

## Integrity and redistribution

Compare the ZIP hash to a trusted, independently supplied SHA-256 digest before use. The included checksum list detects changes to unpacked files. It cannot establish who published the ZIP. `BUILD.json` records package versions and the exact input archive and interpreter digests. The nested `Pocket/` is the unmodified file tree of `pocket.zip` and retains its own checksums.

Copyright (c) 2001-2024 Python Software Foundation. All Rights Reserved. No CPython implementation files have been edited. This distribution relocates the Debian interpreter and a subset of its standard library, omits unused modules and adds separate Pocket launchers. The system shared libraries remain on the host. Keep the following notices together with the runtime.

- `runtime/lib/python3.13/LICENSE.txt` contains the Python license agreements.
- `runtime/DEBIAN-COPYRIGHT.txt` contains the Debian package copyright and notices.
- `runtime/THIRD-PARTY-NOTICES.txt` contains the Python 3.13.5 license chapter and supplemental notices.

To reproduce this variant from the project source on a matching Debian 13 build machine, generate `build-galaxy/pocket.zip` first. Run `/usr/bin/python3.13 -I -S -B scripts/pack-linux.py`. The packer reads local package metadata and a trusted build, assembles the archive, then tests a fresh extraction with no Python on PATH. It checks both manifests, interpreter paths, tool examples, a CLI spreadsheet, a stdio MCP document and the loopback desktop inventory before replacing `build-galaxy/Pocket-Linux.zip`.
