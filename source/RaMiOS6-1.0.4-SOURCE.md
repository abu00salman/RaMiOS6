# RaMiOS6 1.0.4 source
Unofficial modified build of WebKit6 by aronsz26, base v1.1.2, GPL-3.0.
Original project: https://github.com/aronsz26/WebKit6
The upstream commit is recorded in upstream-commit.txt. WebKit6 contains the
working source snapshot and original license and dependency manifests.
working-tree.patch records local changes. The loader source includes the
guard-file path change observed in the tested binary. The original tested
source and recipes for RaM's reverse broker and Global PiP are in build-recipes.
The runtime-overlay records local legacy runtime source changes.
Use the existing ARMv7 build toolchain and legacy SDK from Apple's authorized
developer distribution; the proprietary SDK/compiler/linker are not included.
Refer to upstream build instructions and manifests for external source dependencies.
Local build paths in the recipes are Mac-specific; adapt them when rebuilding.
These are experimental packages tested on a single iPhone 5/iOS 6.1.3.
No device token, password, IPTV account, device database, or Apple SDK is included.
The snapshot has not been independently rebuilt bit-for-bit from a clean machine.
