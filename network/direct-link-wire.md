# Direct-link wire protocol

A direct link carries RPC calls between the client and a bound server entity. Its application messages are **length-prefixed MessagePack**. On the validated reliable path, those messages pass through continuous zlib compression and RC4 encryption before transport.

This reference describes the **MH KCP transport over UDP**, including its XOR forward error correction (FEC), and the application framing above it. This is the direct transport observed in MMO Scene recordings. The [direct-link system](direct-link.md) describes the actors, connection lifecycle and entity binding;

The reliable MH KCP/XOR/zlib/RC4 path is supported by native analysis and decrypted recordings. Unreliable delivery is described from native code. Direct TCP, legacy KCP, OpenFEC repair and optional Zstd have not received equivalent capture validation. The layouts below are specific to the studied client implementation, including its extensions to KCP.

## Layers and boundaries

```text
Receiving reliable traffic

UDP datagram
  → MH control/data classification
  → optional FEC reconstruction
  → KCP segment parsing
  → duplicate removal, sequence ordering and fragment joining
  → RC4 decryption, when enabled
  → zlib decompression, when enabled
  → length-frame parsing
  → MessagePack RPC decoding
  → service or bound-entity method dispatch
```

Connection-control packets and KCP acknowledgments stop at the transport layer. They do not become RPCs. Unreliable KCP data follows a separate path described below.

The boundaries at these layers are independent:

- A UDP datagram can contain a bundle of several KCP segments.
- FEC can distribute one segment bundle across several datagrams.
- KCP can split one reliable delivery into several segments.
- The application parser identifies RPC boundaries from length prefixes after decryption and decompression.

Offsets in the following tables are relative to the start of the structure being described. Sizes are in bytes. **LE** means little-endian; **BE** means big-endian.

## Connection context

Each newly established transport channel has its own connection context. Reconnecting to the same address does not continue the old channel's byte-processing state.

| Context                                         | Purpose                                                                                                           |
| ----------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| Local/remote endpoints and connection lifetime  | Identify the transport association; an address and port can be reused.                                            |
| MH magic and mask                               | Distinguish connection-control packets from data.                                                                 |
| Negotiated FEC options                          | Select the codec, source/repair counts and symbol-size table.                                                     |
| FEC groups, separately in each direction        | Collect source and repair symbols until a bundle can be reconstructed.                                            |
| KCP state, separately in each direction         | Track sequence numbers, acknowledgments, retransmissions and fragments.                                           |
| Server seed and handshake stage                 | Associate the key exchange with this link and determine active transforms.                                        |
| Session key and two RC4 states                  | Encrypt and decrypt independent byte streams using the same key.                                                  |
| Compression state, separately in each direction | Preserve the zlib history across reliable messages.                                                               |
| Frame-parser state                              | Retain incomplete length prefixes and message bodies. Unreliable delivery has a separate parser.                  |
| Entity binding and RPC state                    | Identify the server entity and local avatar, instance and channel; track pending replies and entity-call indices. |

Reliable data is deduplicated and ordered before it reaches RC4 or zlib. A retransmission therefore does not consume the cipher stream or compression history a second time. A missing reliable segment prevents subsequent bytes from being processed correctly until the gap is recovered.

## MH datagrams

### Packet classification

The first four bytes contain an LE tag. The native setter `set_kcp_sync_magic_mh` derives the matching values from runtime parameters:

```text
control_magic = supplied_magic | 0x80000001
data_magic    = control_magic & 0xfffffffe
mask          = supplied_mask | 1

control packet: (tag & mask) == (control_magic & mask)
data packet:    bit 0 clear and (tag & mask) == (data_magic & mask)
```

The complete tag is not a stable connection ID: bits outside the matching mask can vary within a connection. In the examined recordings, the low seven bits are `0x5d` for control and `0x5c` for data. These observed values are not a replacement for the runtime magic/mask definition.

### Connection-control prefix

| Offset | Size     | Meaning                     |
| ------ | -------- | --------------------------- |
| 0      | 4        | MH tag, LE                  |
| 4      | 1        | Protocol/version selector   |
| 5      | 1        | Setup phase                 |
| 6      | variable | Phase-specific control body |

Recorded setup includes discovery selector `0x7f`, version `0`, and phases `1` through `4`. The discovery/negotiation packets are 30 bytes; later control replies also include 48-byte packets. These sizes describe observed forms, not a complete control-packet catalog.

The **phase-2 setup response** carries an LE options word at offsets 6–9. Discovery and phase-1/3 echoes in the recordings contain the same options. Phase 4 has a different control body; its bytes at offset 6 are not a new FEC-options word.

| Options bits | Meaning                                                  |
| ------------ | -------------------------------------------------------- |
| 0            | Duplicate-ACK option                                     |
| 1            | FEC options present/enabled in this setup branch         |
| 8–11         | Codec: `8` selects XOR; `2` and `3` select OpenFEC paths |
| 12–16        | Source-symbol count, `k`                                 |
| 17–21        | Repair-symbol count, `r`                                 |
| 22–24        | Symbol-size table grade                                  |
| 25–28        | Codec level/parameter                                    |

Other bits remain unassigned in this reference. For example, `0x06c22803` selects XOR with `k=2`, `r=1`, grade 3 and level 3. The values belong to negotiation rather than the fixed packet layout. Full control-cookie and keepalive semantics remain outside the established specification.

### Data packets and FEC

Without an FEC envelope, a data datagram is a KCP segment bundle. Its initial tag occupies the first segment's first word; it is not an extra four-byte prefix to remove before segment parsing.

When FEC is enabled, bit 7 of byte 4 distinguishes an FEC envelope from an ordinary KCP command. The FEC envelope is:

| Offset | Size      | Meaning                                                                         |
| ------ | --------- | ------------------------------------------------------------------------------- |
| 0      | 4         | MH tag, LE                                                                      |
| 4      | 2         | BE word: high bit is the FEC marker; low 15 bits are original bundle length `L` |
| 6      | 4         | Packed group/symbol information, LE                                             |
| 10     | remainder | One symbol, including any trailing zero padding                                 |

The packed information word contains:

```text
group_id   = word & 0xffff
symbol_id  = (word >> 16) & 0x3f
size_index = (word >> 22) & 7
```

Bits 25–31 were zero in the recordings; their meaning is not established. Group IDs are 16-bit values scoped to a connection lifetime and direction. They can wrap and be reused.

The negotiated grade and the packet's size index select the symbol size:

| Grade | Symbol sizes at indices 0 onward       |
| ----- | -------------------------------------- |
| 0     | 984                                    |
| 1     | 984, 248                               |
| 2     | 984, 616, 248                          |
| 3     | 984, 736, 488, 248                     |
| 4     | 984, 800, 616, 432, 248                |
| 5     | 984, 832, 688, 536, 392, 248           |
| 6     | 984, 856, 736, 616, 496, 368, 248      |
| 7     | 984, 872, 768, 664, 560, 456, 352, 248 |

Unused table entries are zero. A valid group has `0 < L <= k × symbol_size`; its symbol IDs are in `0..k+r-1`. Its symbols share consistent length and group metadata.

For the validated XOR mode with one repair symbol, IDs `0..k-1` identify source symbols and ID `k` identifies repair. The repair symbol is the bytewise XOR of the equally sized, zero-padded source symbols. It can recover one missing source symbol by XORing repair with all remaining sources.

The reconstructed bundle is the source symbols concatenated in ID order, truncated to `L` bytes. It contains KCP segments, including their headers. FEC therefore reconstructs transport bytes before reliable ordering, decryption or decompression. OpenFEC modes use different repair algorithms; the XOR rule does not apply to them.

## KCP segments and delivery

### Segment header

A bundle contains consecutive segments with this 24-byte header. All multibyte fields are LE.

| Offset | Size     | Meaning                                        |
| ------ | -------- | ---------------------------------------------- |
| 0      | 4        | MH tag / command-dependent transport metadata  |
| 4      | 1        | Command                                        |
| 5      | 1        | `frg`: reliable fragment countdown             |
| 6      | 2        | Advertised receive window                      |
| 8      | 4        | Timestamp                                      |
| 12     | 4        | `sn`: sequence or acknowledgment number        |
| 16     | 4        | `una`: next expected reliable sequence number  |
| 20     | 4        | Payload byte length, except for command `0x56` |
| 24     | variable | Payload, when present                          |

### Commands

| Command | Role                            | Interpretation                                                                               |
| ------- | ------------------------------- | -------------------------------------------------------------------------------------------- |
| `0x51`  | Reliable data                   | Payload enters the reliable sequence and fragmentation queue.                                |
| `0x52`  | Individual acknowledgment       | Transport acknowledgment; no application data.                                               |
| `0x53`  | Window probe                    | Transport control; no application data.                                                      |
| `0x54`  | Window report                   | Transport control; no application data.                                                      |
| `0x55`  | Batched acknowledgment          | Payload is a sequence of LE `uint32` acknowledgment numbers. Field 20 gives its byte length. |
| `0x56`  | Compact/extended acknowledgment | Exactly 24 bytes. Field 20 can hold an additional acknowledgment number.                     |
| `0x57`  | Unreliable data                 | Payload enters a separate delivery queue.                                                    |

For commands other than `0x56`, the native parser advances by `24 + field20` bytes. For `0x56`, it advances by exactly 24 bytes. Treating field 20 as a length for that command loses alignment with the following segment. Its acknowledgment handling also uses `sn` and, in an older-version branch, the first word.

### Reliable reassembly

Each direction has its own 32-bit sequence space, starting at zero for a new connection. The receive queue removes duplicates and retains out-of-order segments until a contiguous range is available. Retransmissions can change timestamps, acknowledgment state and window fields without changing their application payload.

The first fragment's `frg=N` denotes a delivery split into `N+1` segments. Their countdown ends at zero. Joining their payloads in sequence order produces one reliable delivery. Missing fragments prevent completion. Sequence comparisons account for 32-bit wraparound.

Only completed, ordered deliveries reach the reliable transformation pipeline. Transport acknowledgments and FEC repair bytes never enter that stream.

### Unreliable delivery

Command `0x57` bypasses reliable ordering and uses a separate receive queue. In the traced implementation, its payload goes directly to a separate length-frame parser, which resets after the delivery. **Unreliable payloads bypass both RC4 and zlib**, even when those transforms are active for the reliable stream.

The corresponding sender writes plain length-prefixed message bytes. Unreliable traffic does not advance reliable sequence, cipher or compression state. This behavior is established by native code; no unreliable gameplay sample was used for validation.

## Reliable encryption and compression

### Session key

`DirectProxy._init_key(server_seed)` generates 32 random bytes and uses their SHA-1 digest as the **20-byte session key**. A Protobuf `SessionKey` holds the key, the server seed and random padding. The client protects that submission with RSA-OAEP and sends it in `check_seed`.

The seed is a challenge echoed inside the protected submission. It does not derive the session key. Each newly keyed link/channel has its own key, separate from the gateway key. RSA-OAEP protects the key submission; RC4 handles the subsequent reliable stream.

### Cipher and compressor state

The native connection creates two independent RC4 states from the exact session-key bytes, one for each direction. It uses standard RC4 key scheduling and byte generation, with no IV, nonce, further key derivation or initial keystream discard. Each state continues across reliable deliveries and application frames.

Compression likewise retains a continuous zlib stream in each direction. The inflater uses window bits 15; the writer uses `Z_SYNC_FLUSH` while retaining compression history. A datagram or RPC boundary does not restart either transform.

```text
Sending:   length prefix + MessagePack → zlib → RC4 → KCP → optional FEC → UDP
Receiving: UDP → optional FEC → KCP → RC4 → zlib → length prefix + MessagePack
```

Transforms include the application length prefix. UDP, FEC and KCP headers remain outside them. There is no per-RPC flag selecting encryption or compression: the connection's handshake state determines whether each transform is active.

### Activation sequence

| Message                                               | Compression state                      | Encryption state                         |
| ----------------------------------------------------- | -------------------------------------- | ---------------------------------------- |
| Client → server: `request_seed`                       | Off                                    | Off                                      |
| Server → client: seed reply                           | Off                                    | Off                                      |
| Client → server: `check_seed`                         | Starts client zlib stream              | Off                                      |
| Server → client: `check_seed` reply                   | Starts server zlib stream              | Starts server-direction RC4 at byte zero |
| Client → server: `bind_entity`                        | Continues client zlib stream           | Starts client-direction RC4 at byte zero |
| Subsequent reliable messages, including binding reply | Continue the corresponding zlib stream | Continue the corresponding RC4 stream    |

After receiving the seed, the client enables compression and calls `delay_enable_encrypt(key)` before sending `check_seed`. That API stores a pending key. The native writer constructs and transforms the submission buffer with the current state, then installs the pending key. Consequently, `check_seed` is zlib-compressed but not RC4-encrypted; the following reliable traffic is encrypted.

The client-direction decompressor consumes the clear compressed `check_seed` before the decrypted continuation. Starting a fresh inflater at `bind_entity` discards required stream history. Activation boundaries follow the handshake, not fixed byte offsets.

The scripts also expose a version-dependent Zstd option. Its negotiation and byte stream are not specified by this validated zlib path.

## Application frames

After the active reliable transforms, or directly on the unreliable branch, the frame is:

| Offset | Size | Meaning                                 |
| ------ | ---- | --------------------------------------- |
| 0      | 4    | Unsigned LE MessagePack body length `L` |
| 4      | `L`  | Exactly one MessagePack RPC envelope    |

The complete frame occupies `4+L` bytes. The length excludes its own four-byte prefix. There is **no gateway operation ID or outer gateway Protobuf payload** in this frame.

The native parser retains incomplete prefixes and bodies and can extract consecutive frames from supplied bytes. It rejects zero lengths and lengths exceeding its configured receive limit. The native limit's configured value has not been established.

## RPC envelopes and dispatch

### Service requests and replies

A MessagePack request is an array:

```text
[1, service_id_type, service_id, method_name_type, method_name, args]
```

A request expecting a reply appends `request_id` as a seventh item. A reply is:

```text
[2, request_id, [error, result]]
```

The leading `1` or `2` identifies a request or reply. The service and method selector fields route requests; the reply ID resolves a pending request. Handshake requests name service methods such as `request_seed`, `check_seed` and `bind_entity`. Replies do not themselves invoke `ClientAvatar` methods.

MessagePack values retain their encoded types. In particular, binary values and extension values are not necessarily strings; the recorded instance identifier uses extension type 42.

### Bound-entity calls

The ordinary outgoing entity-call envelope is:

```text
[1, 0, "", 0, "", [entity_method_name, parameters, message_index]]
```

An empty service-method selector selects the default `entity_message` handler. The method to invoke is inside `args`. The connection's existing binding identifies the entity, so each call does not repeat the entity ID. `message_index` provides entity-call sequencing; it is not a gameplay operation ID. Incoming calls can also contain channel and server-time metadata.

For example, an outgoing MMO call names `send_to_space_directly` as the entity method and carries a scene operation in `parameters`. An incoming `send_to_space_scene_directly` call carries an instance and a batch of scene operations. Those nested operations belong to the MMO protocol, not to KCP or the direct RPC envelope.

### Delivery to Python

1. The native connection delivers the complete MessagePack body, with its length prefix and transport layers removed.
2. `IpPortConnection.handle_message()` decodes the envelope and distinguishes requests from replies. `SimpleIpPortRpcProcessor` supplies the MessagePack codec.
3. `DirectEntityRpcProcessor.handle_rpc()` selects the requested service method or the default `entity_message` handler.
4. `DirectEntityServiceForClientGroup.entity_message()` obtains the bound `connection.entity`, resolves its method name and invokes it with the parameters. RPC decorators supply the declared method arguments where applicable.

For the client entity, this invocation reaches `ClientAvatar`. The direct-link delivery layer ends there. Further unpacking and dispatch inside the avatar method belongs to the consuming gameplay system, just as it does when that method is reached through the gateway.

Ordinary calls made by `DirectProxy.call_server_method_direct()` do not request an RPC reply. A later gameplay callback is a separate incoming call.

## Evidence and scope

The native analysis used `launcher.exe` with SHA-256 `831b6965ff794754192833e2c39827aaa69585455caf997f4f5bfe9aeefd3d49`. Five recorded MMO links validated transport reconstruction and readable setup. Two additional links with recorded keys validated the complete reliable path: **134 RPCs, including 128 encrypted RPCs**, with successful binding and bidirectional scene traffic.

The shared frame/transform components are also used by the native TCP direct connection. That does not establish TCP capture reassembly or its exact observed transition boundaries. OpenFEC repair, Zstd, legacy KCP and unreliable gameplay remain separately qualified above.

Supporting sources:

- [Native trace, function index and transport validation](../../network-research/direct-link-wire.md).
- [Keyed capture validation and reproduction](../../network-research/recordings/2026-12-03-keyed/README.md).
- [DirectProxy: key exchange, binding and outgoing entity calls](../../../script/mbengine/simplerpc/DirectProxy.py).
- [Native connection selection](../../../script/mbengine/simplerpc/SimpleIpPortConnection.py).
- [MessagePack codec](../../../script/mbengine/simplerpc/SimpleIpPortRpcProcessor.py), [RPC envelope handling](../../../script/mbengine/simplerpc/IpPortRpcProcessor.py), and [entity dispatch](../../../script/mbengine/simplerpc/defaultservice/DirectEntityService.py).
