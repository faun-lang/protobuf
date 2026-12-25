# protobuf

[Protocol Buffers](https://protobuf.dev) for
[Faun](https://github.com/faun-lang/faun): a `protoc` plugin that writes a Faun
type for each message of a .proto file, and the library that reads and writes
those types in the binary encoding.

```proto
message Person {
  string name = 1;
  optional string email = 2;
  repeated string nicknames = 3;
}
```

```ruby
import person {Person.*}
import protobuf {decode, encode}

ada = Person({name: "Ada", nicknames: ["Countess"], *Person.empty})

expect decode(encode(ada)) == Ok(ada)
expect ada.email == Error(Missing)
```

[`examples/address_book.fn`](examples/address_book.fn) is a whole program, with
[the module](examples/contacts.fn) written for
[its .proto file](examples/contacts.proto). The
[documentation](https://faun-lang.github.io/protobuf/) shows how to write a
message type by hand, with only the fields that a program needs.

## How to add to your project

Each [release](https://github.com/faun-lang/protobuf/releases)'s notes give the
line to add to your package's `uses`. Name the package `protobuf`, as the
generated code does.

A release also has `protoc-gen-faun` for Linux, macOS and Windows. Save it
under that name in your `PATH`, and run [protoc](https://protobuf.dev/downloads):

```sh
protoc --faun_out=src person.proto
```

`src` is the folder of your package's root module. Also name any
`google/protobuf/*.proto` file that yours imports.

## What a .proto file becomes

| Definition                          | Faun                                      |
| ----------------------------------- | ----------------------------------------- |
| a message `Outer.Inner`             | a type `OuterInner`, a record             |
| `int32`, `sint64`, `sfixed32`, …    | `Int`                                     |
| `uint32`, `fixed32`                 | `U32`                                     |
| `uint64`, `fixed64`                 | `U64`                                     |
| `float`, `double`                   | `F32`, `F64`                              |
| `string`, `bytes`                   | `Str`, `List(U8)`                         |
| `optional`, or a field of a message | `Result(T, [Missing])`                    |
| `repeated T`, `map<K, V>`           | `List(T)`, `Map(K, V)`                    |
| `oneof`                             | a `Result` of a type with a case for each |
| an enum's `PHONE_TYPE_MOBILE`       | `Mobile`, a case of `PhoneType`           |

A name that Faun's prelude or the generated code has gets a `_`, so
`google.protobuf.Timestamp` is `Timestamp_`. Comments become documentation.

## Decisions

- **A message is a plain record.** Build it from `Person.empty`, match on it and
  compare it like any other value.
- **Reading is a step for each field,** from `empty` to the message. That is
  one pass, in the order the fields arrive, and gives the format's rules for
  free: the last value counts, and a message in parts is merged.
- **A type describes itself with three members,** `empty`, `merge_field` and
  `write_to`. Generated types have no other access to the library than types
  written by hand.
- **A kind says how a value is encoded,** as `Int32` and `Sint32` do for the
  same `Int`. One set of kinds serves single, optional, repeated, packed and
  map fields.
- **Unknown fields are kept,** as Google's implementations do, so a program
  can pass on messages from a newer one. A type written by hand may drop them.
- **`google.protobuf.Timestamp` is a message like any other,** and not Faun's
  `Timestamp`, which has no place for unknown fields and would turn seconds and
  nanoseconds that do not belong together into another moment. To convert one, use
  `Timestamp.of_unix_nanoseconds(at.seconds * 1000000000 + at.nanos)`.
  `Duration` is the same.
- **Every enum has `Unrecognized`,** also one that proto2 calls closed, so a new
  value from a sender is not an error.
- **An error has a path.** `text that is not UTF-8 in field 4.1` is field 1 of
  the message in field 4.
- **An integer too large for its field is written modulo the field's size.**
  Check it first where it may be. An unsigned field's type rules it out.
- **A message inside a hundred others is rejected,** as by Google's
  implementations, so that input cannot exhaust the stack.
- **A required field that is absent is not an error.** A number or a text then
  has its default, and a message is `Error(Missing)`.
- **JSON, text format, extensions and services are left out.** An extension
  is kept as an unknown field. The default that proto2 can give a field is
  not generated: write `.ok_or(8080)`.

The step for each field follows
[elm-protocol-buffers](https://github.com/eriktim/elm-protocol-buffers) and
Rust's [prost](https://docs.rs/prost), and enums without their prefix follow
prost.

## Tests

The library passes every required test of Google's
[conformance suite](https://github.com/protocolbuffers/protobuf/tree/main/conformance)
for the binary encoding, in proto2, proto3 and edition 2023. It fails
[one recommended test](tests/conformance/expected_failures.txt), which expects
the text in an extension to be checked.

## Beside Rust's prost

The time this library takes as a multiple of the time
[prost](https://docs.rs/prost) takes, so below 1 is faster. The
[benchmarks](https://github.com/faun-lang/benchmarks) repository has the
programs, in `libraries/protobuf`. Rust is built with link-time optimization.

| Case                                      | Faun / Rust |
| ----------------------------------------- | ----------- |
| Decode orders: text, messages and a map   | 1.0x        |
| Encode series: packed numbers             | 1.8x        |
| Decode series                             | 2.2x        |
| Encode orders                             | 3.6x        |

A message with more than about 100 fields is slow to build: the compiler takes
seconds for 200.

## Releasing

Push a version tag. The release workflow tests the library, bundles it,
publishes the bundle and the plugin on the tag's release, and publishes the
documentation to GitHub Pages. A breaking change raises the minor version, and
anything else the patch version.

## License

[Zero-Clause BSD](LICENSE), as Faun is.
