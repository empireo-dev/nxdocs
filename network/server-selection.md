# How Magic Awakened chooses a gateway

## Finding the address

The client ships with the location of the published regional server list. When the login screen opens, `ServerManager` downloads that list or reuses a recent copy. [Login screen startup](../../script/ui/login/LoginPanel.py#L1201) · [List location](../../script/manager/ServerManager.py#L140) · [List refresh](../../script/manager/ServerManager.py#L186)

Each server name in the menu has an internal ID called a **`gid`**. Several rows in the list can share that ID. Each row gives an IP address and one or more ports. An IP address and port together tell the client how to reach a **gateway**, the service that carries your game requests, replies, and updates. [Server-list fields](../../script/manager/ServerManager.py#L62) · [Gateway messages](../../script/mbengine/common/proto_python/client_gate_pb2.py#L36)

When you choose a server, `ServerManager` finds all the rows with its `gid`, picks a matching row at random, and picks one of that row’s ports at random. The login screen can ask Pharos for an alternate route before it hands the final address and port to `LoginManager`. [Random selection](../../script/manager/ServerManager.py#L396) · [Route lookup](../../script/ui/login/LoginPanel.py#L1482)

## What else ServerManager does

- Filters and sorts the list for the login screen and can recommend a server based on country or region. [Display and recommendation rules](../../script/manager/ServerManager.py#L491)
- Saves your last server choice and can look up which servers already have characters on your account. [Saved server choice](../../script/manager/ServerManager.py#L829) · [Character lookup](../../script/manager/ServerManager.py#L674)
- Gives `LoginManager` the entries for the same `gid` if repeated connection failures call for another gateway. [Retry selection](../../script/manager/LoginManager.py#L201)

The selected IP address and port are the starting point for the [gateway connection](gateway-connection.md).
