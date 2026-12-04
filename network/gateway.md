# Gateway messaging system

This is the primary/core messaging system the game network communications rely on. It's first to be established when launching the game.

The [gateway wire protocol](gateway-wire.md) specifies TCP reconstruction, encryption, compression and framing. The [gateway message flow](gateway-flow.md) traces setup and processing through the client methods.

## Gateway - server connection point

A gateway is a server-side TCP connection point, reached at an IP address and port. It is the main service the client talks to for account login and ordinary game traffic. 

## AsioGateClient - gateway client class

`/mbengine/client/AsioGateClient.py`

`AsioGateClient` is the client-side object that represents the connection to one gateway. All game messages sent or received over that connection go through it. It runs the encryption handshake, sends the request to open or resume a session, and handles messages from the gateway. It uses `ChannelClient2` to open the underlying network connection. [Connection setup](../../script/mbengine/client/AsioGateClient.py#L124) · [Incoming game messages](../../script/mbengine/client/AsioGateClient.py#L468) · [Gateway connection](gateway-connection.md)

## asiocore - C++ backing for the gateway client

`asiocore` is the game’s native C++ networking library, built into `launcher.exe` on Windows. It uses Boost.Asio for networking and exposes native classes to Python through Boost.Python. `AsioGateClient` subclasses `asiocore.rpc_handler` and initializes it with the gateway-client service type. When the TCP or KCP connection opens, `ChannelClient2` attaches that same handler to it. [Native module import](../../script/mbengine/common/mobilecommon.py#L60) · [Base-class initialization](../../script/mbengine/client/AsioGateClient.py#L36) · [Attaching the handler](../../script/mbengine/mobilerpc/ChannelClient2.py#L76)

The gateway script uses these inherited methods to hand work to the C++ core.

| Inherited method | What the gateway client uses it for |
| --- | --- |
| `dispatch_rpc` | Submits an outgoing gateway operation, such as requesting the seed or opening a session. Entity proxies use it to send game requests on the same connection. [Handshake calls](../../script/mbengine/client/AsioGateClient.py#L239) · [Entity calls](../../script/mbengine/client/ServerProxy.py#L23) |
| `delay_enable_encrypt` | Gives the native channel the session key and schedules the switch to encrypted traffic as part of sending the key-exchange message. [Key exchange](../../script/mbengine/client/AsioGateClient.py#L249) |
| `delay_enable_compress` | Schedules compression when sending the initial `connect_server` request. [New connection](../../script/mbengine/client/AsioGateClient.py#L324) |
| `enable_compressor` | Enables compression after the script submits a reconnect request. [Reconnect request](../../script/mbengine/client/AsioGateClient.py#L353) |

On receive, the native gateway code decodes the message and calls the corresponding Python handler. For example, `AsioGateClient.create_entity` creates a local game object and its server proxy, while `AsioGateClient.entity_message` routes an incoming call to an existing object. In Ghidra, the `rpc_handler` binding is referenced at `0x1410BC63D`. [Entity creation](../../script/mbengine/client/AsioGateClient.py#L439) · [Incoming calls](../../script/mbengine/client/AsioGateClient.py#L468) · [Ghidra project](../../decomp/launcher_exe.gpr)

## AsioGateClient interface

The gateway protocol has two Protobuf services. `IGateService` describes what the client can send to the gateway. `IGateClient` describes what the gateway can send to the client. Native `asiocore` encodes outgoing messages and unpacks incoming ones before handing their fields to Python. Both services declare `Void` as the return type for every operation. Replies and updates travel as separate messages, and Python handlers can also notify local listeners. [Client-to-gateway schema](../../script/mbengine/common/proto_python/client_gate_pb2.py#L36) · [Gateway-to-client schema](../../script/mbengine/common/proto_python/client_gate_pb2.py#L48)

### Connection RPCs

| Client sends | Arguments | Gateway sends back and what Python does |
| --- | --- | --- |
| `seed_request` via `_session_seed_request()` | Empty message. | `seed_reply(seed)` stores the server's integer seed and calls `_send_session_key()`. |
| `session_key` via `_send_session_key()` | Encrypted `SessionKey` payload containing the new client-generated key, the gateway's seed, and padding. | `session_key_ok()` takes no arguments. It advances to the new-connection or reconnect request. |
| `connect_server` via `_connect_server()` or `_reconnect_server()` | Request type and an account identifier. A new connection sends empty entity ID and auth fields. A reconnect sends the existing entity ID and encoded session information. | `connect_reply(typ, entityid, extramsg)` saves the result and decodes any extra data. On reconnect success it checks and rebinds the avatar's proxy. It then calls local connect-reply listeners with the resulting status. |

[Seed and key exchange](../../script/mbengine/client/AsioGateClient.py#L239) · [Connect requests](../../script/mbengine/client/AsioGateClient.py#L324) · [Connect reply](../../script/mbengine/client/AsioGateClient.py#L399) · [Connection walkthrough](gateway-connection.md)

### Processing requests from the server

#### Creating an entity

The gateway's `create_entity` message supplies the type name, instance ID, and initial state. See [Gateway client entities](#gateway-client-entities) for type lookup and the registered classes.

#### Receiving an entity call

`entity_message(reliable, eid, raw, index, parameters, localid)` tells the client to run a method on an existing entity.

1. The handler increments its receive counter for reliable messages. It uses the full entity ID or resolves `localid`, the short integer alias for that ID, and looks up the object in `EntityManager`.
2. It resolves the method name from `RpcIndexer.INDEX2RPC` when `index` is nonnegative, or uses the supplied `raw` name. It gets the method from the object.
3. It decodes `parameters` with the client's argument codec, configured as MessagePack, and passes the decoded value to the method. For a method declared with `@rpc_method(CLIENT_STUB, ...)`, the wrapper reads a positional sequence or a named dictionary, fills defaults for missing arguments, and converts them to the declared types before calling the implementation.

The entity definitions supply the game methods and their argument contracts. For example, `send_all_card(card_infos)` accepts a dictionary and updates the avatar's card collection. The gateway handler discards the Python return value. A game handler can send an explicit follow-up through its proxy. [Incoming entity calls](../../script/mbengine/client/AsioGateClient.py#L468) · [Argument codec](../../script/comm/const.py#L69) · [Argument conversion](../../script/mbengine/common/rpcdecorator.py#L96) · [Card collection handler](../../script/entities/avatar_members/CardMember.py#L29)

#### Destroying an entity

`destroy_entity(eid)` looks up the object by ID, marks the destruction as server-requested, and calls its `destroy()` method. The base entity cleanup destroys its server proxy and removes the object from `EntityManager`. A missing entity produces a local warning, and the callback sends no direct reply. [Destroy handler](../../script/mbengine/client/AsioGateClient.py#L522) · [Entity cleanup](../../script/mbengine/client/ClientEntity.py#L50)

#### Delivering a filter message

`dispatch_filter_message(md5, index, parameters)` delivers an event by name to callbacks registered with `FilterMessageBroker`. The handler resolves the name through `Md5OrIndexDecoder`, decodes the argument bytes, and asks the broker to notify its subscribers. The broker passes the decoded value as one argument when it is truthy and calls subscribers with no arguments otherwise. For example, the avatar registers `chat_message_cb` with this broker. The callback sends no direct reply. [Filter handler](../../script/mbengine/client/AsioGateClient.py#L542) · [Broker dispatch](../../script/mbengine/common/FilterMessageBroker.py#L22) · [Avatar subscriptions](../../script/entities/ClientAvatar.py#L1731)

#### Chat and other declared operations

`chat_to_client(message)` takes the message bytes from `OutBandInfo` and logs them in this class. The schema also declares `reg_md5_index` with an identifier mapping, `forward_aoi_info` with an entity ID and area-of-interest data, and `custom_message` with optional route data and message bytes. The Python class defines no callbacks for those three operations. Their handling in this build remains unverified. [Chat handler](../../script/mbengine/client/AsioGateClient.py#L435) · [Remaining client operations](../../script/mbengine/common/proto_python/client_gate_pb2.py#L55)

### Sending requests to the server

#### Sending an entity call

Game code calls `AsioServerProxy.call_server_method(methodname, parameters, entityid)`. The proxy uses its owner's entity ID when none is supplied, converts it to bytes, and asks `AsioGateClient.encode_id` whether a connection-local alias is available. It encodes the method as a name or index and packs the argument collection with MessagePack when arguments are provided. It then calls the inherited `dispatch_rpc('send_entity_message', ...)` with the entity identifier, method identifier, encoded arguments, and `reliable=True`.

Native code sends a Protobuf `EntityMessage` to the gateway. The message identifies the target game entity and the action to perform. For example, the account proxy sends `select_avatar` with a character ID, and the avatar sends `get_all_card` without arguments. The server can answer a game call with its own entity message, such as `send_all_card`, or a lifecycle message, such as `create_entity`. Each game method defines its own response behavior. [Outgoing proxy](../../script/mbengine/client/ServerProxy.py#L23) · [Entity alias encoding](../../script/mbengine/client/AsioGateClient.py#L104) · [EntityMessage schema](../../script/mbengine/common/proto_python/common_pb2.py#L81) · [Character selection](../../script/entities/ClientAccount.py#L401) · [Card request](../../script/entities/ClientAvatar.py#L1734)

#### Other declared server operations

The `IGateService` schema also declares these operations. Their inputs are visible in the schema. This gateway client and its entity proxy have no send path for them, and their server behavior remains unverified. [Server operation declarations](../../script/mbengine/common/proto_python/client_gate_pb2.py#L41) · [Message definitions](../../script/mbengine/common/proto_python/common_pb2.py#L89)

- `soul_message` takes the same `EntityMessage` shape as an entity call.
- `reg_md5_index` takes a `Md5OrIndex` identifier.
- `service_message` takes an entity message plus an optional service ID and hash key.
- `forward_aoi_pos_info` takes an entity ID and optional area-of-interest data.
- `custom_message` takes optional route data and message bytes.

### Local methods

- **Connection lifecycle.** `__init__` configures the gateway client. `start_game` and `resume_game` open a transport through `_connect`. `channel_cb` handles its result, and `_on_rcp_channel_establised` starts the connect request when the channel is ready. `disconnect` closes the transport, and `reset` prepares it for reuse or a different address. `test_connect` and `test_connect_cb` probe the transport and report the result to local listeners. [Connection methods](../../script/mbengine/client/AsioGateClient.py#L124) · [Transport probe](../../script/mbengine/client/AsioGateClient.py#L593)
- **Reconnect and disconnect handling.** `_deal_reconnect_reply` checks that the avatar can resume and invokes its reconnect hook. `on_channel_disconnected` clears entity ID aliases, updates state, notifies local listeners, and starts a diagnostic ping. `try_ping_netease_cb` logs the result. `register_on_event_callback`, `unregister_on_event_callback`, and `get_event_callback_list` manage local listeners. [Connection events](../../script/mbengine/client/AsioGateClient.py#L221) · [Disconnection handler](../../script/mbengine/client/AsioGateClient.py#L278)
- **Entity and message helpers.** `decode_id` learns or resolves entity ID aliases, `encode_id` chooses the outgoing ID form, and `_increase_seq` advances the receive counter. `_get_new_server_proxy` creates a proxy and `_reset_server_proxies` rebinds or replaces proxies on reconnect. `enable_message_cache` sets a flag. `reset_rpc_salt` currently returns immediately. [ID helpers](../../script/mbengine/client/AsioGateClient.py#L90) · [Proxy helpers](../../script/mbengine/client/AsioGateClient.py#L375) · [Salt reset](../../script/mbengine/client/AsioGateClient.py#L573)
- **Setup and diagnostics.** `_get_account` chooses the account identifier in the connect request, `_renew_device_id` refreshes the local device ID, and `set_session_padding_length` sets key-exchange padding bounds. `set_traceback_handler` registers an optional error callback, and `_handle_last_traceback` reports exceptions locally. The [asiocore section](#asiocore---c-backing-for-the-gateway-client) lists the inherited native methods. [Padding configuration](../../script/mbengine/client/AsioGateClient.py#L119) · [Account and device helpers](../../script/mbengine/client/AsioGateClient.py#L304) · [Traceback handling](../../script/mbengine/client/AsioGateClient.py#L579)

## LoginManager - gateway connection state manager

`/manager/LoginManager.py`

`LoginManager` manages the gateway connection. It holds the current `AsioGateClient`, asks it to connect or reconnect, and tracks whether the game is offline, connecting, online, or reconnecting. It reacts to failures and disconnections by scheduling retries, requesting a reconnect, or returning the player to the login screen. [Starting the connection](../../script/manager/LoginManager.py#L102) · [Reconnect and retries](../../script/manager/LoginManager.py#L119) · [Connection state](../../script/manager/LoginManager.py#L240)

When it creates an `AsioGateClient`, `LoginManager` also chooses the transport. The main gateway uses TCP by default. The code can choose KCP on early attempts if `Globals.use_kcp` is enabled. That flag defaults to false, and how it can be enabled in a running client remains unknown. [Transport choice](../../script/manager/LoginManager.py#L372) · [Default flag](../../script/Globals.py#L198)

## Gateway client entities

When the server wants the client to create an entity, it sends a `create_entity` operation with a Protobuf `EntityInfo` message. The message carries the entity type, an ID for this particular object, and encoded initial state. The type is a `Md5OrIndex` value with a byte field named `md5` and an optional numeric `index`. Native `asiocore` hands the fields to Python as `create_entity(raw, index, eid, info)`. This handler uses `raw` as the literal type name, such as `ClientAvatar`. The numeric type index is unused in this handler. [EntityInfo schema](../../script/mbengine/common/proto_python/common_pb2.py#L109) · [Type field format](../../script/mbengine/common/proto_python/common_pb2.py#L66) · [Creation handler](../../script/mbengine/client/AsioGateClient.py#L439)

The client looks up the type name in `EntityFactory.entity_classes`, a dictionary populated by `GameWorld.init_entity_factory()`. The restored startup code registers two types. [Type registry](../../script/mbengine/common/EntityFactory.py#L24) · [Startup registrations](../../script/GameWorld.py#L132)

- **`ClientAccount`** handles the account stage of login. It sends the sign-in request, receives the character list, and handles character selection or creation. [Account class](../../script/entities/ClientAccount.py#L24) · [Sign-in handler](../../script/entities/ClientAccount.py#L64) · [Character selection](../../script/entities/ClientAccount.py#L401)
- **`ClientAvatar`** represents the player’s character during play. Its feature mixins, such as `CardMember`, add methods to that same entity. [Avatar class](../../script/entities/ClientAvatar.py#L181) · [Card RPC example](../../script/entities/avatar_members/CardMember.py#L29)

`ClientEntity`, `AvatarEntity`, and `ClientRole` provide shared behavior to these two types. The startup registry contains the concrete type names the factory can create in response to the gateway. [Entity base classes](../../script/mbengine/client/ClientEntity.py#L8) · [Shared role code](../../script/entities/ClientRole.py#L20)

On creation, the gateway client converts the object ID, decodes the initial state, and attaches a server proxy. It sends a separate `set_send_rpc_salt` call before running the entity’s initialization and player hooks. The create operation itself returns no message. The entity is registered by instance ID in `EntityManager` so later gateway calls can find it. `RpcIndexer` separately maps numeric method indexes to method names. [Creation handler](../../script/mbengine/client/AsioGateClient.py#L439) · [Instance registration](../../script/mbengine/client/ClientEntity.py#L12) · [Instance lookup](../../script/mbengine/common/EntityManager.py#L22) · [Method selection](../../script/mbengine/client/AsioGateClient.py#L468)

See the [ClientAvatar breakdown](gateway-ClientAvatar.md) for its direct bases, fields, and methods.

### Server-side entity index

An outgoing gateway entity call carries the target instance ID or its short alias, the method name or index, and the arguments. `AsioServerProxy` uses its owning client entity's ID by default. We can therefore catalogue calls made through the account and avatar proxies. For example, `ClientAccount` sends `select_avatar`, and `ClientAvatar` sends `get_all_card`. The message gives the target instance and operation. The concrete server class that implements the operation remains unknown. [Outgoing proxy](../../script/mbengine/client/ServerProxy.py#L23) · [EntityMessage fields](../../script/mbengine/common/proto_python/common_pb2.py#L81) · [Account call](../../script/entities/ClientAccount.py#L401) · [Avatar call](../../script/entities/ClientAvatar.py#L1734)

The shipped code shows how the server can build a class registry. `EntityScanner.scan_entity_classes()` scans a supplied directory for subclasses and returns a dictionary keyed by class name. Its module comment identifies server entity registration as the intended use. The internal game-manager schema also defines `reg_entity_mailbox` and `unreg_entity_mailbox` for routing entries keyed by a global entity name. The gateway-to-game schema defines a `real_class_type` field in its internal entity creation message. We found the registration mechanisms and message definitions. A populated server class list remains unverified. [Entity scanner](../../script/mbengine/common/EntityScanner.py#L1) · [Named entity registration](../../script/mbengine/common/proto_python/gamemanager_pb2.py#L45) · [Internal class field](../../script/mbengine/common/proto_python/gate_game_pb2.py#L39)
