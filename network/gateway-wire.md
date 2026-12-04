# Gateway wire protocol

The gateway carries a bidirectional stream of **length-prefixed Protobuf messages**. Each message has a two-byte operation ID that selects its Protobuf schema. On the established connection, the framed messages are compressed with a continuous zlib stream and encrypted with a continuous RC4 stream.

This reference describes the **validated TCP gateway path**, from captured TCP payloads to complete gateway operations and their nested entity calls. The [gateway message flow](gateway-flow.md) explains the Python methods involved in connection setup and processing. [Gateway](gateway.md) describes the actors and interfaces. The separate [direct-link wire protocol](direct-link-wire.md) uses a different application envelope and transport setup.

The standard encrypted, zlib-enabled TCP login has been validated against recorded traffic. Gateway KCP, optional Zstd and alternative configuration paths do not have equivalent validation here.

## Layers and boundaries

```text
Receiving established gateway traffic

TCP payloads
  → ordered stream, with retransmissions removed
  → RC4 decryption
  → continuous zlib decompression
  → length-frame parsing
  → direction-specific operation selection
  → Protobuf body decoding
  → AsioGateClient callback
  → optional entity/method selection and MessagePack argument decoding
```

Handshake traffic uses the same application framing, but encryption and compression become active at different points. The phase tables below define those boundaries.

A TCP segment, socket read, compressed output block and gateway frame are different units. A frame can span several segments or reads; one segment or read can contain several frames. The connection's current transform state applies to stream bytes, not whole packets.

## Connection context

| Context | Purpose |
| --- | --- |
| Endpoint pair and TCP connection lifetime | Identify this connection, independently of later reuse of the same addresses and ports. |
| TCP sequence state in each direction | Reconstruct each unique payload byte in order. |
| Handshake phase in each direction | Identify clear, encrypted-uncompressed and encrypted-compressed portions. |
| Server seed and session key | Associate the key exchange and key with the connection. |
| Two independent RC4 states | Maintain the client-to-server and server-to-client keystream positions. |
| Compression state in each direction | Retain the zlib history after compression starts. |
| Incremental frame state | Retain partial length prefixes, operation IDs and bodies. |
| Direction-specific operation descriptors | Select the Protobuf schema from the operation ID. |
| Entity aliases and method-index context | Resolve nested entity calls after the outer message has been decoded. |

A new transport connection repeats the configured key exchange and starts fresh transport, cipher and compression state. Resuming a game session does not resume the previous TCP byte stream. Entity and method-index state has its own lifecycle: entity aliases are cleared on disconnection, while the restored script's RPC-salt reset hook returns without rebuilding its tables.

## TCP stream reconstruction

TCP provides ordered bytes to the running application. A packet-recording decoder must reconstruct that service before applying gateway transforms.

1. **Separate connections and directions.** Each direction has its own TCP sequence numbers and decoder state. A new connection using the same endpoint tuple begins a new lifetime.
2. **Locate payload in sequence space.** SYN consumes one sequence number before its payload; FIN also consumes a sequence number but contributes no application byte. Sequence comparisons account for 32-bit wraparound.
3. **Buffer out-of-order payload.** Only the contiguous next byte range is delivered to the gateway decoder.
4. **Remove retransmitted bytes.** Matching overlaps contribute their bytes once. Conflicting overlap contents make the reconstruction ambiguous; the validated research reconstruction rejects such conflicts.
5. **Retain unresolved gaps.** Missing bytes are not replaced with zeros or skipped. Later ciphertext cannot be interpreted correctly across an unresolved gap.

TCP acknowledgments, flags and headers are outside the gateway byte stream. Retransmissions never advance RC4 or zlib a second time. IP fragments, when present in raw capture input, require reconstruction before TCP processing.

Decoding from the start requires the initial stream position, handshake and matching key. A capture starting midstream cannot generally be decoded from the key alone: the cipher position, compression dictionary and frame position are also needed. Closing a capture with a partial frame or gap does not establish a complete message.

## Key exchange and cipher

### Key generation and submission

The client first sends `seed_request`; the gateway returns `seed_reply` containing a `SessionSeed`. `AsioGateClient._send_session_key()` generates 32 random bytes and takes their SHA-1 digest as the **20-byte session key**.

The client serializes this Protobuf structure before protecting it with RSA-OAEP:

| `SessionKey` field | Tag | Type |
| --- | ---: | --- |
| `random_padding_header` | 1 | Required bytes |
| `session_key` | 2 | Required bytes; the 20-byte key |
| `seed` | 3 | Required `int64`; the gateway's challenge |
| `random_padding_tail` | 4 | Required bytes |

The RSA ciphertext becomes required bytes field 1, `encryptstr`, of `EncryptString`, the body of `session_key`. The outer gateway frame remains clear at this step. The seed is a challenge included in the submission; it does not derive the random key. RSA protects this submission, rather than every later message.

The client calls `delay_enable_encrypt(key)` before dispatching the key-submission message. The submission is sent under the old clear state, and the new cipher applies to the following traffic. A recorder needs the matching session key or equivalent usable cipher-state evidence; the public seed and RSA ciphertext alone are insufficient.

### RC4 state

Each direction uses an independent standard RC4 state initialized from the same exact 20 key bytes. There is no additional key derivation, IV, nonce or initial keystream discard. Key scheduling starts from the identity permutation and the stream begins at byte zero at the direction's encryption boundary.

The RC4 state continues across messages and reads. Compression activation does not restart it. The entire framed message, including its length prefix and operation ID, is encrypted once encryption is enabled. TCP headers remain outside encryption.

## Compression and phase transitions

### Compression stream

The validated path uses zlib-wrapped DEFLATE, with a persistent stream in each direction. The shared native inflater uses window bits 15; the writer flushes with `Z_SYNC_FLUSH` and retains compression history. There is no fresh zlib header or dictionary for each gateway frame.

Sending applies framing, then compression, then encryption. Receiving reverses those transforms: RC4, then zlib, then frame parsing. A still-open zlib stream need not contain its terminal end marker for already emitted complete frames to be valid.

The frame contains **no per-message encryption or compression flags**. The connection phase determines the active transforms.

### Client → gateway

| Message/range | Operation | RC4 | zlib |
| --- | ---: | --- | --- |
| `seed_request` | 0 | Off | Off |
| `session_key` | 1 | Off | Off |
| `connect_server` | 2 | Starts at keystream byte zero | Off |
| Bytes after the complete `connect_server` frame | Various | Continues | Starts one continuous stream |

### Gateway → client

| Message/range | Operation | RC4 | zlib |
| --- | ---: | --- | --- |
| `seed_reply` | 0 | Off | Off |
| `session_key_ok` | 1 | Starts at keystream byte zero | Off |
| Bytes after the complete `session_key_ok` frame | Various | Continues | Starts one continuous stream |

These tables specify the validated standard new-connection login. `connect_reply` and subsequent entity messages are inside the server's compressed stream.

For a new connection, `AsioGateClient._connect_server()` calls `delay_enable_compress()` before sending `connect_server`, so that request remains uncompressed. The reconnect script submits its resume request before enabling the compressor directly. The latter path and the version-dependent Zstd branch have not received the same separate capture validation. The restored configuration disables Zstd.

### Transitions within a read

A transition can occur inside a TCP payload or socket read. Its position is derived from the complete boundary frame, not from packet size or a fixed captured offset:

1. The clear-frame parser consumes through `session_key` on client-to-server traffic, or `seed_reply` on server-to-client traffic.
2. Bytes following that clear frame belong to RC4, even when they arrived in the same read. Each direction starts its own cipher state there.
3. The first decrypted frame is accumulated without inflation: `connect_server` or `session_key_ok` respectively.
4. Once that frame's `4+L` bytes are complete, the remaining decrypted bytes enter the new zlib stream. RC4 retains its current state.
5. Subsequent decrypted chunks continue through the same inflater and incremental frame parser.

Splitting a boundary frame across reads only delays completion. Coalescing it with later data does not change the boundary. Compression detection based on a possible zlib header is a decoder heuristic, not a protocol flag or negotiation message.

## Application frame

Offsets are relative to the start of the clear or fully transformed frame. Sizes are in bytes.

| Offset | Size | Meaning |
| --- | --- | --- |
| 0 | 4 | Unsigned little-endian length `L` of operation ID plus Protobuf body |
| 4 | 2 | Unsigned little-endian operation ID |
| 6 | `L − 2` | Protobuf body selected by that operation and direction |

The complete frame occupies **`4+L` bytes**. The length excludes its own prefix and includes the two-byte operation. An empty `Void` body therefore gives `L=2` and a six-byte frame.

For example, the clear client `seed_request` frame is:

```text
02 00 00 00  00 00
└─ L = 2 ─┘  op 0
```

The decrypted, uncompressed server `session_key_ok` is `02 00 00 00 01 00`; those are its application bytes, not its encrypted wire bytes.

The parser retains incomplete prefixes and bodies and extracts consecutive complete frames. A meaningful gateway frame has `L >= 2`. The native parser has a configured receive-size limit whose value is not established here. MagicHound's 16 MiB guard is a tool limit, not evidence of the native protocol maximum.

## Operation ID and Protobuf schema

The operation ID is the method ordinal in a direction-specific Protobuf service descriptor. It is not an entity RPC method index. All message names below are in the `mobile.server` package.

### Client → gateway: `IGateService`

| ID | Operation | Body schema |
| ---: | --- | --- |
| 0 | `seed_request` | `Void` |
| 1 | `session_key` | `EncryptString` |
| 2 | `connect_server` | `ConnectServerRequest` |
| 3 | `entity_message` | `EntityMessage` |
| 4 | `soul_message` | `EntityMessage` |
| 5 | `reg_md5_index` | `Md5OrIndex` |
| 6 | `service_message` | `ServiceMessage` |
| 7 | `forward_aoi_pos_info` | `ForwardAoiInfo` |
| 8 | `custom_message` | `CustomMessage` |

### Gateway → client: `IGateClient`

| ID | Operation | Body schema |
| ---: | --- | --- |
| 0 | `seed_reply` | `SessionSeed` |
| 1 | `session_key_ok` | `Void` |
| 2 | `connect_reply` | `ConnectServerReply` |
| 3 | `create_entity` | `EntityInfo` |
| 4 | `destroy_entity` | `EntityInfo` |
| 5 | `entity_message` | `EntityMessage` |
| 6 | `chat_to_client` | `OutBandInfo` |
| 7 | `reg_md5_index` | `Md5OrIndex` |
| 8 | `dispatch_filter_message` | `FilterMessage` |
| 9 | `forward_aoi_info` | `ForwardAoiInfo` |
| 10 | `custom_message` | `CustomMessage` |

These tables list declared operations, including entries without confirmed ordinary Python call sites. A declaration establishes the payload schema, not how frequently or whether a particular build uses it.

Protobuf field tags identify fields; they are not fixed byte offsets. Bodies follow their proto2 schemas, including optional fields and defaults. `SessionSeed`, for example, contains required `int64` field 1, `seed`. The full definitions are in [client_gate_pb2.py](../../../script/mbengine/common/proto_python/client_gate_pb2.py) and [common_pb2.py](../../../script/mbengine/common/proto_python/common_pb2.py).

## Nested entity calls

Outer framing and operation decoding do not require an entity registry or RPC salt. Those become necessary when interpreting the game call inside an `EntityMessage`.

### `EntityMessage`

| Tag | Field | Type and default | Meaning |
| ---: | --- | --- | --- |
| 1 | `routes` | Optional bytes | Routing metadata; not exposed as an argument of the Python entity-message callback. |
| 2 | `id` | Optional bytes, default empty | Full entity ID, when supplied. |
| 3 | `method` | Required `Md5OrIndex` | Literal method name or numeric method index. |
| 4 | `parameters` | Optional bytes | Encoded arguments; the restored client uses MessagePack. |
| 5 | `reliable` | Optional bool, default true | Entity-message reliability metadata; it does not select per-frame encryption or compression. |
| 6 | `localid` | Optional `int32`, default −1 | Connection-local entity alias. |

On receive, `AsioGateClient.decode_id()` learns an alias from a supplied full ID and positive `localid`. A later call can omit the full ID and use that alias. `EntityManager` selects the local entity after ID normalization.

### Method names and indexes

`Md5OrIndex` contains optional bytes field 1, `md5`, and optional **`sint32`** field 2, `index`, with default −1. Despite the field name, the literal-name path places the method name itself in `md5`. `sint32` uses Protobuf ZigZag encoding, unlike an ordinary `int32` field.

- A negative index selects the literal name.
- A nonnegative index is resolved using the receiving side's method-name table.

`RpcIndexer` calculates an index from a method name and a salt string:

```text
digest = MD5(UTF8(method_name + salt))
index  = big_endian_uint32(digest[12:16]) & 0x7fffffff
```

The client chooses its receive salt so registered names have distinct indexes, then advertises it through `set_send_rpc_salt`. The peer can supply the salt used for calls in the opposite direction. Before a send salt is available, the sender uses literal names. Resolving a numeric index requires both the applicable salt and a candidate-name registry; the index cannot recover an arbitrary name by itself. These salts do not participate in RC4 encryption.

After method resolution, `Globals.protoencoder` unpacks the MessagePack parameter bytes. `AsioGateClient.entity_message()` invokes the selected entity method; its RPC decorator binds and converts arguments as declared. A reply from game logic is generally another incoming or outgoing entity call, not an automatic return frame paired by a gateway request ID.

### Entity creation and other payloads

`EntityInfo` contains optional fields: tag 1 `routes` (bytes), tag 2 `type` (`Md5OrIndex`), tag 3 `id` (bytes), and tag 4 `info` (bytes). `create_entity` uses the class name and MessagePack initial-state dictionary to construct the local entity. `destroy_entity` uses its ID. The ordinary client registrations are `ClientAccount` and `ClientAvatar`.

`FilterMessage` contains optional bytes `rule` at tag 1, required `Md5OrIndex method` at tag 2, and optional bytes `parameters` at tag 3. Its decoded operation goes to the filter-message broker rather than selecting an entity. The detailed callbacks and remaining operation behavior belong to [gateway message flow](gateway-flow.md).

## Sending

1. Python supplies an operation and arguments to native `dispatch_rpc`. For an entity call, `AsioServerProxy` first encodes the target, method selector and MessagePack arguments.
2. The native service descriptor selects the operation ID and constructs its Protobuf body.
3. The writer prefixes the body with the two-byte operation ID and four-byte length.
4. Active zlib state compresses the framed bytes; active RC4 state encrypts the result. During setup, the phase tables determine which transforms apply.
5. The resulting bytes enter TCP. TCP segmentation and retransmission do not change the application stream or repeat the transforms.

There is no extra gateway checksum, request ID or transform-selector field in the documented frame header. Any such semantics inside an individual Protobuf payload belong to that operation's schema.

## Evidence and scope

Native gateway writer/parser analysis established the frame layout and Protobuf dispatch. The shared cipher/compressor code establishes RC4 and continuous zlib behavior. A saved TCP recording validated **1,043 post-handshake messages** across both directions, plus the clear handshake, with complete frame consumption and schema checks. Its reconstructed directions had no sequence holes or conflicting overlaps.

Gateway KCP is a selectable script path, but its transport assembly has not been established by this TCP validation. The MH direct-link packet layout is not automatically a gateway KCP specification. Zstd and reconnect-specific transform behavior likewise remain separately qualified.

Supporting sources:

- [Gateway native frame and dispatch survey](../../../Shared/docs/06-gateway-messaging.md).
- [TCP capture validation and cipher-transition evidence](../../empireo-research/research/network/native_20261123/README.md).
- [Shared native cipher/compressor evidence index](../../network-research/direct-link-wire.md#native-evidence-index).
- [AsioGateClient](../../../script/mbengine/client/AsioGateClient.py), [server proxy](../../../script/mbengine/client/ServerProxy.py), and [RPC index calculation](../../../script/mbengine/common/RpcIndex.py).
- MagicHound's [gateway stream decoder](../../magicHound/src/main/java/org/magichound/input/GateTransport.java), [RC4 implementation](../../magicHound/src/main/java/org/magichound/input/Rc4.java), and [incremental frame reader](../../magicHound/src/main/java/org/magichound/gate/GateFrameReader.java). Tool heuristics and buffer limits are implementation choices, not additional protocol fields.
