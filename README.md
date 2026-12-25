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

## Faun types for a .proto file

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

A message is a plain record. You can build it from `Person.empty`, match on it
and compare it like any other value.

A message is read one field at a time, starting from `empty`, in the order the
fields arrive. This also follows the format's rules for a field that occurs more
than once: the last value is kept, and a message sent in parts is merged.

Each type has three members that the library uses: `empty`, `merge_field` and
`write_to`. Generated types and types written by hand work the same way.

A kind, such as `Int32` or `Sint32`, chooses how a value is encoded. Both of
those are for an `Int`. The same kinds work for single, optional, repeated,
packed and map fields.

Unknown fields are kept, as in Google's implementations, so a program can pass
on messages from a newer one. A type written by hand may drop them.

`google.protobuf.Timestamp` is a message like any other, and isn't converted to
Faun's `Timestamp`. That type can't store unknown fields, and it would turn
seconds and nanoseconds that don't belong together into a different moment. To
convert one, use
`Timestamp.of_unix_nanoseconds(at.seconds * 1000000000 + at.nanos)`. `Duration`
works the same way.

Every enum has an `Unrecognized` case, so a new value from a sender isn't an
error. This includes enums that proto2 calls closed.

An error has the path to the field. `text that is not UTF-8 in field 4.1` means
field 1 of the message in field 4.

An integer that is too large for its field is written modulo the field's size,
so check it first if that could happen. This can't happen with an unsigned
field, because of its type.

A message nested more than a hundred deep is rejected, as in Google's
implementations, so that input can't use up the stack.

If a required field is missing, you don't get an error. A number or a text has
its default value, and a message is `Error(Missing)`.

JSON, text format, extensions and services aren't supported. An extension is
kept as an unknown field. Defaults that a proto2 file sets for its fields aren't
generated. For an optional field, write `.ok_or(8080)` where you read it.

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
