#!/bin/sh
# Checks that `examples/contacts.fn` is what the generator writes, or writes it
# with `--update`. Needs the grpcio-tools package.
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -r "$work"' EXIT
faun build -o "$work/protoc-gen-faun" generator/protoc-gen-faun.fn > /dev/null
[ "${1:-}" = --update ] && out=examples || out=$work
python3 -m grpc_tools.protoc -Iexamples --plugin="$work/protoc-gen-faun" \
  --faun_out="$out" contacts.proto
diff -u examples/contacts.fn "$out/contacts.fn"
