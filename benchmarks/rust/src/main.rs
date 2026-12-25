//! Reads messages that each follow their size, as `orders.fn` does.

use prost::Message;
use std::io::{Read, Write};

#[derive(Clone, PartialEq, Message)]
struct Order {
    #[prost(uint64, tag = "1")]
    id: u64,
    #[prost(string, tag = "2")]
    customer: String,
    #[prost(enumeration = "Status", tag = "3")]
    status: i32,
    #[prost(message, repeated, tag = "4")]
    items: Vec<Item>,
    #[prost(message, optional, tag = "5")]
    address: Option<Address>,
    #[prost(string, optional, tag = "6")]
    note: Option<String>,
    #[prost(oneof = "Payment", tags = "7, 8")]
    payment: Option<Payment>,
    #[prost(map = "string, string", tag = "9")]
    labels: std::collections::HashMap<String, String>,
    #[prost(fixed64, tag = "10")]
    created: u64,
}

#[derive(Clone, PartialEq, prost::Oneof)]
enum Payment {
    #[prost(string, tag = "7")]
    Card(String),
    #[prost(double, tag = "8")]
    Cash(f64),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, prost::Enumeration)]
#[repr(i32)]
enum Status {
    Unspecified = 0,
    Paid = 1,
    Sent = 2,
}

#[derive(Clone, PartialEq, Message)]
struct Item {
    #[prost(string, tag = "1")]
    name: String,
    #[prost(uint32, tag = "2")]
    count: u32,
    #[prost(sint64, tag = "3")]
    cents: i64,
}

#[derive(Clone, PartialEq, Message)]
struct Address {
    #[prost(string, tag = "1")]
    street: String,
    #[prost(string, tag = "2")]
    city: String,
    #[prost(string, tag = "3")]
    country: String,
}

#[derive(Clone, PartialEq, Message)]
struct Series {
    #[prost(string, tag = "1")]
    name: String,
    #[prost(uint64, repeated, tag = "2")]
    times: Vec<u64>,
    #[prost(sint32, repeated, tag = "3")]
    changes: Vec<i32>,
    #[prost(double, repeated, tag = "4")]
    values: Vec<f64>,
}

fn all<M: Message + Default>(mut input: &[u8]) -> Vec<M> {
    let mut messages = Vec::new();
    while !input.is_empty() {
        messages.push(M::decode_length_delimited(&mut input).expect("a message"));
    }
    messages
}

fn encoded<M: Message>(messages: &[M]) -> Vec<u8> {
    let mut output = Vec::new();
    for message in messages {
        message.encode_length_delimited(&mut output).expect("room");
    }
    output
}

fn main() {
    let mut input = Vec::new();
    std::io::stdin().read_to_end(&mut input).expect("input");
    let task = std::env::args().nth(1).expect("a task");
    let output = match task.as_str() {
        "count-orders" => {
            let orders = all::<Order>(&input);
            let items: usize = orders.iter().map(|order| order.items.len()).sum();
            format!("{items}\n").into_bytes()
        }
        "copy-orders" => encoded(&all::<Order>(&input)),
        "count-series" => {
            let series = all::<Series>(&input);
            let values: usize = series.iter().map(|one| one.values.len()).sum();
            format!("{values}\n").into_bytes()
        }
        "copy-series" => encoded(&all::<Series>(&input)),
        _ => panic!("no such task"),
    };
    std::io::stdout().write_all(&output).expect("output");
}
