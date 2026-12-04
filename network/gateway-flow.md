# Gateway message flow

`asiocore` handles the Windows client's main gateway stream. `AsioGateClient` connects that native channel to the Python entities. The connection flow establishes the state used by both message directions below.

The companion [gateway wire protocol](gateway-wire.md) specifies TCP reconstruction, transform boundaries, byte layouts and operation tables independently of this lifecycle walkthrough.

## Connection flow

### 1. Open the transport

1. `LoginManager._connect_server()` builds an `AsioGateClient` for the selected gateway IP and port, registers listeners, and calls `start_game(CONNECT_TIMEOUT)`. The transport timeout is five seconds. TCP is the default. `LoginManager._get_con_type()` can select KCP on early attempts if `Globals.use_kcp` is enabled. [Login manager](../../script/manager/LoginManager.py#L102) · [Timeout](../../script/manager/LoginManager.py#L21) · [Transport selection](../../script/manager/LoginManager.py#L372)
2. `AsioGateClient.start_game()` sets the status to connecting, clears the receive count, and opens the native transport through `ChannelClient2.connect()`. `ChannelClient2.handle_new_connection()` attaches the gateway RPC handler to the open channel and reports success to `AsioGateClient.channel_cb()`. This is the transport-open event. Gateway acceptance comes in step 4. [Start game](../../script/mbengine/client/AsioGateClient.py#L124) · [Channel wrapper](../../script/mbengine/mobilerpc/ChannelClient2.py#L58)

### 2. Exchange the encryption key

1. **Client → gateway.** The bundled configuration enables encryption. When the transport opens, `AsioGateClient.channel_cb()` calls `_session_seed_request()`, which calls `dispatch_rpc('send_seed_request')`. This sends the empty `seed_request` operation (0) in a plaintext gateway frame. [Client configuration](../../script/comm/const.py#L71) · [Transport callback](../../script/mbengine/client/AsioGateClient.py#L194) · [Seed request](../../script/mbengine/client/AsioGateClient.py#L239)
2. **Gateway → client.** The gateway sends `seed_reply` (0) with a `SessionSeed` body. `AsioGateClient.seed_reply(seed)` saves the gateway challenge in `self.sessionseed` and calls `_send_session_key()`. The server's validation of the returned challenge remains unverified. [Seed reply](../../script/mbengine/client/AsioGateClient.py#L243) · [Seed schema](../../script/mbengine/common/proto_python/client_gate_pb2.py#L18)
3. **Client → gateway.** `_send_session_key()` generates 32 random bytes locally and takes their SHA-1 digest as the 20-byte session key. It puts that key, the gateway challenge, and random padding in a Protobuf `SessionKey`. It gives the native channel the key with `delay_enable_encrypt(key)`, then calls `dispatch_rpc('send_session_key', wrapped_key_message)`. The `session_key` operation (1) carries the RSA-OAEP-wrapped `SessionKey` in `EncryptString.encryptstr`. In the saved TCP logins, the outer frame was still plaintext. RSA-OAEP protected the key and challenge inside it. [Key and send order](../../script/mbengine/client/AsioGateClient.py#L249) · [RSA-OAEP](../../script/mbengine/common/SessionEncrypter.py#L23) · [Key-exchange fields](../../script/mbengine/common/proto_python/client_gate_pb2.py#L16) · [Captured stream transitions](../empireo-research/research/network/native_20261123/README.md#L27)
4. **Gateway → client.** The gateway sends the empty `session_key_ok` operation (1). In the captured TCP logins this was the first RC4-encrypted frame from the gateway. The native channel keeps independent RC4 state for each direction, initialized from the same session key. `AsioGateClient.session_key_ok()` calls `_on_rcp_channel_establised()`, which ordinarily chooses `_connect_server()` or `_reconnect_server()`. [Key acknowledgment](../../script/mbengine/client/AsioGateClient.py#L273) · [Next call](../../script/mbengine/client/AsioGateClient.py#L209) · [Captured stream transitions](../empireo-research/research/network/native_20261123/README.md#L27)

### 3. Request the gateway session and enable compression

1. **New connection.** `AsioGateClient._connect_server()` calls `delay_enable_compress()` when `zipped_enable` is set, as it is in the bundled configuration. It then calls `dispatch_rpc('send_connect_server', NEW_CONNECTION, account, '', '')` on the standard path. The native code sends the `connect_server` operation (2) before applying compression to subsequent outgoing frames. [New connection request](../../script/mbengine/client/AsioGateClient.py#L324) · [Client configuration](../../script/comm/const.py#L71)
2. **Reconnect.** `AsioGateClient._reconnect_server()` passes `RE_CONNECTION`, the account, the existing entity ID, and MessagePack-encoded resume data to `send_connect_server`. It then calls `enable_compressor(True)` on the standard path when compression is enabled. The resume data wraps `bin_authmsg` and the battle-link recovery flag `kcp_no_rec`. [Reconnect request](../../script/mbengine/client/AsioGateClient.py#L353)
3. **Codec selection and switch point.** The standard TCP login captures show continuous zlib after the first encrypted frame in each direction. The boundary frames are `connect_server` from the client and `session_key_ok` from the gateway. Both are encrypted and uncompressed. The scripts also have a Zstd branch that passes an extra `True` to `send_connect_server` and selects Zstd in the native compressor calls. It requires a compatible native ASIO version and `ZSTD_ENABLE`, which is false in the restored configuration. The client code has no separate compression request or acknowledgment. The captured transition establishes the standard new-connection TCP behavior. [Compression branches](../../script/mbengine/client/AsioGateClient.py#L337) · [Zstd setting](../../script/comm/const.py#L25367) · [Observed switch point](../empireo-research/research/network/native_20261123/README.md#L27)

### 4. Accept the session and attach an entity

1. The gateway sends `connect_reply` (2). `AsioGateClient.connect_reply(typ, entityid, extramsg)` decodes any extra bytes into `auth_msg`. On `RECONNECT_SUCCEEDED`, `_deal_reconnect_reply()` gives the existing avatar a new `AsioServerProxy` and calls `on_reconnected()`. It reports a failure if the local avatar or its proxy cannot be recovered. [Reply handling](../../script/mbengine/client/AsioGateClient.py#L399)
2. `LoginManager._on_connect_reply_cb()` marks the gateway connection `ONLINE` on `CONNECTED` or `RECONNECT_SUCCEEDED`. A new session gets its entity through the separate `create_entity` operation. `AsioGateClient.create_entity()` attaches the entity's proxy before calling its initialization hooks. Account sign-in has its own RPCs. [Gateway acceptance](../../script/manager/LoginManager.py#L240) · [Entity attachment](../../script/mbengine/client/AsioGateClient.py#L439) · [Account login](account-login.md)

### 5. Exchange RPC salts

1. **Prepare the client's receive table.** At startup `GameWorld.init_entity_factory()` registers client classes and their method names, then calls `RpcIndexer.calculate_recv_rpc_salt()`. It picks a salt that gives those names distinct numeric indexes and builds `INDEX2RPC`. [Startup registration](../../script/GameWorld.py#L132) · [Name registration](../../script/mbengine/common/EntityFactory.py#L24) · [Receive salt and table](../../script/mbengine/common/RpcIndex.py#L62)
2. **Tell the gateway which indexes the client accepts.** When `AsioGateClient.create_entity()` attaches a proxy, it calls `server_proxy.call_server_method('set_send_rpc_salt', (RpcIndexer.RECV_RPC_SALT,))`. This is a normal outbound `entity_message` (3) addressed to the remote entity. The client's receive salt becomes the peer's send salt for calls back to the client. [Salt sent on entity creation](../../script/mbengine/client/AsioGateClient.py#L439) · [Normal entity send](../../script/mbengine/client/ServerProxy.py#L23)
3. **Learn the send salt for the other direction.** The gateway can call the client's `ClientEntity.set_send_rpc_salt(salt)` through an inbound `entity_message` (5). It sets `RpcIndexer.SEND_RPC_SALT`. `RpcIndexer.try_encode()` uses that salt for outbound method indexes and sends literal method names until a salt is available. The salts select method identifiers. RC4 uses the session key from step 2. `AsioGateClient.reset_rpc_salt()` returns immediately in the restored scripts, so opening or resuming a channel does not by itself rebuild the RPC tables. [Inbound salt handler](../../script/mbengine/client/ClientEntity.py#L44) · [Send encoding](../../script/mbengine/common/RpcIndex.py#L93) · [Reset hook](../../script/mbengine/client/AsioGateClient.py#L572)

### 6. Keep the connection alive and resume after a drop

1. `ClientRole._on_connected()` starts `KeepAliveProxy` for the active account or avatar. It sends `keep_alive` every five seconds. `keep_alive_ack()` clears its timeout counter, and four checks with a reply still pending trigger `keep_alive_failed()`, which ordinarily disconnects the gateway. The avatar also has a separate `new_keep_alive` path for recording liveness observations. [Role heartbeat](../../script/entities/ClientRole.py#L60) · [Timeout logic](../../script/mbengine/common/KeepAliveProxy.py#L25) · [Disconnect handler](../../script/entities/ClientRole.py#L101) · [Avatar liveness check](../../script/entities/ClientAvatar.py#L2816)
2. On a drop, `AsioGateClient.on_channel_disconnected()` clears the channel's entity-ID alias maps and notifies listeners. During play, `LoginManager` can start a new transport with `AsioGateClient.resume_game()`. It repeats the configured key exchange, sends the reconnect request, and restores the existing avatar and heartbeat on success. [Disconnect cleanup](../../script/mbengine/client/AsioGateClient.py#L278) · [Reconnect trigger](../../script/entities/ClientAvatar.py#L1605) · [Login manager reconnect](../../script/manager/LoginManager.py#L137) · [Resume entry point](../../script/mbengine/client/AsioGateClient.py#L134) · [Heartbeat restart](../../script/entities/ClientRole.py#L37)

### Gate connection context

| Component | State and owner |
| --- | --- |
| Endpoint and transport | Gateway address, port, and transport type (`_host`, `_port`, `_con_type`), plus `AsioGateClient.client` and its native socket. `LoginManager` tracks the overall connection state and retries. [Gateway client state](../../script/mbengine/client/AsioGateClient.py#L36) · [Connection management](../../script/manager/LoginManager.py#L102) |
| Connection phase and resume data | `AsioGateClient.status`, `in_reconnect_status`, and the last gateway result in `con_type`. `reconnect_data` holds the entity ID and encoded auth data for a resume. `auth_msg` holds decoded extra data from the gateway reply. [Resume fields](../../script/mbengine/client/AsioGateClient.py#L134) · [Gateway reply](../../script/mbengine/client/AsioGateClient.py#L399) |
| Encryption | Python holds the `enforce_encryption` and `encrypted` flags, the gateway challenge in `sessionseed`, and the configured RSA public-key wrapper. The native channel holds the session cipher state, with separate running RC4 states for send and receive in the verified TCP sessions. [Key setup](../../script/mbengine/client/AsioGateClient.py#L239) · [Captured cipher state](../empireo-research/research/network/native_20261123/README.md#L27) |
| Compression | `zipped_enable` is the client configuration and `compressor` records that Python requested activation. The native channel holds the actual compressor and decompressor state, including the codec and stream position. [Compression switches](../../script/mbengine/client/AsioGateClient.py#L324) · [Captured compression state](../empireo-research/research/network/native_20261123/README.md#L27) |
| Frame and payload codecs | Native Protobuf service tables for the two directions and an incremental frame parser. Python uses `Globals.protoencoder` with MessagePack for embedded payloads such as entity state and arguments. [Service tables](../../script/mbengine/common/proto_python/client_gate_pb2.py#L36) · [Incremental framing](../../Shared/docs/06-gateway-messaging.md#L5) · [MessagePack setting](../../script/comm/const.py#L69) |
| Method indexes | Shared Python `RpcIndexer` state holds the receive salt and receive-name table, and the peer-provided send salt and send cache. Filter events have their own `Md5OrIndexDecoder` and subscriber registry. [RPC index state](../../script/mbengine/common/RpcIndex.py#L10) · [Filter registry](../../script/mbengine/common/FilterMessageBroker.py#L5) |
| Entity routing | `entity_id_int` and `int_entity_id` map full IDs and short aliases for this channel. `EntityManager` holds the actual client entities. Each entity's `AsioServerProxy` points back to the gateway. [ID maps](../../script/mbengine/client/AsioGateClient.py#L89) · [Entity registration](../../script/mbengine/client/ClientEntity.py#L12) · [Proxy attachment](../../script/mbengine/client/AsioGateClient.py#L439) |
| Receive count and liveness | `received_seq` counts entity creation, destruction, and reliable incoming entity calls. The active role's `KeepAliveProxy` holds the heartbeat timer and timeout counter. [Receive counter](../../script/mbengine/client/AsioGateClient.py#L235) · [Entity receive paths](../../script/mbengine/client/AsioGateClient.py#L439) · [Heartbeat state](../../script/mbengine/common/KeepAliveProxy.py#L16) |

## Gateway → client

### 1. Core – Packet assembly

TCP delivers an ordered byte stream. A read can end in the middle of a message or contain several messages. The native gateway reads the available bytes, applies the connection's current receive transforms, and accumulates the resulting plaintext until the length prefix and the full frame are available. [Native receive and incremental framing](../../Shared/docs/06-gateway-messaging.md#L5)

### 2. Core – Decrypt

Once encryption is active, the native core decrypts each batch of incoming bytes using the channel's current RC4 receive state. That state continues across reads and frames. See [key exchange](#2-exchange-the-encryption-key) for how the channel gets the key.

### 3. Core – Decompress

Once compression is active, the native core feeds the decrypted bytes into the zlib decompressor and gives its output to the frame parser. The connection phase controls both transforms. See [compression setup](#3-request-the-gateway-session-and-enable-compression) for the switch point.

### 4. Message frame – Length, operation ID, body

| Byte offsets | Type | Contents |
| --- | --- | --- |
| `0–3` | Unsigned 32-bit little-endian | Length `L` of the operation ID and body together. |
| `4–5` | Unsigned 16-bit little-endian | Gateway operation ID, interpreted using the table for this direction. |
| `6` onward | `L − 2` bytes | Serialized Protobuf body for this operation. An empty body gives `L = 2`. |

The whole frame is `4 + L` bytes. The header carries length and operation only. The next frame starts at that offset in the decoded stream. For example, a header of `07 00 00 00 05 00` declares operation 5 and five Protobuf body bytes. [Native frame layout](../../Shared/docs/06-gateway-messaging.md#L5) · [Captured framing](../empireo-research/research/network/native_20261123/README.md#L30)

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

- **`seed_reply` (0)** passes the signed 64-bit `SessionSeed.seed` to `AsioGateClient.seed_reply()`. **`session_key_ok` (1)** has an empty `Void` body and calls `AsioGateClient.session_key_ok()`. [Handshake schema](../../script/mbengine/common/proto_python/client_gate_pb2.py#L18) · [Key exchange](#2-exchange-the-encryption-key)
- **`connect_reply` (2)** parses `ConnectServerReply`. Its result code, entity ID, and optional MessagePack extra data go to `AsioGateClient.connect_reply(typ, entityid, extramsg)`. [Reply schema](../../script/mbengine/common/proto_python/common_pb2.py#L60) · [Gateway acceptance](#4-accept-the-session-and-attach-an-entity)
- **`chat_to_client` (6)** parses `OutBandInfo`. Its `message` bytes go to `AsioGateClient.chat_to_client(message)`, which logs them. The regular in-game chat callbacks use other routes, including entity and filter messages. [Out-of-band schema](../../script/mbengine/common/proto_python/common_pb2.py#L121) · [Out-of-band callback](../../script/mbengine/client/AsioGateClient.py#L435) · [Chat paths](other-messaging.md)
- The descriptors also define **`reg_md5_index` (7)** with a `Md5OrIndex` body, **`forward_aoi_info` (9)** with `ForwardAoiInfo` carrying route, entity ID, and info bytes, and **`custom_message` (10)** with `CustomMessage` carrying optional structured route data and message bytes. Their final native or application handlers remain unverified. [Operation definitions](../../script/mbengine/common/proto_python/client_gate_pb2.py#L56) · [Auxiliary payloads](../../script/mbengine/common/proto_python/common_pb2.py#L88) · [AOI payload](../../script/mbengine/common/proto_python/common_pb2.py#L140)

## Client → gateway

### 1. Python – Choose a target and operation

For gameplay calls, `chelpers.call_server_method(methodname, parameters, entityid)` converts the arguments to a tuple and calls `Globals.player1.server.call_server_method`. That is an `AsioServerProxy` attached to the current `ClientAccount` or `ClientAvatar`. The proxy uses an explicit entity ID when supplied, otherwise the owner ID. Gateway control calls originate in `AsioGateClient` and call their native send operations directly. [Call helper](../../script/comm_client/chelpers.py#L1004) · [Proxy target selection](../../script/mbengine/client/ServerProxy.py#L20) · [Direct control call](../../script/mbengine/client/AsioGateClient.py#L239)

### 2. Python – Prepare identifiers and arguments

1. `AsioServerProxy.call_server_method` converts the target ID to bytes and calls `AsioGateClient.encode_id`. A known alias produces empty full-ID bytes and a positive `localid`. Otherwise it sends the full ID with `localid = -1`.
2. `RpcIndexer.try_encode()` writes the numeric method index when a send salt is available. Otherwise it writes the literal name and `index = -1`. See [RPC salt exchange](#5-exchange-rpc-salts) for how it obtains the salt.
3. The proxy encodes the arguments with `Globals.protoencoder.encode` and invokes `AsioGateClient.dispatch_rpc('send_entity_message', entityid, raw, index, args, True, localid)`. The native `dispatch_rpc` entry point is inherited from `asiocore.rpc_handler`. [Proxy encode and send](../../script/mbengine/client/ServerProxy.py#L23) · [Alias encoding](../../script/mbengine/client/AsioGateClient.py#L104) · [Send salt callback](../../script/mbengine/client/ClientEntity.py#L44) · [Method encoding](../../script/mbengine/common/RpcIndex.py#L104) · [MessagePack encoding](../../script/mbengine/common/ProtoEncoder.py#L91)

### 3. Core – Map the send operation to its ID and Protobuf body

The native send entry point selects the **`IGateService`** operation for this direction. It arranges the supplied fields into that operation's Protobuf body. [Service descriptors](../../script/mbengine/common/proto_python/client_gate_pb2.py#L36) · [Native writer](../../Shared/docs/06-gateway-messaging.md#L15)

- **`send_entity_message` → `entity_message` (3).** The body is `EntityMessage`. It carries the encoded target, nested method selector, MessagePack parameter bytes, and the proxy's `reliable = True`. For character selection, `ClientAccount._enter_game` sends `select_avatar` with one argument, the selected character ID. The envelope still targets the account entity. Another example is `get_all_card`, which sends an empty argument collection. The server can answer with a separate inbound entity call to `CardMember.send_all_card(card_infos)`. [Character selection](../../script/entities/ClientAccount.py#L401) · [Card request](../../script/entities/ClientAvatar.py#L1734) · [Inbound callback](../../script/entities/avatar_members/CardMember.py#L28)
- **`send_seed_request` → `seed_request` (0).** `AsioGateClient._session_seed_request` sends an empty `Void` body. **`send_session_key` → `session_key` (1)** uses `EncryptString`, whose `encryptstr` field holds the RSA-OAEP-wrapped serialized `SessionKey`. [Control sends](../../script/mbengine/client/AsioGateClient.py#L239) · [Key-exchange schema](../../script/mbengine/common/proto_python/client_gate_pb2.py#L16)
- **`send_connect_server` → `connect_server` (2).** Its `ConnectServerRequest` schema includes `type`, `deviceid`, `entityid`, and `authmsg`, alongside optional `routes`. The [session request](#3-request-the-gateway-session-and-enable-compression) shows the Python arguments for new and resumed connections. [Request schema](../../script/mbengine/common/proto_python/common_pb2.py#L53)
- The descriptor also declares **`soul_message` (4)** with an `EntityMessage` body, **`reg_md5_index` (5)** with `Md5OrIndex`, **`service_message` (6)** with an embedded entity message and service selector, **`forward_aoi_pos_info` (7)** with `ForwardAoiInfo`, and **`custom_message` (8)** with `CustomMessage`. These are available schema entries. The normal client call sites for these operations remain unverified. [Additional service operations](../../script/mbengine/common/proto_python/client_gate_pb2.py#L41) · [Service payload](../../script/mbengine/common/proto_python/common_pb2.py#L100)

### 4. Core – Write the frame

The native writer serializes the Protobuf body, puts the 2-byte operation ID before it, and writes the 4-byte length equal to the combined size of the ID and the body. The offsets match the receive frame. [Native writer and frame layout](../../Shared/docs/06-gateway-messaging.md#L5)

### 5. Core – Compress

After [compression is enabled](#3-request-the-gateway-session-and-enable-compression), the native writer feeds the framed bytes into the continuous outgoing zlib stream.

### 6. Core – Encrypt and send

When encryption is active, the native core applies the outgoing RC4 stream to the bytes from the preceding stage and writes them to TCP. The channel retains the outgoing cipher state across writes. [Verified stream behavior](../empireo-research/research/network/native_20261123/README.md#L27)
