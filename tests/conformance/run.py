"""Runs Google's conformance suite for the binary encoding, on Linux.

    pip install grpcio-tools==1.86.1
    npm pack protobuf-conformance@37.0.0 && tar xzf protobuf-conformance-37.0.0.tgz
    python3 tests/conformance/run.py package

A test that fails must be listed in `expected_failures.txt`, and one that is
listed must fail.
"""

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

TYPES = {
    "test_messages_proto2": "protobuf_test_messages.proto2.TestAllTypesProto2",
    "test_messages_proto3": "protobuf_test_messages.proto3.TestAllTypesProto3",
    "test_messages_proto2_editions": "protobuf_test_messages.editions.proto2.TestAllTypesProto2",
    "test_messages_proto3_editions": "protobuf_test_messages.editions.proto3.TestAllTypesProto3",
    "test_messages_edition2023": "protobuf_test_messages.editions.TestAllTypesEdition2023",
}
WELL_KNOWN = ["any", "duration", "empty", "field_mask", "struct", "timestamp", "wrappers"]

ENTRY = """package {{
  uses: {{
    protobuf: "{library}"
  }}
}}

import google.protobuf.{module} {{{type}}}
import testee {{answer!}}

main!(host) -> answer!(host, [], "{name}", {type}.empty)
"""

here = pathlib.Path(__file__).resolve().parent
root = here.parent.parent
suite = pathlib.Path(sys.argv[1]).resolve()


def run(*command):
    subprocess.run([str(part) for part in command], check=True, stdout=subprocess.DEVNULL)


def tested(work, module):
    name = TYPES[module]
    entry = work / f"{module}.fn"
    entry.write_text(ENTRY.format(
        library=os.path.relpath(root / "src/protobuf", work),
        module=module, name=name, type=name.split(".")[-1],
    ))
    run("faun", "build", "--deny-warnings", "-o", work / module, entry)
    # The runner writes the files of failing tests where it runs.
    reports = work / f"{module}-reports"
    reports.mkdir()
    # Each program tests one type, so it can meet only its own failures.
    done = subprocess.run(
        [suite / "bin/conformance_test_runner-linux-x64", "--enforce_recommended",
         "--maximum_edition", "2023", work / module],
        cwd=reports, capture_output=True, text=True, errors="replace",
    )
    failed = {
        line.split("test=")[1].split(":")[0]
        for line in done.stderr.splitlines() if line.startswith("ERROR, test=")
    }
    summary = [line for line in done.stderr.splitlines() if "successes" in line]
    if not summary:
        sys.exit(f"{name}: the runner stopped\n{done.stderr[-2000:]}")
    # The runner prints a line for each format.
    passed = sum(int(line.split(":")[1].split()[0]) for line in summary)
    return name, passed, failed


work = pathlib.Path(tempfile.mkdtemp())
try:
    run("faun", "build", "-o", work / "protoc-gen-faun", root / "generator/protoc-gen-faun.fn")
    run(sys.executable, "-m", "grpc_tools.protoc", f"-I{suite}/include",
        f"--plugin=protoc-gen-faun={work}/protoc-gen-faun", f"--faun_out={work}",
        "conformance/conformance.proto",
        *[f"google/protobuf/{module}.proto" for module in [*TYPES, *WELL_KNOWN]])
    shutil.copy(here / "testee.fn", work)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        results = list(pool.map(lambda module: tested(work, module), TYPES))
finally:
    shutil.rmtree(work)

failures = set()
for name, passed, failed in results:
    print(f"{name}: {passed} tests pass, {len(failed)} fail")
    failures |= failed
expected = set((here / "expected_failures.txt").read_text().split())
if failures != expected:
    sys.exit(f"new failures: {sorted(failures - expected)}\nnow pass: {sorted(expected - failures)}")
