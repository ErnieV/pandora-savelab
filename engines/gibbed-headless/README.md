# Gibbed headless bridge — integration candidate

Pandora-authored MIT .NET 10 executable. It uses the public Serialize and
Deserialize API of the selected local Gibbed libraries, not the WPF editor.
It does not include or download Gibbed assemblies, data dumps, MiniLZO.dll,
game content, or any dependency. Native library compatibility is **unproven**.

```bash
dotnet build engines/gibbed-headless/Gibbed.Headless.csproj -c Release
```

The bridge can compile without Gibbed; to actually run it, provide a reviewed
local modern .NET-compatible build of Gibbed's FileFormats, ProtoBufFormats,
GameInfo, Gearbox.Common, Gibbed.IO and their dependencies in one directory.
The target revision is
[e7afdaf45265024725d55d9d19dfee5ce077ff2b](https://github.com/gibbed/Gibbed.Borderlands2/tree/e7afdaf45265024725d55d9d19dfee5ce077ff2b).
The bridge embeds that target as protocol metadata; it cannot attest that
supplied DLLs came from that commit. Do not load unknown DLLs or expect the
legacy Windows executables to run on macOS.

The remaining native port task is real: old net40 project references,
protobuf-net 2.4, SharpZipLib 0.86, MiniLZO, and game-derived Dump resources
need a dependency/license audit and portable implementations or legitimate
local resource access. Start at FileFormats/SaveFile.cs and run its strict
Deserialize with settings None. No ignores, no forced parser mode or
auto-detection across PC/console. Build the dependency graph in an external
checkout; test assembly load and compression first, then synthetic saves.
Do not commit data dumps, proprietary tables or old binary DLLs.

The bridge exposes only character info and inventory collections
with native indices, raw legacy component references, and opaque packed
serial fingerprints; it does not yet decode packed gear or map grade to
level. A second stage should audit the upstream native serial API and data
resource licenses, then add read-only decoding. Roundtrip is memory-only
and compares bytes. Check outer SHA1 and declared size before invoking the
upstream parser. No write operation or verified Xbox Series compatibility.

```bash
pandora native-inspect /path/to/own.sav --format bl2-pc \
  --gibbed-engine engines/gibbed-headless/bin/Release/net10.0/Gibbed.Headless.dll \
  --gibbed-libraries /path/to/reviewed-local-compatible-libraries

# Use bl2-x360 only for a known unwrapped legacy Xbox 360 payload,
# never because an Xbox Series S is the source.
```

The repo's .NET CI builds the reflection bridge on Linux/macOS/Windows;
that alone does not validate execution with native libraries. No native
Gibbed parse was run during this change.

## Separate TPS adapter

The same executable has a distinct `tps inspect|roundtrip PC|X360 save library-directory` invocation that loads only the Oz namespace from the reviewed TPS directory. `self-test` verifies synthetic projection and checksum, not native libraries. See [PS-09 status](../../docs/ps09-status.md).
