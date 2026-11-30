# jASTERIX v0.1.7

Changes since v0.1.6.

## Windows

`jasterix_client` is now also available for Windows 10 or later (64-bit), as `jASTERIX_client_v0.1.7_win64.zip`.

- Unpack the zip and start `jasterix_client.exe` from the folder `jASTERIX_client_v0.1.7_win64`. No installation is necessary.
- The folder holds the executable, `libjasterix.dll` and the runtime libraries. It needs only Windows system DLLs.
- As with the AppImage, the definitions are not part of the package. Unpack `jasterix_definitions_v0.1.7.zip` and give its folder with `--definition_path`.
- The package is cross-compiled with MinGW GCC 14.2 (COMPASS repository, `docker/win_build.sh` and `docker/win_deploy_jasterix.sh`).

Source changes for Windows:
- `long` is replaced by `std::int64_t` / `std::uint64_t`. `long` has 32 bits on Windows, raw item values need 64 bits. On 64-bit Linux the types are identical.
- Portable time functions (`time_utc.h` replaces `timegm` / `gmtime_r`), PCAP network headers parsed without the Linux network headers, Windows memory functions, TBB and log4cpp handling for MinGW in CMake.

Tested on a Windows 10 PC against the Linux build of the same source: 96 runs (structured, flat and analyze) of the 27 checked-in samples, four IOSS recordings and one PCAP capture (135 MB). The output of all runs is identical to the Linux output, apart from line ends and file paths. Reading PCAP files needs no Npcap installation.

## New category: CAT240 Radar Video Transmission

Contributed by vog ([#52](https://github.com/OpenATSGmbH/jASTERIX/pull/52)).

- CAT240 edition 1.3 (EUROCONTROL-SPEC-0149-240, May 2015) with all data items I240/000 to I240/140, RE and SP.
- I240/030 Video Summary is decoded as text, e.g. `"Video Summary": "TEST VIDEO SUMMARY"`.

## Definitions: text in dynamic_bytes

- `dynamic_bytes` accepts the optional `"data_type": "string"`. The bytes are then decoded as text, not as `{"index", "length"}`. This is for fields with a length octet followed by ASCII characters, as I240/030. Without `data_type` the output is unchanged.
- A field that reaches past the end of the data, or that holds non-ASCII characters, gives a decode error, as with `fixed_bytes`.
- In flat mode (`--flat`, `--analyze`, COMPASS import), a `dynamic_bytes` field inside a record item now finds its length field.

## Library

- jASTERIX builds a shared library by default. `-DBUILD_SHARED_LIBS=OFF` builds a static library.
- The install now copies the bundled `json.hpp` next to the public headers. Before, a program that used the installed library did not compile (`json.hpp: No such file or directory`). Reported by vog ([#51](https://github.com/OpenATSGmbH/jASTERIX/pull/51)). The public API uses `nlohmann::json`, so a program must use the same nlohmann version (3.12.0).
- The install adds a pkg-config file `lib/pkgconfig/jasterix.pc` and the definitions in `share/jasterix/definitions`. `pkg-config --cflags --libs jasterix` gives the compiler and linker flags, `pkg-config --variable=datadir jasterix` the folder with `definitions`. The paths in `jasterix.pc` follow its location, so they are correct for every install prefix. Requested by vog ([#53](https://github.com/OpenATSGmbH/jASTERIX/issues/53)).

## Packaging

- The Linux AppImage is now built on AlmaLinux 8 (glibc 2.28), in the same Docker image as the COMPASS AppImage (COMPASS repository, `docker/run_make_jasterix_appimage.sh`). Debian 10, which built the earlier AppImages, has the same glibc version, so the AppImage runs on the same distributions: Debian 10 and later, Ubuntu 20.04 and later, RHEL/AlmaLinux/Rocky 8 and later.

## Tests

- New tests for CAT240: structured and flat decoding, a truncated and a non-ASCII Video Summary.
- `test_categories`: 80 test cases, 2395 assertions, all passing, also under AddressSanitizer.
