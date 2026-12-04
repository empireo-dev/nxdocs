# Magic Awakened networking overview

## Servers and their Gateways

**Each named server in the game menu groups a collection of gateways.**

A **gateway** is a server connection point the client can connect with. It is represented by a specific address and port combination over TCP or KCP. In other words a gateway is a game server service point accessible at a network address.

When you choose a server in the client, the client randomly selects a gateway endpoint from that server’s collection.

- [Server selection](server-selection.md) explains how the client gets the server list and chooses a gateway.
- [Gateway connection](gateway-connection.md) starts with the gateway address and port and explains how the client opens, secures, and maintains the connection.
- [Account login](account-login.md) explains how the client signs in over the gateway and enters the game as a character.

## Gateway connection - the primary messaging system

Primary note is [Gateway](gateway.md)

The [gateway wire protocol](gateway-wire.md) describes TCP stream reconstruction, encryption, compression, frame layout and operation schemas.

The gateway connection is the primary core messaging system for HPMA.

- It is the first connection to be established on the client launch.

- Is used to transfer RPC requests (remote procedure call - function calls over network) to and from the server.

- RPC requests routed through the gateway connection cover a substantial chunk of the game's functionality directly.

- Through RPC requests it can spin off auxillary direct messaging systems for specific gameplay modes, or act as a fallback transport for them.

**The main entites involved in the gateway connection flow**

- `mbengine/client/AsioGateClient.py` - Acts as an interface between the core networking layer and the `ClientAvatar`. Unpacks raw protobuf data coming up from the core and dispatches RPC to `ClientAvatar` object.

- `entities/ClientAvatar.py` - Primary interface between RPC calls and the game logic. This is a composite superclass composed from 125 entities (objects) responsible for the various game aspects. It exposes their method calls for RPC requests.

## Direct links - additional RPC connections

The server can instruct the client, through a gateway RPC, to open a **separate, bidirectional direct connection** to a supplied service address. `ClientAvatar` owns the link wrapper; `DirectLinkProxy` and the underlying `simplerpc` machinery establish encryption, bind the connection to a server entity, and deliver calls in both directions. Direct links use KCP over UDP or TCP, as selected during setup.

The shared wrapper is subclassed for different systems: `SpaceDirectLinkProxy` for MMO Scene, `BattleDirectLinkProxy` for battles, and additional wrappers for live viewing and short links. These systems reuse the connection machinery while defining their own gameplay messages and disconnect behavior.

For systems that support both routes, **the gateway client and the direct-link stack provide alternative delivery paths between the native networking core and the same `ClientAvatar` RPC interface**. The gateway selects an entity from each message; a direct link already has its entity binding. Both resolve and invoke an avatar method, which is the boundary with the consuming system. The system selects the delivery route and handles the method's contents; the connection machinery handles transport and outer RPC dispatch.

[Direct-link system](direct-link.md) explains the actors, handshake, message format, dispatch and connection lifecycle. The [direct-link wire protocol](direct-link-wire.md) specifies MH KCP packet layouts, FEC, reassembly, encryption, compression and RPC framing.

## MMO Scene messaging

MMO Scene messaging synchronizes nearby characters, shared scene objects and location-specific activities. Its operations can travel through the gateway or a direct space link. `ClientAvatar` receives the outer calls through its inherited `AreaMember` methods, then forwards the contained operations to the current scene's `AOIComponent`.

The draft [MMO Scene messaging](mmo-scene.md) explains setup and both message directions. Its [operation catalog](mmo-scene-operations.md) lists lifecycle calls, scene operations and nested callbacks separately from their delivery route.
