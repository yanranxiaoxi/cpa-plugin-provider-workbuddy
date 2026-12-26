#!/bin/bash
# Cross-compile the plugin with Zig as the C toolchain.
# Tags build every supported platform; other pipelines build linux/amd64 only.
set -euo pipefail

tools=$(mktemp -d)
trap 'rm -rf "$tools"' EXIT
wheels=https://files.pythonhosted.org/packages
case $(uname -m) in
x86_64)
	wheel=$wheels/9d/ef/494f128ea7ec3345850bbd75d2cb7b987006fb5601c37543e8fa83e5e3d4/ziglang-0.14.1-py3-none-manylinux_2_12_x86_64.manylinux2010_x86_64.musllinux_1_1_x86_64.whl
	sum=6eb9d4d759b292c83810dbee2e9e8e3fbfbf01d864e6e9811bae711fd74e1c2f ;;
aarch64)
	wheel=$wheels/94/84/2ca431d4f7984a260b5115a5ab130c1459d0b0ed08c5ae7d4093e52cb4a3/ziglang-0.14.1-py3-none-manylinux_2_17_aarch64.manylinux2014_aarch64.musllinux_1_1_aarch64.whl
	sum=7994b27f3cbfcedea43f9b7552e38b45857bdf0e9a45065474092dd74e7048cf ;;
*) echo "Unsupported runner: $(uname -m)" >&2; exit 1 ;;
esac
curl -fsSL --retry 3 --max-time 600 -o "$tools/zig.whl" "$wheel"
echo "$sum  $tools/zig.whl" | sha256sum -c -
python3 -m zipfile -e "$tools/zig.whl" "$tools"
chmod +x "$tools/ziglang/zig"
export PATH="$tools/ziglang:$PATH" CGO_ENABLED=1

version="0.0.0-nightly.${CI_PIPELINE_IID}.${CI_COMMIT_SHORT_SHA}"
platforms='linux/amd64'
if [ -n "${CI_COMMIT_TAG:-}" ]; then
	version=${CI_COMMIT_TAG#v}
	if [[ "$version" == 0.0.0-nightly.* || ! "$version" =~ ^[0-9][0-9A-Za-z._-]{0,99}$ ]]; then
		version="0.0.0-tag.$(printf %s "$CI_COMMIT_TAG" | sha256sum | cut -c1-16)"
	fi
	platforms='linux/amd64 linux/arm64 darwin/amd64 darwin/arm64 windows/amd64 windows/arm64'
	python3 ci/darwin_stubs.py "$tools/macos"
fi

mkdir -p dist
printf '%s' "$version" > dist/version
for platform in $platforms; do
	os=${platform%/*} arch=${platform#*/}
	cpu=x86_64
	[ "$arch" = amd64 ] || cpu=aarch64
	case $os in
	linux) cc="zig cc -target $cpu-linux-gnu.2.17" ext=so ;;
	darwin) cc="zig cc -target $cpu-macos.12.0 -F$tools/macos -L$tools/macos" ext=dylib ;;
	windows) cc="zig cc -target $cpu-windows-gnu" ext=dll ;;
	esac
	echo "Building $PLUGIN $version for $platform"
	GOOS=$os GOARCH=$arch CC=$cc go build -mod=readonly -trimpath -buildmode=c-shared \
		-ldflags "-s -w -X $VERSION_SYMBOL=$version" -o "dist/${os}_$arch/$PLUGIN.$ext" "$ENTRY"
done
