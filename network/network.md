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

The gateway connection is the primary core messaging system for HPMA.

- It is the first connection to be established on the client launch.

- Is used to transfer RPC requests (remote procedure call - function calls over network) to and from the server.

- RPC requests routed through the gateway connection cover a substantial chunk of the game's functionality directly.

- Through RPC requests it can spin off auxillary direct messaging systems for specific gameplay modes, or act as a fallback transport for them.

**The main entites involved in the gateway connection flow**

- `mbengine/client/AsioGateClient.py` - Acts as an interface between the core networking layer and the `ClientAvatar`. Unpacks raw protobuf data coming up from the core and dispatches RPC to `ClientAvatar` object.

- `entities/ClientAvatar.py` - Primary interface between RPC calls and the game logic. This is a composite superclass composed from 125 entities (objects) responsible for the various game aspects. It exposes their method calls for RPC requests.
