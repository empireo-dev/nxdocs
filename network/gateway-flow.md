# Gateway message flow

This is the Windows client's main gateway flow. `asiocore` owns the TCP stream, its encryption and compression state, and the outer Protobuf RPC framing. `AsioGateClient` bridges that native channel to the Python entities. The stream transitions below were verified in saved TCP sessions. See [Gateway connection](gateway-connection.md) for how the client opens and resumes the connection.

## Gateway → client

### 1. Core – Packet assembly

TCP delivers an ordered byte stream. A read can end in the middle of a message or contain several messages. The native gateway reads the available bytes, applies the connection's current receive transforms, and accumulates the resulting plaintext until the length prefix and the full frame are available. [Native receive and incremental framing](../../Shared/docs/06-gateway-messaging.md#L5)

### 2. Core – Decrypt

The connection begins with plaintext outer frames. When `AsioGateClient.seed_reply(seed)` receives the server challenge, `_send_session_key()` generates 32 bytes of client randomness and uses their SHA-1 digest as the 20-byte session key. It places the key, the server challenge, and random padding in a Protobuf `SessionKey` message and wraps that message with RSA-OAEP using the configured public key. `delay_enable_encrypt(key)` hands the session key to the native channel. [Key generation and native handoff](../../script/mbengine/client/AsioGateClient.py#L239) · [RSA-OAEP wrapper](../../script/mbengine/common/SessionEncrypter.py#L23)

The captured channel then used **RC4**, with separate running cipher state for receive and send, initialized from the same key. The native receive side continues that state across reads and frames. The first encrypted server-to-client frame was `session_key_ok`. [Verified stream transitions](../empireo-research/research/network/native_20261123/README.md#L27)

### 3. Core – Decompress

In the verified sessions, `session_key_ok` was still uncompressed. Subsequent decrypted bytes went through one continuous **zlib** stream for that direction. The decompressor yields plaintext bytes for the frame parser. The connection phase determines when these transforms apply. The frame has no encryption or compression flag. [Verified compression boundary](../empireo-research/research/network/native_20261123/README.md#L27)

### 4. Message frame – Length, operation ID, body

| Byte offsets | Type | Contents |
| --- | --- | --- |
| `0–3` | Unsigned 32-bit little-endian | Length `L` of the operation ID and body together. |
| `4–5` | Unsigned 16-bit little-endian | Gateway operation ID, interpreted using the table for this direction. |
| `6` onward | `L − 2` bytes | Serialized Protobuf body for this operation. An empty body gives `L = 2`. |

The whole frame is `4 + L` bytes. The next frame starts at that offset in the decoded stream. For example, a header of `07 00 00 00 05 00` declares operation 5 and five Protobuf body bytes. [Native frame layout](../../Shared/docs/06-gateway-messaging.md#L5) · [Captured framing](../empireo-research/research/network/native_20261123/README.md#L30)

### 5. Frame operation ID → `AsioGateClient` method

`AsioGateClient` is initialized as an `asiocore.rpc_handler` for the `gate_client` service. The native receiver uses the **`IGateClient`** method table. The 16-bit ID selects a service operation and its Protobuf input type. The native core parses that body and passes the operation's arguments to the matching Python callback where the client defines one. For example, ID 3 selects `EntityInfo` and calls `create_entity(raw, index, eid, info)`. ID 5 selects `EntityMessage` and calls `entity_message(reliable, eid, raw, index, parameters, localid)`. The opposite direction uses `IGateService`, so the same number can have a different meaning. [Native handler registration](../../script/mbengine/client/AsioGateClient.py#L35) · [Service definitions](../../script/mbengine/common/proto_python/client_gate_pb2.py#L36) · [Native Protobuf dispatch](../../Shared/docs/06-gateway-messaging.md#L15)

### 6.1. `create_entity` (3) – Build a client entity

1. The native core parses `EntityInfo`. Tag 1 is optional routing bytes. Tag 2, `type`, is a nested `Md5OrIndex` with `md5` bytes and an optional `sint32` index that defaults to `-1`. Tags 3 and 4 are the entity ID and the initial-state bytes.
2. `AsioGateClient.create_entity` uses `raw` from `type.md5` as the literal class name, turns the ID bytes into an `IdManager` ID, and decodes `info` into a dictionary using `Globals.protoencoder`. The restored client sets that codec to **MessagePack**.
3. `EntityFactory.create_entity` instantiates the registered class. The normal startup registers `ClientAccount` and `ClientAvatar`. Their `ClientEntity` base registers the instance by ID in `EntityManager`.
4. `AsioGateClient` attaches an `AsioServerProxy`, advertises the client's receive RPC salt through `set_send_rpc_salt`, and invokes `init_from_dict` followed by `on_become_player`. For example, `ClientAvatar.init_from_dict` uses the dictionary to populate character state. [Entity schema](../../script/mbengine/common/proto_python/common_pb2.py#L109) · [Creation callback](../../script/mbengine/client/AsioGateClient.py#L439) · [Registrations](../../script/GameWorld.py#L132) · [Instance registry](../../script/mbengine/client/ClientEntity.py#L12) · [Codec setting](../../script/comm/const.py#L69) · [Avatar initialization](../../script/entities/ClientAvatar.py#L876)

### 6.2. `entity_message` (5) – Run a method on an existing entity

1. The native core parses `EntityMessage`. The Protobuf tags are 1 `routes`, 2 `id`, 3 `method` (`Md5OrIndex`), 4 `parameters`, 5 `reliable`, and 6 `localid`. The Python callback receives the method bytes and index as separate arguments. `routes` is absent from the Python callback signature. The callback advances its receive counter when `reliable` is true.
2. `AsioGateClient.decode_id(eid, localid)` learns the short alias when the message supplies both a full ID and a positive alias. When the full ID is omitted, it uses the saved alias. `IdManager.bytes2id` normalizes the resulting ID, and `EntityManager.getentity` finds the target instance.
3. The `method.index` field selects a name through `RpcIndexer.INDEX2RPC` when the value is nonnegative. A negative value selects the literal name carried in the `method.md5` field. The client builds its receive table at startup from registered class and method names. `getattr(entity, methodname)` locates the bound handler on that instance, including a handler defined in one of `ClientAvatar`'s members.
4. `Globals.protoencoder.decode(parameters)` unpacks the inner MessagePack argument collection. `AsioGateClient.entity_message` calls the handler with that collection. A handler decorated with `@rpc_method(CLIENT_STUB, ...)` binds positional entries or named map entries and converts them according to its declared argument types. For example, `ItemMember.update_item` receives `item_id` and `count` as integers on the targeted avatar. [Entity message schema](../../script/mbengine/common/proto_python/common_pb2.py#L81) · [ID aliases](../../script/mbengine/client/AsioGateClient.py#L90) · [Dispatch](../../script/mbengine/client/AsioGateClient.py#L468) · [Method map](../../script/mbengine/common/RpcIndex.py#L62) · [Argument binding](../../script/mbengine/common/rpcdecorator.py#L90) · [Inventory example](../../script/entities/avatar_members/ItemMember.py#L79)

### 6.3. `destroy_entity` (4) – Remove a client entity

The body is also `EntityInfo`. The native callback supplies the ID to `AsioGateClient.destroy_entity(eid)`. It converts the ID, finds the instance, marks the removal as server-requested, and calls `destroy()`. The base cleanup destroys the attached server proxy and removes the entity from `EntityManager`. [Destroy callback](../../script/mbengine/client/AsioGateClient.py#L522) · [Entity cleanup](../../script/mbengine/client/ClientEntity.py#L50)

### 6.4. `dispatch_filter_message` (8) – Deliver an event to subscribers

`FilterMessage` carries routing rule bytes (tag 1), a nested method selector (tag 2), and argument bytes (tag 3). `AsioGateClient.dispatch_filter_message(md5, index, parameters)` calls `Md5OrIndexDecoder.raw_decode`, which resolves a registered digest or a positive index through its own tables. The callback decodes the parameters and calls `FilterMessageBroker.dispatch(name, args)`. The broker invokes the functions registered for that event name. For example, `ClientAvatar` registers `chat_get_msg_filter_cb`, whose subscriber receives a decoded chat dictionary. [Filter schema](../../script/mbengine/common/proto_python/common_pb2.py#L77) · [Filter callback](../../script/mbengine/client/AsioGateClient.py#L542) · [Filter name decoder](../../script/mbengine/common/Md5OrIndexCodec.py#L122) · [Broker](../../script/mbengine/common/FilterMessageBroker.py#L9) · [Chat registration](../../script/entities/ClientAvatar.py#L1731) · [Chat subscriber](../../script/entities/avatar_members/ChatMember.py#L75)

### 6.5. Connection and out-of-band messages

- **`seed_reply` (0)** parses `SessionSeed`. The signed 64-bit `seed` goes to `AsioGateClient.seed_reply`, which stores it and starts the key exchange. **`session_key_ok` (1)** uses an empty `Void` body. Its callback starts the new-connection or reconnect request. [Handshake schema](../../script/mbengine/common/proto_python/client_gate_pb2.py#L18) · [Handshake callbacks](../../script/mbengine/client/AsioGateClient.py#L239) · [Next step](../../script/mbengine/client/AsioGateClient.py#L209)
- **`connect_reply` (2)** parses `ConnectServerReply`. `AsioGateClient.connect_reply(typ, entityid, extramsg)` consumes the result code, entity ID, and any MessagePack-encoded extra data. A successful reconnect attempts to reattach the existing avatar's server proxy and invokes `on_reconnected`. Connect-reply listeners receive the final result code. [Reply schema](../../script/mbengine/common/proto_python/common_pb2.py#L60) · [Reply and reconnect handling](../../script/mbengine/client/AsioGateClient.py#L399)
- **`chat_to_client` (6)** parses `OutBandInfo`. Its `message` bytes go to `AsioGateClient.chat_to_client(message)`, which logs them. The regular in-game chat callbacks use other routes, including entity and filter messages. [Out-of-band schema](../../script/mbengine/common/proto_python/common_pb2.py#L121) · [Out-of-band callback](../../script/mbengine/client/AsioGateClient.py#L435) · [Chat paths](other-messaging.md)
- The descriptors also define **`reg_md5_index` (7)** with a `Md5OrIndex` body, **`forward_aoi_info` (9)** with `ForwardAoiInfo` carrying route, entity ID, and info bytes, and **`custom_message` (10)** with `CustomMessage` carrying optional structured route data and message bytes. Their final native or application handlers remain unverified. [Operation definitions](../../script/mbengine/common/proto_python/client_gate_pb2.py#L56) · [Auxiliary payloads](../../script/mbengine/common/proto_python/common_pb2.py#L88) · [AOI payload](../../script/mbengine/common/proto_python/common_pb2.py#L140)

## Client → gateway

### 1. Python – Choose a target and operation

For gameplay calls, `chelpers.call_server_method(methodname, parameters, entityid)` converts the arguments to a tuple and calls `Globals.player1.server.call_server_method`. That is an `AsioServerProxy` attached to the current `ClientAccount` or `ClientAvatar`. The proxy uses an explicit entity ID when supplied, otherwise the owner ID. Gateway control calls originate in `AsioGateClient` and call their native send operations directly. [Call helper](../../script/comm_client/chelpers.py#L1004) · [Proxy target selection](../../script/mbengine/client/ServerProxy.py#L20) · [Direct control call](../../script/mbengine/client/AsioGateClient.py#L239)

### 2. Python – Prepare identifiers and arguments

1. `AsioServerProxy.call_server_method` converts the target ID to bytes and calls `AsioGateClient.encode_id`. A known alias produces empty full-ID bytes and a positive `localid`. Otherwise it sends the full ID with `localid = -1`.
2. `RpcIndexer.try_encode` uses the literal method name and `index = -1` until a send salt is available. The gateway can supply that salt through the entity method `ClientEntity.set_send_rpc_salt`. Once set, `RpcIndexer` derives a numeric index from the salted method name and leaves the literal field empty. This salt is for method lookup. RC4 uses the separately established channel key.
3. The proxy encodes the arguments with `Globals.protoencoder.encode` and invokes `AsioGateClient.dispatch_rpc('send_entity_message', entityid, raw, index, args, True, localid)`. The native `dispatch_rpc` entry point is inherited from `asiocore.rpc_handler`. [Proxy encode and send](../../script/mbengine/client/ServerProxy.py#L23) · [Alias encoding](../../script/mbengine/client/AsioGateClient.py#L104) · [Send salt callback](../../script/mbengine/client/ClientEntity.py#L44) · [Method encoding](../../script/mbengine/common/RpcIndex.py#L104) · [MessagePack encoding](../../script/mbengine/common/ProtoEncoder.py#L91)

### 3. Core – Map the send operation to its ID and Protobuf body

The native send entry point selects the **`IGateService`** operation for this direction. It arranges the supplied fields into that operation's Protobuf body. [Service descriptors](../../script/mbengine/common/proto_python/client_gate_pb2.py#L36) · [Native writer](../../Shared/docs/06-gateway-messaging.md#L15)

- **`send_entity_message` → `entity_message` (3).** The body is `EntityMessage`. It carries the encoded target, nested method selector, MessagePack parameter bytes, and the proxy's `reliable = True`. For character selection, `ClientAccount._enter_game` sends `select_avatar` with one argument, the selected character ID. The envelope still targets the account entity. Another example is `get_all_card`, which sends an empty argument collection. The server can answer with a separate inbound entity call to `CardMember.send_all_card(card_infos)`. [Character selection](../../script/entities/ClientAccount.py#L401) · [Card request](../../script/entities/ClientAvatar.py#L1734) · [Inbound callback](../../script/entities/avatar_members/CardMember.py#L28)
- **`send_seed_request` → `seed_request` (0).** `AsioGateClient._session_seed_request` sends an empty `Void` body. **`send_session_key` → `session_key` (1)** uses `EncryptString`, whose `encryptstr` field holds the RSA-OAEP-wrapped serialized `SessionKey`. [Control sends](../../script/mbengine/client/AsioGateClient.py#L239) · [Key-exchange schema](../../script/mbengine/common/proto_python/client_gate_pb2.py#L16)
- **`send_connect_server` → `connect_server` (2).** `AsioGateClient._connect_server` supplies the new-connection type, an account value, and empty entity ID and auth fields. `_reconnect_server` supplies the reconnect type, the existing entity ID, and MessagePack auth data. In the bundled `ConnectServerRequest` descriptor, the relevant fields are `type`, `deviceid`, `entityid`, and `authmsg`, alongside optional `routes`. [Request schema](../../script/mbengine/common/proto_python/common_pb2.py#L53) · [New connection](../../script/mbengine/client/AsioGateClient.py#L324) · [Reconnect](../../script/mbengine/client/AsioGateClient.py#L353)
- The descriptor also declares **`soul_message` (4)** with an `EntityMessage` body, **`reg_md5_index` (5)** with `Md5OrIndex`, **`service_message` (6)** with an embedded entity message and service selector, **`forward_aoi_pos_info` (7)** with `ForwardAoiInfo`, and **`custom_message` (8)** with `CustomMessage`. These are available schema entries. The normal client call sites for these operations remain unverified. [Additional service operations](../../script/mbengine/common/proto_python/client_gate_pb2.py#L41) · [Service payload](../../script/mbengine/common/proto_python/common_pb2.py#L100)

### 4. Core – Write the frame

The native writer serializes the Protobuf body, puts the 2-byte operation ID before it, and writes the 4-byte length equal to the combined size of the ID and the body. The offsets match the receive frame. [Native writer and frame layout](../../Shared/docs/06-gateway-messaging.md#L5)

### 5. Core – Compress

Once outgoing compression is enabled, the frame bytes go into the connection's continuous zlib stream. In the captured TCP logins, `connect_server` was the first encrypted client frame and the last uncompressed client frame. `AsioGateClient._connect_server` schedules compression around that send. The reconnect path enables it after submitting its own connection request. [Client compression setup](../../script/mbengine/client/AsioGateClient.py#L324) · [Captured transition](../empireo-research/research/network/native_20261123/README.md#L27)

### 6. Core – Encrypt and send

The native core applies the outgoing RC4 stream to the bytes produced by the preceding stage and passes them to TCP. It retains the outgoing cipher state as more bytes are written. During the initial handshake the same frame layout is used while the channel changes from plaintext to encryption and then to compression plus encryption. [Verified stream transitions](../empireo-research/research/network/native_20261123/README.md#L27)
