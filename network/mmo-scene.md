# MMO Scene messaging

MMO Scene messaging keeps a shared explorable location synchronized: nearby characters, their movement and actions, scene objects, and location-specific activities. The server calls a persistent `ClientAvatar`; the avatar forwards the scene operations to the currently loaded scene.

It can use either the existing **gateway connection** or an optional **direct space connection**. These are delivery routes for the same scene-operation interface. The direct transport's handshake and maintenance are described in [Direct-link system](direct-link.md).

This is a draft based on the restored client scripts. The [operation catalog](mmo-scene-operations.md) lists the script-visible commands and receiver handlers, with their evidence and limitations. It is not a claim that every listed handler was observed in a recording.

## Ownership and roles

```text
Persistent ClientAvatar                  Current scene
├─ AreaMember methods ── incoming ──────► ├─ AOIComponent
├─ spacerpc: SpaceRpc ◄── outgoing ──────┤  ├─ AOIEntityMgr
└─ _bc_space: SpaceDirectLinkProxy       │  └─ native AOI update dispatcher
                                        └─ Local/nearby scene entities
                                           └─ AOIClient adapters
```

- **`ClientAvatar`** is the persistent player entity used as the network endpoint. It is different from the character model walking around the scene.
- **`AreaMember`** is an inherited part of `ClientAvatar`. Its incoming methods check which space a message concerns and forward it to that scene. It also handles entry and recovery callbacks.
- **`SpaceRpc`**, stored as `ClientAvatar.spacerpc`, is the outgoing interface. It packages an operation's name and arguments and selects the delivery route.
- **`AOIComponent`** belongs to the current scene, not to `AreaMember`. It coordinates scene synchronization, dispatches operations and produces movement updates. Scene-specific subclasses extend this interface. AOI means *area of interest*: the surroundings synchronized for this client.
- **`AOIEntityMgr`** creates, tracks and removes nearby scene entities. These are not additional gateway `ClientAvatar` entities.
- **`AOIClient`** is an adapter attached to an individual scene entity. It connects native position/property updates to the object's movement and state. Despite its name, it is not a connection.
- **`SpaceDirectLinkProxy`** owns the optional space link through the shared direct-link infrastructure. Gameplay handlers do not maintain its socket.

Sources: [AreaMember and SpaceRpc](../../../script/entities/avatar_members/AreaMember.py), [AOIComponent](../../../script/module/mmo/aoi/AOIComponent.py), [AOIEntityMgr](../../../script/module/mmo/managers/AOIEntityMgr.py), [AOIClient](../../../script/module/mmo/entity/player/AOIClient.py).

## Boundary and routing interfaces

There are **four routing interfaces across the two peers**, not four incoming methods on `ClientAvatar`:

| Direction | Via gateway | Via direct space link |
| --- | --- | --- |
| Server → client | `ClientAvatar.send_to_space_scene(area_oid, msg_list)` | `ClientAvatar.send_to_space_scene_directly(area_oid, msg_list)` |
| Client → server | Remote `send_to_space_scene(command, args, kwargs)` | Remote `send_to_space_directly(command, args, kwargs)` |

The incoming methods are inherited from `AreaMember`. The outgoing names identify remote server methods; `SpaceRpc` supplies their parameters. The identical name `send_to_space_scene` in opposite directions does **not** imply identical arguments.

For classification, a routing RPC is a **container of MMO Scene operations**. Each inner operation has its own type, even when transported through the gateway. Calls dedicated to establishing or restoring this system also belong to MMO Scene. General gateway RPCs used while a scene is open are not automatically MMO Scene messages.

The optional direct connection ends its responsibility at dispatching an avatar method. The MMO Scene system begins with that method's space identifier and operation list. It can forward some operations further to item managers, minigames or native AOI synchronization.

## Established exchange: server → client

### 1. Deliver the avatar call

The gateway uses `AsioGateClient` to select the entity and method. The direct link uses its bound entity and direct RPC dispatcher. Either route reaches the corresponding `AreaMember` method with:

```text
area_oid: identifier of the running space instance
msg_list: list of scene operations
```

### 2. Check the space and converge

Both methods immediately call `check_space_msg(area_oid, msg_list, entry_method_name)`. This is the exact convergence point. The last argument only identifies the route in error logging.

`check_space_msg()` rejects messages for another `Globals.cur_game_scene.area_oid` or a scene without an AOI component. It then passes each operation to `scene.aoi_comp.dispatch_rpc()`. Exceptions are caught per operation, allowing subsequent operations to be attempted. Repeated space-ID mismatches can request `leave_area_by_oid` through the gateway.

### 3. Resolve the scene operation

An operation has either form:

```text
[operation_name, positional_arguments]
[operation_name, positional_arguments, keyword_arguments]
```

`AOIComponent.dispatch_rpc()` looks in its `rpc_map` first. If registered there, the callback receives `*args, **kwargs`. Otherwise it looks up a method with that name on the current component, including its subclass and inherited methods, and invokes it the same way. An unknown name or unsupported tuple length is ignored.

There is no numeric scene-operation table or dedicated RPC allowlist at this stage. The effective interface consists of base handlers, subclass handlers and runtime registrations. For example, the Golden Snitch minigame registers `snitch_move` to its own callback.

```text
send_to_space_scene*(area_oid, [
    ["on_enter_my_aoi", [character_info]],
    ["receive_aoi_info", [packed_updates]],
    ["on_leave_my_aoi", [character_uid]]
])
```

This illustrative batch contains three separately classifiable operations. `on_enter_my_aoi` creates/updates a nearby character; `on_leave_my_aoi` removes one. They are scene operations, not gateway entity-creation/destruction operations.

### 4. Apply the operation, including any inner decoding

Many handlers directly update the scene or delegate to a feature manager. `receive_aoi_info` instead passes its packed collector to `AOIClient.receive_pos_info()`. Native `aoi_data_client` decodes the collector and dispatches updates to adapters subscribed by scene-entity UID.

Position callbacks update the object's synchronization component. Property callbacks handle `behavior` and `MMOPlayerState`; those values have their own serialized contents. The AOI collector also supports per-entity RPC callbacks, a further interface listed separately in the catalog. It is not another gateway frame.

Beast synchronization has a separate nested path through `HostSyncSystem`: its operation arguments contain compressed records with their own function names. The catalog keeps these nested handlers separate from top-level scene operations.

Sources: [route convergence](../../../script/entities/avatar_members/AreaMember.py#L365), [operation dispatch](../../../script/module/mmo/aoi/AOIComponent.py#L1022), [inner AOI decoding](../../../script/module/mmo/entity/player/AOIClient.py).

## Established exchange: client → server

1. **Produce an operation.** Scene logic, a feature manager or UI calls `ClientAvatar.spacerpc.<operation>(...)`. Movement uses `AOIComponent.send_my_player_pos()`: it serializes the local character's position/direction and calls `op_client_send_pos(blob)`.
2. **Package it.** `SpaceRpc.__getattr__()` creates a caller that collects `[operation_name, args, kwargs]`.
3. **Select delivery.** When `spacerpc.use_gate_conn` is true, it invokes the server's `send_to_space_scene` through the gateway. Otherwise it invokes `send_to_space_directly` through `_bc_space`. This is the outgoing divergence point.
4. **Transmit.** The selected delivery subsystem wraps and sends the remote entity call. The direct wrapper requires a bound connection; a failed send does not automatically switch routes.

These operation calls do not return synchronous gameplay results through `SpaceRpc`. Results arrive as later incoming operations or state updates. A `_cb` name suggests a result handler, but is not a request-ID correlation mechanism by itself.

The client source shows the requested server operation and arguments. It does not supply the deployed space server's complete dispatcher or business logic.

## Establishing and restoring the exchange

The following describes ordinary entry responsibilities. Server-directed travel, homes and special activities have variants; this is not a fixed packet ordering for every location.

| Stage | Messages and effect |
| --- | --- |
| Choose/admit to a space | Client `match_area(area_type, area_line)` requests admission. Optional `get_players_area_state` / `get_players_area_state_cb` help choose a line. `match_area_cb` reports queue/failure status, not the final instance assignment. |
| Assign the instance | Server `pre_enter_area(area_oid, area_type, area_line, born_pos_dir, player_info)` supplies the running instance, starting transform and local player information. `pre_enter_area_by_server` can load the destination first. |
| Prepare the local participant | `SceneBase.on_enter_area()` sets `area_oid`, line and local UID, constructs the selected AOI component and initializes the local character. The component sends gateway `enter_space(extra)` with entry information. |
| Establish the optional direct link | Gateway `to_bind_space(...)` supplies the endpoint, binding token and remote entity ID. `_bc_space` runs the shared [direct-link setup](direct-link.md#establishing-a-link). Its `request_seed`, `check_seed` and `bind_entity` calls belong to shared transport infrastructure, attributed to this space connection. |
| Apply initial scene state | Incoming scene operation `sync_space_info(space_info)` applies initial properties and marks the component ready. `SceneBase.on_sync_space_info()` applies `space_info.get('use_gate_conn', False)` to `spacerpc`. |
| Recover | `on_area_re_login` and `home_area_reconnect` restore area context. Loss of an established space direct link disconnects the gateway to initiate normal recovery. The route is selected from server-supplied context, not automatically switched by a failed send. |
| Leave | Local cleanup can send `leave_area`; forced-exit callbacks and `leave_area_by_server` update scene transitions. Component cleanup removes events, objects and AOI subscriptions. Direct-link replacement and avatar cleanup handle transport closure. |

The catalog also lists home/tea admission and line-switching callbacks. These are MMO Scene lifecycle messages even when their delivery is gateway-only. Their parameters do not have the inner-operation shape above.

Sources: [scene entry](../../../script/scene/SceneBase.py#L3864), [entry preparation](../../../script/module/mmo/aoi/AOIComponent.py#L244), [avatar lifecycle callbacks](../../../script/entities/avatar_members/AreaMember.py), [route setting](../../../script/scene/SceneBase.py#L4801), [space-link loss](../../../script/entities/DirectLinkProxy.py#L324).

## When MMO is disabled

The location's `enable_mmo` default and local scene overrides determine whether the ordinary entry path joins a shared space. With MMO disabled, `on_enter_area_local()` initializes `AOIComponent` in local mode: local events, objects and dummy characters still work. There is **no simulated server or RPC loopback through `AreaMember`**. Unrelated gateway services can remain active.

## Reading the operation catalog

[MMO Scene operations](mmo-scene-operations.md) separates lifecycle RPCs, client-to-server operations, server-to-client component handlers, registered minigame callbacks, and inner AOI callbacks. It also identifies wrappers that carry another method name in their arguments. The message-library classifier should preserve those layers and retain the component/scene context when the same name has different arguments in different locations.
