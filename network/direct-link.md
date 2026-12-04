# Direct-link system

A **direct link** is a separate, bidirectional RPC connection between the client and a server service. The gateway supplies instructions for opening it. Once established, it carries calls to a bound server entity and back to the existing `ClientAvatar`.

This document covers the shared infrastructure: establishing and maintaining the connection, sending entity calls, and delivering incoming calls to `ClientAvatar` methods. Processing inside those methods belongs to the consuming system's documentation. MMO Scene, battle and other systems reuse this infrastructure. See the [network overview](network.md).

The companion [wire protocol reference](direct-link-wire.md) describes packet layouts, reassembly, encryption, compression and framing below this interface.

## Boundary with the client RPC interface

```text
Gateway connection → AsioGateClient       → ClientAvatar method
Direct connection  → direct-link RPC stack → ClientAvatar method
```

For systems supporting both routes, these are alternative delivery paths to the same client RPC interface. The gateway selects the target entity from the message; the direct connection already has its entity binding. Both then resolve and invoke a method. A subsystem may expose different entry-method names for the two routes, but the delivery layer's responsibility ends at that invocation.

Their wire formats differ. On the outgoing side, the caller supplies a remote method name and its parameters to the selected delivery path. Interpreting nested gameplay commands in those parameters belongs to the consuming system.

## Actors and responsibility

```text
ClientAvatar
  └─ system-specific DirectLinkProxy wrapper
       └─ simplerpc.DirectProxy
            ├─ DirectEntityRpcProcessor + client entity service
            └─ connection wrapper → native TCP/KCP connection
```

| Actor | Responsibility |
| --- | --- |
| `ClientAvatar` | Owns the link wrappers, receives gateway instructions to bind them, and supplies the client entity that incoming direct RPCs target. |
| `DirectLinkProxy` and its subclasses | Manage setup, replacement and closure of a system's link. Forward outgoing calls only when binding has succeeded. Apply system-specific behavior after connection loss. |
| `simplerpc.DirectProxy` | Runs the seed/key exchange and entity binding; holds the endpoint, token, bound entity ID, channel state and outgoing message counter. |
| `DirectEntityRpcProcessor` and `DirectEntityServiceForClientGroup` | Decode and route direct RPCs, resolve incoming method names on the bound client entity, and handle optional multiple-channel ordering. |
| Connection wrappers and native `asiocore` connection | Pass encoded message bytes between Python and the socket. Native code implements transport, framing, compression and session encryption. |

The avatar owns separate wrappers: `_bc_space` (`SpaceDirectLinkProxy`), `_bc` (`BattleDirectLinkProxy`), `_bc_live` (`LiveDirectLinkProxy`) and `_bc_short_link` (`ShortLinkDirectLinkProxy`). Each can have its own connection and context. Their shared implementation is in [DirectLinkProxy.py](../../../script/entities/DirectLinkProxy.py); the lower-level machinery is in [DirectProxy.py](../../../script/mbengine/simplerpc/DirectProxy.py).

The equivalent role to `AsioGateClient` is fulfilled by **this direct-link stack as a whole**. The system-specific wrapper manages the link; the RPC processor and client service perform incoming dispatch.

## Establishing a link

### 1. Receive the destination through the gateway

The server calls an avatar method such as `to_bind_space(...)` or `to_bind_battle(...)`. It supplies a server entity ID, address, port options, a binding token, the link's purpose and instance context, and `use_tcp_direct`.

The server entity ID identifies the remote RPC recipient. The space or battle instance ID identifies the activity it belongs to; these are different identifiers. Some shared argument names retain `battle_` even when used for a space link.

`ClientAvatar` asks `PharosManager` for routes to the supplied endpoint. `on_query_ip_cb()` chooses a returned route, or retains the supplied endpoint when no alternative is returned, and calls the appropriate wrapper's `bind_direct()`.

### 2. Open a separate transport

`DirectLinkProxy.bind_direct()` selects TCP when `use_tcp_direct` is true, otherwise KCP over UDP. The KCP path supports an FEC variant, which adds redundancy for packet-loss recovery and uses the advertised FEC port when enabled. This selection is independent of the gateway's own transport.

The wrapper closes its previous link and creates a `DirectProxy`. Its RPC machinery opens the connection as it sends the first handshake request. `SimpleIpPortConnection` selects the native implementation: `simple_tcp_connection`, `simple_kcp_connection` or `simple_kcp_connection_mh` for the FEC variant.

Sources: [avatar setup and endpoint handoff](../../../script/entities/ClientAvatar.py#L2387), [transport selection](../../../script/entities/DirectLinkProxy.py#L30), [native connection selection](../../../script/mbengine/simplerpc/SimpleIpPortConnection.py#L46).

### 3. Exchange the seed and enable compression

`DirectProxy._init_seed()` sends `request_seed(instance_id, avatar_id)` on the new connection and waits for its reply. A compatible build with `ZSTD_ENABLE` also appends a codec-support flag.

On a successful seed reply, the client obtains the connection and calls `enable_compressor(True)` before submitting the encryption key. The saved space-link handshakes examined so far show zlib-compressed key submissions. The script also contains the optional Zstd branch; a decoder must account for the selected mode.

### 4. Establish a fresh session key

`DirectProxy._init_key(server_seed)` performs the following work:

1. Generate **32 random bytes**, then take their **SHA-1 digest** as a **20-byte session key**.
2. Construct a Protobuf `SessionKey` containing that key, the server's seed, and random padding before and after the substantive fields.
3. Encrypt the serialized `SessionKey` using the configured RSA public key and **RSA-OAEP**, through `LoginKeyEncrypterNokeyczar`.
4. Give the native connection the session key with `delay_enable_encrypt(key)`, then send `check_seed(wrapped_key, instance_id, avatar_id)`.
5. On an affirmative reply, proceed to entity binding.

**The server seed is a challenge returned inside the protected submission; it does not generate the session key.** The key comes from fresh client randomness and is separate from the gateway's key. RSA protects the key submission, rather than encrypting every subsequent gameplay message.

Native tracing and two key-bearing MMO Scene links confirm **RC4 with separate continuous state in each direction**, using the exact 20-byte key. Reliable messages are compressed with continuous zlib state before encryption. The outgoing `check_seed` submission is compressed but remains clear; outgoing encryption starts with `bind_entity`. Incoming encryption starts with the `check_seed` reply. The delayed API installs the key after constructing the submission buffer. This path has been validated through encrypted gameplay; optional codec and transport variants still need their own capture checks.

Sources: [seed and key exchange](../../../script/mbengine/simplerpc/DirectProxy.py#L450), [RSA-OAEP wrapper](../../../script/mbengine/common/SessionEncrypter.py#L23). Exact packet layouts and activation boundaries are in the [wire protocol reference](direct-link-wire.md).

### 5. Bind the connection to the entities

`DirectProxy._do_bind_server_entity()` sends `bind_entity` with:

- The remote server entity ID and local avatar ID.
- The binding token and space/battle instance context.
- Transport-change, channel and optional multiple-route flags.

The client associates the connection with its existing avatar through `con.entity = self._client_avatar`. A successful reply sets `_bind_ok`, installs the disconnect callback and notifies the system wrapper. The link can now carry ordinary entity calls. Initialization of the consuming system is a separate responsibility.

The handshake uses request/reply tracking with timeouts: 20 seconds for `request_seed`, and 5 seconds each for `check_seed` and `bind_entity`. Failed binding closes the failed link and is reported through the gateway as `to_bind_kcp_result`, including for the TCP failure branch. That report does not itself switch the gameplay route to the gateway.

Source: [binding and completion](../../../script/mbengine/simplerpc/DirectProxy.py#L538), [wrapper failure handling](../../../script/entities/DirectLinkProxy.py#L36).

## What a direct RPC contains

The Python direct RPC envelope is **MessagePack**, not a gateway Protobuf frame. A decoded request has this form:

```text
[1, service_id_type, service_id, method_name_type, method_name, args]
```

A request expecting a reply appends a `request_id`. Its response is:

```text
[2, request_id, [error, result]]
```

The initial `1` and `2` distinguish requests from responses. Replies resolve a pending request callback; they do not automatically call a method on `ClientAvatar`.

Handshake requests name service methods such as `request_seed`. For ordinary bound-entity calls, the service and service-method selectors are empty. This selects the direct service's default `entity_message` handler. The **entity method name** is then carried inside `args`.

The outgoing entity-call shape is:

```text
[1, 0, "", 0, "", [entity_method_name, parameters, message_index]]
```

The connection already identifies the bound entity, so its ID need not accompany every call. `message_index` is a sequencing value, not a gameplay operation ID. Incoming entity calls can additionally carry channel and server-time metadata.

Ordinary calls from `DirectProxy.call_server_method_direct()` do not request an RPC reply. A later gameplay callback is a separate incoming call. The lower-level send interface defaults to reliable delivery and also supports an unreliable KCP send option.

These structures describe **decoded application messages**, not complete TCP frames or UDP datagrams. Native framing, KCP segmentation, retransmissions and FEC surround this layer; one datagram must not be classified as one RPC by assumption.

Sources: [request construction](../../../script/mbengine/simplerpc/IpPortRpcProcessor.py#L399), [MessagePack codec](../../../script/mbengine/simplerpc/SimpleIpPortRpcProcessor.py#L25), [responses](../../../script/mbengine/simplerpc/FutureAndResponse.py), [entity-call sending](../../../script/mbengine/simplerpc/DirectProxy.py#L593).

## Sending: a caller to the server entity

1. **The caller supplies a remote method name and parameters.** After selecting direct delivery, it calls the appropriate wrapper's `call_server_method_direct(method, parameters)`.
2. **The wrapper checks readiness.** `DirectLinkProxy.call_server_method_direct()` forwards only when its `DirectProxy` exists and is bound. An unavailable link does not automatically reroute this call to the gateway.
3. **`DirectProxy` creates an entity call.** It adds the entity method name, parameters and message index to the request described above. The RPC layer MessagePack-encodes it.
4. **The native connection sends it.** Python passes the encoded bytes to the connection's send interface. Native code handles the active transport and byte transforms.

The shared RPC machinery encodes the supplied parameters without interpreting their gameplay meaning. Any nested commands or serialized data inside them belong to the consuming system's protocol. The wrapper also supplies system-specific connection diagnostics.

## Receiving: an entity call to ClientAvatar

1. **The native connection delivers application-message bytes.** `IpPortConnection.handle_message()` decodes the MessagePack envelope and distinguishes an RPC request from a reply.
2. **`DirectEntityRpcProcessor.handle_rpc()` selects the service handler.** An empty service-method name means `entity_message`; named handshake/service methods use their respective handlers.
3. **`DirectEntityServiceForClientGroup.entity_message()` selects the avatar method.** It obtains `connection.entity`, resolves `getattr(entity, method_name)`, and calls the result with `parameters`.
4. **The avatar's RPC wrapper supplies the declared arguments.** For decorated RPC methods, it converts the parameter container into the method's arguments and invokes the implementation. This is the handoff to the consuming system.

Thus binding fixes **which entity** receives the calls, not **which method**. The direct dispatcher still selects a method for every entity call. Once that method is invoked, interpreting or further dispatching its contents is outside the direct-link subsystem.

Sources: [envelope handling](../../../script/mbengine/simplerpc/IpPortRpcProcessor.py#L75), [service dispatch](../../../script/mbengine/simplerpc/DirectEntityRpcProcessor.py#L313), [avatar method dispatch](../../../script/mbengine/simplerpc/defaultservice/DirectEntityService.py#L178), [RPC argument conversion](../../../script/mbengine/common/rpcdecorator.py#L148).

## Maintaining and closing the connection

**Transport maintenance** belongs to the native connection. Python maintains binding state, pending RPC replies and their timeouts, disconnect callbacks, and optional multiple-channel state.

**Liveness checks are not one universal direct-link heartbeat.** Battle setup starts a repeating diagnostic `hello` every 10 seconds. A separate receive-monitoring path can send `kcp_recv_keepalive`, but is enabled only for KCP-FEC when `is_gray_client()` or `USE_GM_CONSOLE` is true. Neither should be described as an unconditional MMO Scene heartbeat. The generic RPC heartbeat message kind is a no-op in this receiver.

**Unexpected loss** reaches `DirectProxy._handle_connection_close()`. It removes the failed channel; when no channels remain, it clears the bound state and invokes the wrapper's loss callback. The space and battle wrappers disconnect the main gateway to trigger normal login/reconnection recovery. The live-view wrapper exits viewing; the short-link wrapper only logs the loss. The shared infrastructure reports the loss; the wrapper's policy determines the recovery action.

**Intentional closure or replacement** uses `link_close()` and `DirectProxy.close()`. These clear binding references, channels and callbacks. Intentional closure does not invoke the unexpected-loss policy. Optional multiple-channel/route modes can send the same indexed call over more than one channel; the client service supports duplicate suppression and ordering for those modes.

Sources: [channel loss](../../../script/mbengine/simplerpc/DirectProxy.py#L352), [explicit cleanup](../../../script/mbengine/simplerpc/DirectProxy.py#L619), [subclass loss policies](../../../script/entities/DirectLinkProxy.py#L313), [battle diagnostic](../../../script/entities/DirectLinkProxy.py#L247), [conditional receive monitor](../../../script/mbengine/simplerpc/DirectEntityRpcProcessor.py#L92).
