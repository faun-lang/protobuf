"""Compares the library with prost on messages of two shapes.

    pip install grpcio-tools; python3 benchmarks/run.py

Checks that both programs read the same, then writes the ratios of their
times, the least of several runs, and of their instructions under valgrind.
"""

import pathlib
import random
import re
import subprocess
import sys
import tempfile
import time

here = pathlib.Path(__file__).resolve().parent
work = pathlib.Path(tempfile.mkdtemp())


def run(*command, **options):
    return subprocess.run([str(part) for part in command], check=True, **options)


run("faun", "build", "-o", work / "protoc-gen-faun", here / "../generator/protoc-gen-faun.fn")
(here / "generated").mkdir(exist_ok=True)
protoc = [sys.executable, "-m", "grpc_tools.protoc", f"-I{here}", here / "orders.proto"]
run(*protoc, f"--plugin=protoc-gen-faun={work}/protoc-gen-faun", f"--faun_out={here}/generated")
run(*protoc, f"--python_out={work}")
run("faun", "build", "-o", work / "faun", here / "orders.fn")
run("cargo", "build", "--release", "-q", "--target-dir", work / "target", cwd=here / "rust")
programs = [work / "faun", work / "target/release/orders"]

sys.path.insert(0, str(work))
import orders_pb2 as pb  # noqa: E402

chance = random.Random(1)
words = "red green blue lamp chair table glass long small Zürich Oslo Rome north".split()


def text(count):
    return " ".join(chance.choice(words) for _ in range(count))


def order():
    message = pb.Purchase(
        id=chance.randrange(1 << 40),
        customer=text(2),
        status=chance.randrange(3),
        address=pb.Address(street=text(3), city=text(1), country=text(1)),
        created=chance.randrange(1 << 60),
    )
    for _ in range(chance.randrange(1, 8)):
        message.items.add(name=text(2), count=chance.randrange(1, 300), cents=chance.randrange(-500, 90000))
    if chance.random() < 0.3:
        message.note = text(8)
    if chance.random() < 0.5:
        message.card = text(1)
    else:
        message.cash = chance.random() * 100
    for _ in range(chance.randrange(3)):
        message.labels[text(1)] = text(1)
    return message


def series():
    return pb.Series(
        name=text(1),
        times=[1_700_000_000_000 + 1000 * n for n in range(1000)],
        changes=[chance.randrange(-100, 100) for _ in range(1000)],
        values=[chance.random() for _ in range(1000)],
    )


def delimited(messages):
    from google.protobuf.internal.encoder import _VarintBytes

    parts = []
    for message in messages:
        body = message.SerializeToString()
        parts += [_VarintBytes(len(body)), body]
    return b"".join(parts)


def measured(program, task, large, small):
    times = []
    for _ in range(7):
        start = time.perf_counter()
        run(program, task, input=large, stdout=subprocess.DEVNULL)
        times.append(time.perf_counter() - start)
    counted = subprocess.run(
        ["valgrind", "--tool=callgrind", "--callgrind-out-file=/dev/null", program, task],
        input=small, capture_output=True,
    ).stderr.decode()
    return min(times), int(re.search(r"Collected : (\d+)", counted)[1])


inputs = {
    "orders": (delimited(order() for _ in range(100_000)), delimited(order() for _ in range(5_000))),
    "series": (delimited(series() for _ in range(1_500)), delimited(series() for _ in range(75))),
}
print("| Task | Time | Instructions |\n| --- | --- | --- |")
for name, (large, small) in inputs.items():
    for task in [f"count-{name}", f"copy-{name}"]:
        ours, theirs = [run(p, task, input=small, capture_output=True).stdout for p in programs]
        if len(ours) != len(theirs) or (name == "series" and ours != theirs):
            sys.exit(f"{task}: the outputs differ")
        (t1, i1), (t2, i2) = [measured(p, task, large, small) for p in programs]
        print(f"| {task} | {t1 / t2:.2f} | {i1 / i2:.2f} |", flush=True)
