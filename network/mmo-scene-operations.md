# MMO Scene operation catalog

Companion to [MMO Scene messaging](mmo-scene.md). This is a **draft catalog of the restored client interface**, not a complete deployed-server specification or a list of messages confirmed in a capture.

The outer routing RPC identifies the MMO Scene container. The inner operation name identifies the scene message type. Keep direction and component context: identical names can have different signatures in different scene subclasses. Each linked name opens the implementation or a send call site; receiver signatures there give the positional arguments and defaults.

The current review lists **174 outgoing operation names**, **363 component handler entries** (including overrides), **7 explicitly registered callbacks**, **15 inner AOI callback handlers**, **48 named nested manager commands**, and **15 nested beast-sync handlers**. Lifecycle RPCs are listed separately below.

Evidence differs by section: outgoing entries have visible client send sites; registered callbacks have explicit name-to-handler bindings; component and inner-AOI entries have receiving implementations reachable by name. The latter are receiver candidates, not proof that the server sends every one. Documented no-op handlers are retained. Local helpers and outgoing-only component methods are excluded from the incoming catalog.

The source has no closed scene-RPC registry. String-based wrappers can construct additional names at runtime. The catalog enumerates the visible named operations at the reviewed interfaces; it cannot establish all possible server methods or every data-generated command.

## Contents

- [Routing and lifecycle RPCs](#routing-and-lifecycle-rpcs)
- [Client to server operations](#client-to-server-operations)
- [Nested manager commands](#nested-manager-commands)
- [Server to client component handlers](#server-to-client-component-handlers)
- [Registered minigame callbacks](#registered-minigame-callbacks)
- [Inner AOI callbacks](#inner-aoi-callbacks)
- [Nested beast synchronization](#nested-beast-synchronization)
- [Nested beast synchronization](#nested-beast-synchronization)
- [Coverage and exclusions](#coverage-and-exclusions)

## Routing and lifecycle RPCs

These names are outer entity RPCs, not inner AOIComponent operations. Initialization and recovery belong to MMO Scene even when transported only through the gateway.

| Direction | Routing RPC | Payload |
| --- | --- | --- |
| Server → client | `send_to_space_scene` | Gateway: `(area_oid, msg_list)` |
| Server → client | `send_to_space_scene_directly` | Direct: `(area_oid, msg_list)` |
| Client → server | `send_to_space_scene` | Gateway: `(operation_name, args, kwargs)` |
| Client → server | `send_to_space_directly` | Direct: `(operation_name, args, kwargs)`; some internal callers omit the empty kwargs slot. |

### Server to client lifecycle

| RPC (source) | Purpose |
| --- | --- |
| [on_area_re_login](../../../script/entities/avatar_members/AreaMember.py#L50) | Restore area context after login/reconnection; reload or reconnect the scene as needed. |
| [home_area_reconnect](../../../script/entities/avatar_members/AreaMember.py#L146) | Resume entry to the specified owner's home space. |
| [pre_enter_area](../../../script/entities/avatar_members/AreaMember.py#L155) | Apply the assigned instance, line, starting transform and player information to the loaded scene. |
| [pre_enter_area_by_server](../../../script/entities/avatar_members/AreaMember.py#L239) | Load/switch to the server-assigned scene when required, then apply its assignment. |
| [notify_player_area_created_cb](../../../script/entities/avatar_members/AreaMember.py#L165) | Enter a newly created tea-party area using the supplied participant list and extra context. |
| [query_scene_info_cb](../../../script/entities/avatar_members/AreaMember.py#L353) | Decode and cache a scene participant preview, excluding the local player. |
| [get_area_line_info_cb](../../../script/entities/avatar_members/AreaMember.py#L397) | Display line-distribution diagnostic information. |
| [match_area_cb](../../../script/entities/avatar_members/AreaMember.py#L402) | Report matching/queue/full-line status; does not itself assign the space instance. |
| [leave_area_cb](../../../script/entities/avatar_members/AreaMember.py#L417) | Log/display the result of leaving an area. |
| [notify_force_leave_area](../../../script/entities/avatar_members/AreaMember.py#L421) | Leave or rematch the area using activity-specific exit rules. |
| [notify_force_leave_area_strongly](../../../script/entities/avatar_members/AreaMember.py#L450) | Force the matching current scene back to the castle. |
| [client_switch_area](../../../script/entities/avatar_members/AreaMember.py#L457) | Log/display a line-switch result. |
| [get_area_line_balance_cb](../../../script/entities/avatar_members/AreaMember.py#L461) | Display line-balance diagnostic data. |
| [get_players_area_state_cb](../../../script/entities/avatar_members/AreaMember.py#L467) | Supply friends' current locations to the scene's line-selection logic. |
| [pre_enter_home_area_cb](../../../script/entities/avatar_members/AreaMember.py#L472) | Continue successful home admission with try_enter_home_area, or handle a capacity failure. |
| [try_enter_home_area_cb](../../../script/entities/avatar_members/AreaMember.py#L483) | Initialize home-area participation from the returned player information. |
| [try_enter_tea_area_cb](../../../script/entities/avatar_members/AreaMember.py#L488) | Initialize tea-area participation from the returned player information. |
| [notify_leave_home_area_cb](../../../script/entities/avatar_members/AreaMember.py#L493) | Handle leaving an owner's home, including re-entry/return-to-yard rules. |
| [notify_leave_tea_area_cb](../../../script/entities/avatar_members/AreaMember.py#L506) | Explain the tea-area departure and return to the previous scene. |
| [get_invitation_to_space](../../../script/entities/avatar_members/AreaMember.py#L548) | Publish an invitation containing the inviter, location, instance, line and extra context. |
| [leave_area_by_server](../../../script/entities/avatar_members/AreaMember.py#L552) | Remove the current scene's AOI component when its type and line match. |

The direct-connection instruction is [to_bind_space](../../../script/entities/ClientAvatar.py#L2433): it supplies endpoint/ports, binding token, server entity ID and transport selection. The shared `request_seed`, `check_seed`, `bind_entity` and `to_bind_kcp_result` exchange is documented in [Direct-link system](direct-link.md). Classify that handshake by the assigned link purpose; those names are shared infrastructure.

### Client to server lifecycle

Principal entry/exit calls visible in the scene and area helpers. These are separate from `spacerpc` operations.

| RPC (source) | Purpose |
| --- | --- |
| [match_area](../../../script/scene/SceneBase.py#L3960) | Request a location and line assignment. |
| [get_players_area_state](../../../script/scene/SceneBase.py#L3928) | Find friends' locations to assist line selection. |
| [get_area_line_balance](../../../script/ui/aoi/LineBalanceDebugPanel.py#L30) | Request diagnostic line-balance information. |
| [switch_area_pro](../../../script/scene/mmo_scene/HogsmeadeTeaShop.py#L229) | Request a location/line change with scene-entry context. |
| [enter_space](../../../script/module/mmo/aoi/AOIComponent.py#L278) | Send prepared local-participant entry information. |
| [try_enter_home_area](../../../script/entities/avatar_members/AreaMember.py#L471) | Request admission to an owner's home instance. |
| [on_scene_loaded](../../../script/entities/avatar_members/AreaMember.py#L50) | Report scene loading during area recovery. |
| [dorm_enter_scene](../../../script/scene/YardScene.py#L329) | Request the dorm scene's specialized admission path. |
| [query_scene_info](../../../script/entities/avatar_members/AreaMember.py#L325) | Request scene participant preview information. |
| [space_invite_friend](../../../script/entities/avatar_members/AreaMember.py#L540) | Invite a friend to a specific space instance. |
| [leave_area](../../../script/module/mmo/aoi/AOIComponent.py#L135) | Leave the current area during component cleanup. |
| [leave_area_by_oid](../../../script/entities/avatar_members/AreaMember.py#L373) | Ask the server to leave a mismatched/stale instance. |

### Adjacent AreaMember feature callbacks

These gateway callbacks also live in AreaMember, but do not contain scene-operation batches. They have their own payload schemas. Their location in the same class does not make them a fifth scene-routing interface.

| RPC (source) | Purpose |
| --- | --- |
| [request_boss_info_cb](../../../script/entities/avatar_members/AreaMember.py#L525) | Publish world-boss staging information. |
| [world_boss_matching_cb](../../../script/entities/avatar_members/AreaMember.py#L529) | Display world-boss matching status. |
| [click_fireworks_cb](../../../script/entities/avatar_members/AreaMember.py#L533) | Publish the result/reward of clicking an interactive firework. |
| [get_fireworks_clicks_cb](../../../script/entities/avatar_members/AreaMember.py#L537) | Publish interaction/click-count information for objects. |
| [use_mmo_item_cb](../../../script/entities/avatar_members/AreaMember.py#L561) | Display item rewards and publish the item-use result. |

## Client to server operations

These names are sent inside the scene routing envelope. Descriptions state the client's request intent; server-side validation and results are not inferred. **W** marks names obtained through the dance/Quidditch scene wrapper, which prepends `op_` to the supplied name. Its applicability depends on the actual scene object. Other entries are literal `spacerpc` calls or explicit space-envelope sends.

### Movement, player state and synchronization

| Operation (send site) | Request intent |
| --- | --- |
| [op_client_send_pos](../../../script/module/mmo/aoi/AOIComponent.py#L511) | Send the local character's packed position/direction. |
| [op_client_behavior](../../../script/module/mmo/aoi/AOIComponent.py#L999) | Send serialized facing/animation behavior. |
| [op_client_mmo_state](../../../script/module/mmo/aoi/AOIComponent.py#L1004) | Send a serialized MMO state transition and its persistence flag. |
| [op_client_mmo_state_multi](../../../script/module/mmo/player_state/MyPlayerStateIdle.py#L264) | Send a state transition concerning another participant. |
| [op_change_aoi_level](../../../script/module/mmo/aoi/AOIComponent.py#L362) | Request a different nearby-player synchronization budget. |
| [op_sync_double_broom_pos](../../../script/module/mmo/player_state/MyPlayerStateOnBroomHost.py#L107) | Send the driver's transform for a shared broom ride. |
| [op_sync_client_info](../../../script/module/mmo/player_state/MyPlayerStateInDoubleAnimXml.py#L11) | Send interaction/visual state for broadcast to other clients. |
| [op_sync_data_to_all_player](../../../script/ui/tea_house/soul/TeaHouseTalkMainPanel.py#L1465) | Send feature-defined data for distribution to space participants. |
| [op_sync_players_info](../../../script/module/beast_v2/animal_comp/AnimalSyncComp.py#L88) | Request/supply player and beast synchronization context. |
| [op_sync_carrying_fantastic_beasts_info](../../../script/module/beast_v2/animal_comp/AnimalSyncComp.py#L67) | Synchronize the creature carried with the player. |
| [op_sync_holding_fantastic_beasts_info](../../../script/module/mmo/comp/MagicItemComp.py#L740) | Synchronize the creature held by the player. |
| [op_hide_player](../../../script/module/story_set/StorySetPreparePanel.py#L424) | Request hiding the player in the space. |
| [op_restore_hide_player](../../../script/module/story_set/StorySetPreparePanel.py#L625) | Restore the player's space visibility. |
| [op_update_player_room](../../../script/module/zoo/player/ZooAOIEntity.py#L28) | Report whether a player is inside the creature room. |
| [op_path_connect](../../../script/entities/DirectLinkProxy.py#L276) | Report connection-route and binding diagnostics to the space. |
| [op_enter_shop](../../../script/scene/wizard_scene/RoomLevelStreamLogic.py#L343) | Move into a sub-area/room with optional starting transform. |
| [op_switch_area](../../../script/scene/DanceScene.py#L669) **W** | Request a different area/line through the scene wrapper. |

### Invitations and joint actions

| Operation (send site) | Request intent |
| --- | --- |
| [op_agree_private_invite](../../../script/ui/comm_panel/NoticePanel.py#L1811) | Accept a private scene interaction invitation. |
| [op_disagree_private_invite](../../../script/ui/comm_panel/NoticePanel.py#L1813) | Reject a private scene interaction invitation. |
| [op_private_invite_other](../../../script/ui/tea_house/soul/TeaSkillPanel.py#L255) | Invite another player to a private interaction with extra context. |
| [op_answer_invite_action](../../../script/ui/comm_panel/NoticePanel.py#L1353) | Answer a joint-action invitation with a result code. |
| [op_invite_action](../../../script/scene/SceneBase.py#L6497) | Invite a player to the supplied joint action. |
| [op_cancel_invite_action](../../../script/ui/mmo/QuickEmotionPanel.py#L1517) | Cancel the pending joint-action invitation. |
| [op_try_invite_action](../../../script/ui/mmo/QuickEmotionPanel.py#L1518) | Request preparation/validation of a joint-action invitation. |
| [op_start_multi_action](../../../script/ui/mmo/QuickEmotionPanel.py#L365) | Start a configured multi-player action with participant context. |
| [op_npc_invite_player_multi_action](../../../script/module/anniversary_concert/AnniversaryConcertStage.py#L191) | Request an NPC-led joint action. |
| [op_general_agree_invite](../../../script/module/tea_house/SoulCtrl.py#L1022) | Accept a general interaction invitation. |
| [op_general_reject_invite](../../../script/module/tea_house/SoulCtrl.py#L1026) | Reject a general interaction invitation. |
| [op_general_cancel_invite](../../../script/scene/invite/prank/PrankStateMgr.py#L41) | Cancel a general interaction invitation. |
| [op_general_multi_agree_invite](../../../script/ui/yard/DormBtnObject.py#L171) | Accept a multi-player interaction invitation. |
| [op_general_multi_cancel_invite](../../../script/module/mmo_action/special/MMOQuickAction_3.py#L78) | Cancel a multi-player interaction invitation. |
| [op_general_multi_invite_other](../../../script/ui/dance/quick_action/TomWalkActionUtil.py#L327) | Invite another player to a multi-player action. |
| [op_general_multi_invite_update_target_extra_data](../../../script/module/mmo_action/special/MMOQuickAction_2.py#L156) | Update a target participant's extra action data. |
| [op_general_multi_leave_invite](../../../script/module/mmo_action/special/MMOQuickAction_3.py#L194) | Leave an ongoing multi-player invitation/action group. |
| [op_interrupt_action](../../../script/ui/tea_house/soul/SoulReadyPanel.py#L928) | Interrupt the current action with the supplied animation context. |
| [op_invite_double_broom](../../../script/scene/invite/doublebroom/DoubleBroomInviteTrigger.py#L145) | Invite a passenger or accept an invitation response for a shared broom. |
| [op_request_double_broom_ride](../../../script/scene/invite/doublebroom/DoubleBroomInviteQteComp.py#L186) | Ask another player for a broom ride. |
| [op_reject_double_broom_ride_request](../../../script/module/mmo/aoi/AOIComponent.py#L1598) | Reject a requested broom ride. |
| [op_notify_double_broom_stop](../../../script/scene/invite/doublebroom/DoubleBroomRideHandoff.py#L46) | Notify the peer/server that a shared broom ride ended or aborted. |
| [op_use_fool_item_to_player](../../../script/scene/invite/PrankInviteHandler.py#L78) | Use a prank item on a target player. |

### Chat, voice coordination and small groups

| Operation (send site) | Request intent |
| --- | --- |
| [op_send_chat_msg](../../../script/module/mmo/aoi/AOIComponent.py#L993) | Send serialized MMO Scene chat/presentation data. |
| [op_send_guild_chat_msg](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L232) | Send guild-activity chat through the space. |
| [op_query_all_players](../../../script/ui/chat/channel/ChannelMore.py#L1242) | Request a page of space participants for chat. |
| [op_join_space_stream](../../../script/module/tent/TentManager.py#L96) | Request scene voice-stream connection information. |
| [op_player_join_stream](../../../script/ui/chat/SpeakingComp.py#L165) | Request activity voice-stream admission/information. |
| [op_change_voice_state](../../../script/module/tent/TentManager.py#L100) | Publish speaker/microphone state. |
| [op_switch_voice_send](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L270) | Enable/disable a participant's voice transmission. |
| [op_create_chat_group](../../../script/module/mmo/managers/SceneChatGroupMgr.py#L199) | Create a local social/chat group with seats and extra settings. |
| [op_get_all_chat_group](../../../script/module/mmo/managers/SceneChatGroupMgr.py#L173) | Request current social/chat groups. |
| [op_get_group_enter_code](../../../script/module/mmo/managers/SceneChatGroupMgr.py#L216) | Request the current group's entry code. |
| [op_request_join_group](../../../script/module/mmo/managers/SceneChatGroupMgr.py#L233) | Apply to a group using its entry code and requested position. |
| [op_grant_chat_group_request](../../../script/module/mmo/managers/SceneChatGroupMgr.py#L265) | Accept or reject a group applicant. |
| [op_kick_group_player](../../../script/ui/picnic/PicnicSettingPanel.py#L208) | Remove a player from the group. |
| [op_on_add_group_partner](../../../script/module/mmo/managers/SceneChatGroupMgr.py#L408) | Add a partner/NPC to a group position. |
| [op_on_kick_group_partner](../../../script/ui/picnic/PicnicSettingPanel.py#L225) | Remove a partner/NPC from the group. |
| [op_update_group_extra_info](../../../script/module/mmo/managers/SceneChatGroupMgr.py#L269) | Update feature-specific group settings. |
| [op_update_group_position](../../../script/module/picnic/PicnicGroupableEntity.py#L275) | Update the group's placement/position information. |
| [op_group_trigger_scene_event](../../../script/module/picnic/PicnicBase.py#L824) | Trigger a configured shared event for a group. |

### Seating, meals and tea-house activity

| Operation (send site) | Request intent |
| --- | --- |
| [op_avt_use_scene_prop](../../../script/scene/mmo_scene/RestroomScene.py#L218) | Use a synchronized scene prop such as a seat. |
| [op_avt_change_seat](../../../script/ui/tea_house/soul/SoulReadyPanel.py#L964) | Exchange/change scene seats with another player. |
| [op_sit_down](../../../script/ui/yard/diy_interactive/chair_interactive.py#L77) | Request the specified dorm seat/bed. |
| [op_stand_up](../../../script/scene/YardScene.py#L490) | Leave the specified dorm seat/bed. |
| [op_sync_camera_action](../../../script/ui/yard/DormMagicPhotoPanel.py#L994) | Synchronize a dorm camera/pose action. |
| [op_enter_seat](../../../script/scene/mmo_scene/DinnerGreatHallScene.py#L865) | Enter a feast/meal seat. |
| [op_leave_seat](../../../script/scene/mmo_scene/DinnerGreatHallScene.py#L869) | Leave a feast/meal seat. |
| [op_order_meal](../../../script/ui/activity/WinterFeastOrderPanel.py#L216) | Order the selected meal/food type. |
| [op_eat_meal](../../../script/scene/mmo_scene/DinnerGreatHallScene.py#L703) | Request eating from a meal. |
| [op_eat_meal_finish](../../../script/scene/mmo_scene/DinnerGreatHallScene.py#L713) | Report completion of eating a meal item. |
| [op_enter_group_seat](../../../script/scene/mmo_scene/HogsmeadeThreeBroomsticks.py#L191) | Enter a pub table's group seat. |
| [op_leave_group_seat](../../../script/scene/mmo_scene/HogsmeadeThreeBroomsticks.py#L183) | Leave a pub table's group seat. |
| [op_query_group_seat](../../../script/scene/mmo_scene/HogsmeadeThreeBroomsticks.py#L82) | Query the player's pub table/seat assignment. |
| [op_select_game_play_type](../../../script/ui/minigame/MiniGamePreparePanel.py#L489) | Select the table group's minigame type. |
| [op_change_permissions_type](../../../script/ui/minigame/MiniGamePreparePanel.py#L596) | Change table/minigame participation permissions. |
| [op_customize_action](../../../script/ui/tea_house/soul/TeaCommandPanel.py#L374) | Perform a customized tea-house action. |
| [op_player_leave_teaparty](../../../script/ui/tea_house/soul/TeaHouseTalkMainPanel.py#L1104) | Leave the tea-party interaction. |
| [op_invite_table_service](../../../script/module/tea_house/SoulCtrl.py#L1015) | Invite a player to a tea-house table service. |
| [op_use_tea_skill](../../../script/ui/tea_house/soul/TeaSkillPanel.py#L243) | Use a tea-house skill on another participant. |

### Magical items, buffs and creatures

| Operation (send site) | Request intent |
| --- | --- |
| [op_call_item_mgr_method](../../../script/ui/tarot_card/TarotDivinationMainPanel.py#L161) | Forward a named operation to an item manager; see the nested-command catalog. |
| [op_call_extra_mgr_method](../../../script/scene/mmo_scene/DinnerGreatHallScene.py#L808) | Forward a named operation to an extra activity manager. |
| [op_call_space_comp_method](../../../script/ui/tea_house/soul/SoulReadyPanel.py#L609) | Forward a named operation to a server space component. |
| [op_add_buff_self](../../../script/comm/storyline/nodes/scene_nodes/SEquipPaoPaoNode.py#L45) | Request a buff on the local avatar. |
| [op_remove_buff_self](../../../script/comm/storyline/nodes/scene_nodes/SEquipPaoPaoNode.py#L41) | Request removal of a local-avatar buff. |
| [op_add_buff_other](../../../script/module/magic_joy/BubbleGumLogic.py#L121) | Request a buff on another avatar. |
| [op_remove_buff_other_player](../../../script/module/mmo/buff/MMOBuff19.py#L346) | Request removal of a buff from another player. |
| [op_crucible_make_laugh](../../../script/module/mmo/buff/MMOBuff20.py#L42) | Report/request cauldron laughter effects for listed players. |
| [op_use_gobstone](../../../script/ui/mmo/QuickEmotionPanel.py#L1562) | Create/activate a Gobstones interaction. |
| [op_cancel_use_gobstone](../../../script/ui/mmo/QuickEmotionPanel.py#L1556) | End the player's Gobstones interaction. |
| [op_apply_gobstone_battle](../../../script/ui/battle/qtenode/QTENode_1710.py#L100) | Apply to another player's Gobstones game. |
| [op_invite_gobstone_battle](../../../script/ui/battle/qtenode/QTENode_1711.py#L99) | Invite another participant to Gobstones. |
| [op_holding_pet](../../../script/ui/mmo/QuickEmotionPanel.py#L1597) | Enter a pet-game holding/interaction state. |
| [op_cancel_holding_pet](../../../script/ui/mmo/QuickEmotionPanel.py#L1591) | Leave the pet-game holding state. |
| [op_apply_pet_battle](../../../script/ui/battle/qtenode/QTENode_1401.py#L107) | Apply to a pet game of the supplied item type. |
| [op_invite_pet_battle](../../../script/ui/battle/qtenode/QTENode_1402.py#L102) | Invite a player to a pet game. |
| [op_use_tarotcard](../../../script/ui/mmo/QuickEmotionPanel.py#L1578) | Create/activate a tarot interaction. |
| [op_cancel_use_tarotcard](../../../script/ui/mmo/QuickEmotionPanel.py#L1569) | End the player's tarot interaction. |

### Seasonal activities, photos and instruments

| Operation (send site) | Request intent |
| --- | --- |
| [op_activity_egg](../../../script/module/mmo/player_state/MyPlayerStateIdle.py#L562) | Trigger a location/activity-specific easter egg. |
| [op_egg_invite_game](../../../script/ui/magic_item/GoldenSnitchTeamInvitePanel.py#L128) | Invite another player to the Golden Snitch game. |
| [op_egg_sure_invite](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchMiniGame.py#L82) | Accept a Golden Snitch invitation. |
| [op_egg_refuse](../../../script/module/mmo/aoi/AOIComponent.py#L1735) | Reject a Golden Snitch invitation. |
| [op_egg_kick_out](../../../script/ui/magic_item/GoldenSnitchPreparePanel.py#L168) | Remove a player from the Snitch preparation group. |
| [op_egg_player_leave_game](../../../script/ui/magic_item/GoldenSnitchPreparePanel.py#L58) | Leave the Snitch group/game. |
| [op_egg_start_snitch_game](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchMiniGame.py#L105) | Start the prepared Golden Snitch game. |
| [op_egg_snitch_move](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchLogic.py#L206) | Send the next Snitch position and speed. |
| [op_egg_catch_snitch](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchMiniGame.py#L126) | Report catching the Snitch. |
| [op_egg_player_trigger_christmas_tree](../../../script/module/mmo/entity/interactive_object/InteractEntityChristmasTree.py#L40) | Trigger the specified Christmas tree. |
| [op_egg_be_invite_photo](../../../script/ui/comm_panel/NoticePanel.py#L1562) | Accept/join the shared-photo invitation. |
| [op_egg_take_photo](../../../script/ui/group_photo/GroupPhotoCameraPanel.py#L200) | Submit completion/result of taking the shared photo. |
| [op_occupy_music_instrument](../../../script/module/mmo/comp/MusicInstrumentComp.py#L246) | Claim an instrument for playing. |
| [op_play_music_instrument](../../../script/ui/storeroom/StoreroomPianoPanel.py#L213) | Send a note press/release. |
| [op_leave_music_instrument](../../../script/module/mmo/comp/MusicInstrumentComp.py#L255) | Release an instrument. |
| [op_clean_garbage](../../../script/module/guild/GuildGarbageLogic.py#L56) | Remove a selected guild-room garbage object. |
| [op_init_halloween_room_item_list](../../../script/scene/mmo_scene/HalloweenRoomScene.py#L207) | Supply the room's initialized collection-object identifiers. |
| [op_pick_up_halloween_item](../../../script/scene/mmo_scene/HalloweenRoomScene.py#L191) | Collect a Halloween room item. |
| [op_get_halloween_reward](../../../script/scene/mmo_scene/HalloweenRoomScene.py#L196) | Request the Halloween collection reward. |
| [op_query_tent_people](../../../script/module/tent/TentManager.py#L303) | Request the current tent's occupants. |

### Exploration and guild-activity staging

| Operation (send site) | Request intent |
| --- | --- |
| [op_attack_monster](../../../script/module/mmo/entity/interactive_object/InteractiveObject6.py#L22) | Request interaction/combat with a scene monster. |
| [op_attack_player](../../../script/scene/mmo_scene/AzkabanScene.py#L212) | Request an attack on another scene player. |
| [op_open_box](../../../script/module/mmo/entity/interactive_object/InteractiveObject5.py#L13) | Open an exploration box. |
| [op_fetch_drop](../../../script/module/mmo/managers/DropItemMgr.py#L57) | Pick up an exploration drop. |
| [op_set_active_card](../../../script/ui/azkaban/AzkabanBagPanel.py#L206) | Set the activity's selected/active card. |
| [op_get_dragon_egg](../../../script/scene/mmo_scene/DragonEggRestroomScene.py#L342) | Request an egg of the selected type. |
| [op_recycle_egg](../../../script/scene/mmo_scene/DragonEggRestroomScene.py#L349) | Return/recycle a carried dragon egg. |
| [op_attack_battle](../../../script/ui/PVE/DragonEggChoosePanel.py#L185) | Join an attack on the selected running battle. |
| [op_open_battle](../../../script/ui/PVE/DragonResearchChoosePanel.py#L1777) | Open a battle for the selected map/activity target. |
| [op_enter_battle](../../../script/ui/PVE/DragonResearchChoosePanel.py#L1156) | Enter the selected map/controller's battle. |
| [op_member_ready](../../../script/ui/PVE/DragonResearchChoosePanel.py#L1142) | Mark the player ready in activity preparation. |
| [op_member_cancel_ready](../../../script/ui/PVE/DragonResearchChoosePanel.py#L1144) | Cancel that readiness. |
| [op_player_set_auto_fight](../../../script/ui/PVE/DragonResearchChoosePanel.py#L1257) | Set automatic fighting behavior for the activity. |
| [op_player_rest](../../../script/scene/mmo_scene/DragonEggRestroomScene.py#L1704) | Enter the activity's rest state. |
| [op_lost_rest](../../../script/scene/mmo_scene/DragonEggRestroomScene.py#L1691) | Leave the activity's rest state. |
| [op_gather_gve_guild](../../../script/ui/PVE/DragonEggBattlePanel2.py#L491) | Request guild PvE gathering. |
| [op_invite_to_guild_gve](../../../script/ui/PVE/DragonEggBattlePanel2.py#L171) | Invite a player to guild PvE. |
| [op_invite_to_guild_game](../../../script/module/mmo/aoi/AOIQuidditchComponent.py#L252) | Invite a player to the current guild activity. |
| [op_invite_enter_team](../../../script/scene/mmo_scene/DragonEggRestroomScene.py#L1545) | Invite a player to the activity team. |
| [op_accept_invite_enter_team](../../../script/scene/mmo_scene/DragonEggRestroomScene.py#L1279) | Accept an activity-team invitation. |
| [op_player_leave_team](../../../script/ui/PVE/DragonEggBattlePanel2.py#L1016) | Leave the activity team. |
| [op_query_player_damage_record](../../../script/ui/PVE/DragonEggChoosePanel2.py#L804) | Request the player's activity damage records. |
| [op_get_teamhand_buff](../../../script/scene/mmo_scene/DragonEggRestroomScene.py#L1597) | Request the team-assistance buff. |
| [op_team_invite_npc](../../../script/scene/mmo_scene/QuidditchPrepScene.py#L644) **W** | Invite a Quidditch staging NPC to the team via the scene wrapper. |

### Magic History quiz

| Operation (send site) | Request intent |
| --- | --- |
| [op_on_choose_answer](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L137) | Submit the selected quiz answer. |
| [op_on_discussion](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L141) | Send the quiz discussion/answer suggestion. |
| [op_model_loaded](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L194) | Report that the quiz participant's model is ready. |
| [op_send_battle_command](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L227) | Send a quiz/activity tactical command and positions. |
| [op_use_potion](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L243) | Use a quiz potion. |

### Dance scene wrappers

| Operation (send site) | Request intent |
| --- | --- |
| [op_ready_to_dance](../../../script/scene/DanceScene.py#L604) **W** | Report that the dance scene is ready. |
| [op_check_dance_with_npc](../../../script/scene/DanceScene.py#L2043) **W** | Request preparation/eligibility for dancing with an NPC. |
| [op_invite_npc_dance](../../../script/scene/DanceScene.py#L4647) **W** | Invite the selected NPC to dance. |
| [op_agree_to_dance](../../../script/scene/DanceScene.py#L3020) **W** | Accept a dance with timing and placement information. |
| [op_cancel_invite](../../../script/scene/DanceScene.py#L1455) **W** | Cancel a dance invitation. |
| [op_dismiss_my_partner](../../../script/ui/dance/DancePrivatePanel.py#L204) **W** | Dissolve the local player's private-room partnership. |
| [op_dismiss_player_partner](../../../script/ui/dance/DancePrivateRegisterPopup.py#L231) **W** | Dissolve the specified player's partnership. |
| [op_player_leave_dance_pos](../../../script/ui/dance/DanceBattleResultDataPanel.py#L1191) **W** | Leave the assigned dance position. |
| [op_choose_music](../../../script/ui/dance/DanceSelectSongPanel.py#L1427) **W** | Choose a dance song. |
| [op_get_optional_music](../../../script/ui/dance/DancePrivateSelectSongPopup.py#L94) **W** | Request private-room song choices. |
| [op_select_music](../../../script/ui/dance/DancePrivateSelectSongPopup.py#L227) **W** | Choose a private-room song and difficulty. |
| [op_choose_music_xml_done](../../../script/scene/DanceScene.py#L4708) **W** | Report completion of the song-selection cutscene. |
| [op_play_anim](../../../script/scene/DanceScene.py#L2881) **W** | Request a dance-scene animation. |
| [op_play_anim_complete](../../../script/ui/dance/DanceSelectSongPanel.py#L278) **W** | Report completion of the selected song's preparation animation. |
| [op_emotion_play](../../../script/ui/dance/ActionItem.py#L32) **W** | Play a dance-scene emotion/action. |
| [op_candle_set](../../../script/scene/DanceScene.py#L2885) **W** | Change a dance-room candle. |
| [op_frog_sing](../../../script/scene/DanceScene.py#L4429) **W** | Request a frog performance. |
| [op_player_camera_ready](../../../script/scene/DanceScene.py#L4521) **W** | Report camera readiness for the dance presentation. |
| [op_dance_game_hit](../../../script/ui/dance/DanceAction.py#L800) **W** | Submit note-hit timing/scoring information. |
| [op_dance_send_client_log](../../../script/ui/dance/GameDancingPanel.py#L1243) **W** | Send the client's dance input log. |
| [op_sync_aoi_players_info](../../../script/ui/dance/DanceScenePanel.py#L829) **W** | Request a refreshed dance-room participant snapshot. |
| [op_get_dance_room_rank](../../../script/ui/dance/DancePrivatePanel.py#L278) **W** | Request private-ball rankings. |
| [op_enter_next_round](../../../script/ui/dance/DancePrivatePanel.py#L662) **W** | Request the next private-ball round. |
| [op_eat_food](../../../script/ui/dance/MealItem.py#L144) **W** | Consume a dance-room food object. |
| [op_filepicker_upload_ready](../../../script/ui/dance/DanceMagicPhotoPanel.py#L127) **W** | Report readiness for the dance photo upload. |
| [op_dance_filepicker_upload_success](../../../script/scene/DanceScene.py#L4854) **W** | Submit the uploaded dance photo URL. |

### Diagnostics

| Operation (send site) | Request intent |
| --- | --- |
| [op_get_my_pos_dir](../../../script/ui/aoi/LineBalanceDebugPanel.py#L32) | Request the server's current player transform for diagnostics. |
| [op_get_space_info](../../../script/ui/aoi/LineBalanceDebugPanel.py#L31) | Request a diagnostic space snapshot. |
| [op_gm_display_aoi_info](../../../script/ui/gm_debug/DebugAOIProfileInfoPanel.py#L132) | Request detailed AOI debugging information. |
| [op_test](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L15) | Send a diagnostic test message. |

## Nested manager commands

These are **not additional top-level scene-operation names**. Preserve the outer operation, component/item selector, nested method and nested arguments.

| Outer operation | Arguments at the visible calls |
| --- | --- |
| `op_call_item_mgr_method` | `(nested_method, owner_or_item_id, nested_args, item_type)` |
| `op_call_extra_mgr_method` | `(manager_selector, nested_method, nested_args)` |
| `op_call_space_comp_method` | `(component_type, nested_method, nested_args)` |

### op_call_item_mgr_method

| Nested command (send site) | Request intent |
| --- | --- |
| [end_op_crucible](../../../script/module/mmo/player_state/PlayerStateMagicItemInteract.py#L32) | End the cauldron interaction. |
| [end_op_pumpkin](../../../script/module/magic_joy/MagicJoyManager.py#L405) | End the pumpkin interaction. |
| [end_op_snowman](../../../script/ui/activity/SnowmanObservePanel.py#L113) | End the snowman interaction. |
| [op_add_other_buff](../../../script/module/magic_joy/LuckyPuppetLogic.py#L183) | Apply the puppet interaction's buff to another player. |
| [op_answer_apply_tarot_game](../../../script/module/mmo/comp/TarotCardGameComp.py#L186) | Answer an application to join the tarot game. |
| [op_answer_invite_tarot_game](../../../script/ui/tarot_card/TarotDivinationMainPanel.py#L271) | Answer a tarot invitation. |
| [op_apply_tarot_game](../../../script/ui/battle/qtenode/QTENode_1712.py#L98) | Apply to join the owner's tarot game. |
| [op_cancel_cookie](../../../script/module/magic_joy/CookieActionComp.py#L524) | Leave the cookie interaction. |
| [op_cancel_dancing](../../../script/module/magic_joy/CookieActionComp.py#L527) | Cancel the cookie dance. |
| [op_control_other_player](../../../script/ui/magic_item/HearControllerSkillPanel.py#L360) | Send a mind-control item action and targets. |
| [op_crucible](../../../script/ui/battle/qtenode/QTENode_2024.py#L58) | Begin using the cauldron. |
| [op_enter_aircraft](../../../script/ui/battle/qtenode/QTENode_2025.py#L125) | Enter the aircraft interaction. |
| [op_enter_operation](../../../script/ui/battle/qtenode/QTENode_2025.py#L117) | Enter the magic-hat interaction. |
| [op_enter_tarot](../../../script/module/mmo/aoi/AOIComponent.py#L2177) | Enter the tarot game. |
| [op_exit_magic_hit_state](../../../script/module/mmo/buff/MMOBuff25.py#L199) | Report the end of the magic-hat hit state. |
| [op_exit_tarot](../../../script/ui/tarot_card/TarotDivinationMainPanel.py#L187) | Leave the tarot game. |
| [op_get_helmet](../../../script/module/magic_joy/BubbleGumLogic.py#L151) | Acquire a bubble helmet. |
| [op_interact](../../../script/ui/battle/qtenode/QTENode_2025.py#L176) | Perform the lucky-puppet interaction. |
| [op_invite_new_tarot_game](../../../script/ui/tarot_card/DivinationExplainResultPanel.py#L240) | Invite a participant to a new tarot game. |
| [op_join_aircraft](../../../script/module/magic_joy/AircraftActionComp.py#L145) | Join an aircraft interaction. |
| [op_join_multi_dance](../../../script/module/magic_joy/CookieActionComp.py#L204) | Join the cookie group dance. |
| [op_magic_item_fire](../../../script/ui/activity/MagicHatObservePanel.py#L253) | Fire the magic-hat item. |
| [op_magic_item_hit](../../../script/module/magic_joy/MagicHatLogic.py#L494) | Report the magic-hat target hit and hat context. |
| [op_magic_item_rotate](../../../script/ui/activity/MagicHatObservePanel.py#L175) | Update the magic-hat user's rotation. |
| [op_pumpkin](../../../script/ui/battle/qtenode/QTENode_2025.py#L93) | Begin the pumpkin interaction. |
| [op_pumpkin_be_scared_finish](../../../script/module/mmo/aoi/AOIComponent.py#L2201) | Acknowledge completion of a pumpkin scare reaction. |
| [op_pumpkin_hit](../../../script/module/magic_joy/SnowmanLogic.py#L243) | Report a projectile hit; the visible call uses the Snowman item type despite this name. |
| [op_pumpkin_scare](../../../script/module/magic_joy/MagicJoyManager.py#L404) | Trigger the pumpkin scare. |
| [op_quit_aircraft](../../../script/module/magic_joy/AircraftActionComp.py#L290) | Leave the aircraft interaction. |
| [op_quit_operation](../../../script/ui/activity/MagicHatObservePanel.py#L140) | Leave the magic-hat interaction. |
| [op_snowman](../../../script/ui/battle/qtenode/QTENode_2025.py#L102) | Begin the snowman interaction. |
| [op_snowman_fire](../../../script/ui/activity/SnowmanObservePanel.py#L238) | Fire a snowball. |
| [op_snowman_rotate](../../../script/ui/activity/SnowmanObservePanel.py#L158) | Update snowman aiming. |
| [op_start_dancing](../../../script/module/magic_joy/CookieActionComp.py#L521) | Start the cookie dance. |
| [op_sync_tarot_game](../../../script/ui/tarot_card/TarotDivinationMainPanel.py#L161) | Send tarot game-state data. |
| [op_unused_ghost_fire](../../../script/ui/magic_item/HearControllerSkillPanel.py#L458) | Stop using the mind-control item. |
| [op_use_cookie](../../../script/ui/battle/qtenode/QTENode_2025.py#L192) | Begin using the cookie item. |
| [op_use_ghost_fire](../../../script/ui/battle/qtenode/QTENode_2025.py#L143) | Begin using the mind-control item. |

### op_call_extra_mgr_method

| Nested command (send site) | Request intent |
| --- | --- |
| [gain_red_packet](../../../script/scene/mmo_scene/DinnerGreatHallScene.py#L808) | Claim a red-packet object for the selected activity phase. |
| [op_gain_meteor_piece](../../../script/scene/logic/caster_meteor/CastleMeteorSfx.py#L81) | Claim a particular meteor fragment. |

### op_call_space_comp_method

| Nested command (send site) | Request intent |
| --- | --- |
| [op_add_general_buff](../../../script/comm/storyline/nodes/scene_nodes/SAddMMOBuffNode.py#L40) | Add a general buff to listed participants. |
| [op_change_seat](../../../script/ui/tea_house/soul/SoulReadyPanel.py#L620) | Change the occupied scene seat. |
| [op_enter_seat](../../../script/ui/tea_house/soul/SoulReadyPanel.py#L600) | Enter the selected synchronized seat. |
| [op_leave_seat](../../../script/ui/tea_house/soul/SoulReadyPanel.py#L609) | Leave the current synchronized seat. |
| [op_pre_create_space_team](../../../script/module/mmo/team/SpaceTeamMgr.py#L20) | Prepare a space team. |
| [op_remove_general_buff](../../../script/module/mmo_action/special/MMOQuickAction_3.py#L24) | Remove a general buff from listed participants. |
| [op_sync_own_beast_info](../../../script/module/mmo/host_sync/MessageFactory.py#L125) | Send general beast synchronization updates, including group-interaction messages. |
| [op_sync_owner_beast_info](../../../script/module/mmo/host_sync/MessageFactory.py#L119) | Send the elected host's beast synchronization updates. |

## Server to client component handlers

The base component applies to all its subclasses unless overridden. The following groups list handler implementations, not disjoint wire namespaces. The same operation name in two subclasses may require different arguments; use the active scene/component to choose its schema. Entries are inferred receiver interfaces from code, not capture-confirmed events.

### Shared scene state and participants — AOIComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [op_sync_owner_beast_info_cb](../../../script/module/mmo/aoi/AOIComponent.py#L107) | Apply the host's beast updates on non-host clients through the host-sync receiver. |
| [op_sync_own_beast_info_cb](../../../script/module/mmo/aoi/AOIComponent.py#L111) | Apply general beast synchronization through the host-sync system, including on the host. |
| [elect_the_host_player_cb](../../../script/module/mmo/aoi/AOIComponent.py#L115) | Set the avatar elected as synchronization host. |
| [dispatch_host_rpc](../../../script/module/mmo/aoi/AOIComponent.py#L1035) | Forward a batch to the host synchronization system. |
| [receive_aoi_info](../../../script/module/mmo/aoi/AOIComponent.py#L1039) | Decode a packed AOI collector through the native per-entity update dispatcher. |
| [op_sync_players_info_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1043) | Forward player/beast information to the local AOI adapter. |
| [on_enter_my_aoi](../../../script/module/mmo/aoi/AOIComponent.py#L1197) | Cache the arriving character's information and create its nearby scene representation. |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOIComponent.py#L1312) | Remove a departing nearby character and notify scene listeners. |
| [sync_space_info](../../../script/module/mmo/aoi/AOIComponent.py#L1377) | Initialize shared state, apply route selection, mark space ready and send local position. |
| [sync_space_players_info_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1454) | Apply shared lighting information in the base implementation; subclasses extend this snapshot. |
| [update_scene_props](../../../script/module/mmo/aoi/AOIComponent.py#L1503) | Replace/cache synchronized object properties and notify each matching scene object. |
| [change_scene_seat](../../../script/module/mmo/aoi/AOIComponent.py#L1513) | Update seat properties and notify seat objects and seating listeners. |
| [set_pos_immediately](../../../script/module/mmo/aoi/AOIComponent.py#L1607) | Move the specified character immediately through the scene. |
| [sync_data_to_all_player](../../../script/module/mmo/aoi/AOIComponent.py#L1663) | Publish a player-tagged shared-data update to local listeners. |
| [update_player_space_info](../../../script/module/mmo/aoi/AOIComponent.py#L2328) | Apply each character's space information and refresh its interaction buttons. |
| [set_player_space_status](../../../script/module/mmo/aoi/AOIComponent.py#L1524) | Apply a character's scene activity status and refresh interaction prompts. |
| [reset_mmo_state_cd](../../../script/module/mmo/aoi/AOIComponent.py#L1337) | Decode action state and restart the corresponding local multi-character action. |
| [op_interrupt_action_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1204) | Play the supplied replacement animation for the specified character. |
| [sync_client_info](../../../script/module/mmo/aoi/AOIComponent.py#L1801) | Dispatch a visual-update mode: stop a joint animation, show a buff attack, or play a buff-acquisition effect. |
| [sync_firework_buff](../../../script/module/mmo/aoi/AOIComponent.py#L635) | Add a timed firework effect through the firework manager. |
| [sync_fireworks](../../../script/module/mmo/aoi/AOIComponent.py#L1601) | Play the supplied fireworks in the castle scene. |
| [set_light_status](../../../script/module/mmo/aoi/AOIComponent.py#L1723) | Apply shared lighting and the responsible player's item state. |
| [receive_space_info](../../../script/module/mmo/aoi/AOIComponent.py#L1325) | Display a space diagnostic snapshot in the line-debug panel. |
| [receive_my_pos_dir](../../../script/module/mmo/aoi/AOIComponent.py#L1331) | Display the server's player transform in the line-debug panel. |
| [gm_display_aoi_info_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2392) | Convert supplied diagnostic data for AOI profiling; debug-only handler. |
| [space_add_tween_tips](../../../script/module/mmo/aoi/AOIComponent.py#L1369) | Resolve a localized system message and display it. |
| [tips_to_client](../../../script/module/mmo/aoi/AOIComponent.py#L1611) | Format and display a localized message with replacement parameters. |
| [tips_to_client_debug](../../../script/module/mmo/aoi/AOIComponent.py#L1636) | Display a debug notification. |

### Chat, voice coordination and groups — AOIComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [receive_chat_msg](../../../script/module/mmo/aoi/AOIComponent.py#L1046) | Decode scene chat and deliver text, bubbles or associated scene actions. |
| [query_all_players_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1374) | Publish the returned channel-player list. |
| [get_all_chat_group_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1212) | Publish the scene's chat-group snapshot. |
| [create_chat_group_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1215) | Report chat-group creation and its entry code. |
| [get_group_enter_code_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1218) | Report the requested group entry code. |
| [request_join_group_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1221) | Report the result of a group-join request. |
| [grant_chat_group_request_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1224) | Report handling of a player's join request. |
| [leave_chat_group_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1227) | Report leaving a chat group. |
| [kick_group_player_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1230) | Report removal from a chat group. |
| [get_chat_group_request](../../../script/module/mmo/aoi/AOIComponent.py#L1233) | Notify local listeners of an applicant and requested position. |
| [enter_chat_group_notify](../../../script/module/mmo/aoi/AOIComponent.py#L1236) | Notify the client of its group and position. |
| [receive_chat_group_notice](../../../script/module/mmo/aoi/AOIComponent.py#L1239) | Publish a group notice/update. |
| [create_space_team_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1242) | Report space-team creation and entry code. |
| [op_pre_create_team_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1246) | Report preparation of a space team. |
| [op_apply_join_space_team_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1249) | Declared join-application result handler; currently no action. |
| [new_apply_join_space_team](../../../script/module/mmo/aoi/AOIComponent.py#L1252) | Notify the client of a new team applicant. |
| [op_join_space_team_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1256) | Declared team-join result handler; currently no action. |
| [op_leave_space_team_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1259) | Declared team-leave result handler; currently no action. |
| [space_team_notice](../../../script/module/mmo/aoi/AOIComponent.py#L1262) | Publish a space-team notice. |
| [sync_other_voice_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1420) | Initialize voice participant mappings and speaker/microphone indicators. |
| [op_change_voice_state_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1430) | Update a participant's speaker/microphone state and voice identifier. |
| [update_voice_eid](../../../script/module/mmo/aoi/AOIComponent.py#L1450) | Publish a player's updated voice-stream identifier. |
| [op_join_space_stream_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1769) | Parse voice-service connection information and hand it to the voice subsystem. |

### Invitations and shared actions — AOIComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [general_invite_set_player_space_status](../../../script/module/mmo/aoi/AOIComponent.py#L1529) | Publish invitation-related player status and extra data. |
| [general_multi_invite_update_extra_data](../../../script/module/mmo/aoi/AOIComponent.py#L1534) | Publish additional state for a multi-player invitation/action. |
| [notify_double_broom_stop](../../../script/module/mmo/aoi/AOIComponent.py#L1537) | End the local driver/passenger ride after a server notification. |
| [sync_double_broom_pos](../../../script/module/mmo/aoi/AOIComponent.py#L1552) | Cache the received shared-broom position and rotation. |
| [notify_double_broom_ride_request](../../../script/module/mmo/aoi/AOIComponent.py#L1555) | Present a request to ride the local player's broom. |
| [receive_invite_action](../../../script/module/mmo/aoi/AOIComponent.py#L1642) | Present an invitation to perform a shared action. |
| [receive_invite_action_reply](../../../script/module/mmo/aoi/AOIComponent.py#L1645) | Handle a shared-action refusal or timeout. |
| [on_get_private_invite](../../../script/module/mmo/aoi/AOIComponent.py#L2409) | Resolve inviter information and present the appropriate private invitation. |
| [on_disagree_private_invite](../../../script/module/mmo/aoi/AOIComponent.py#L2472) | Display the private-invitation rejection notice. |
| [on_agree_private_invite](../../../script/module/mmo/aoi/AOIComponent.py#L2475) | Continue the relevant private interaction, seat change or assisted chat. |
| [notify_change_seat](../../../script/module/mmo/aoi/AOIComponent.py#L2486) | Log a seat-change notification; no state change in this implementation. |

### Seasonal activities and instruments — AOIComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [notify_christmas_tree](../../../script/module/mmo/aoi/AOIComponent.py#L1656) | Update the stars/lights on synchronized Christmas trees. |
| [sync_op_activity_egg](../../../script/module/mmo/aoi/AOIComponent.py#L1667) | Apply a seasonal activity interaction; base implementation handles winter-egg animation. |
| [sync_winter_egg_trembling](../../../script/module/mmo/aoi/AOIComponent.py#L1716) | Play the specified winter-egg trembling behavior for a character. |
| [sync_iced](../../../script/module/mmo/aoi/AOIComponent.py#L1719) | Update the visibility of frost on the relevant staircase. |
| [get_snitch_invite](../../../script/module/mmo/aoi/AOIComponent.py#L1727) | Present a Golden Snitch minigame invitation and send the player's response. |
| [create_snitch_game](../../../script/module/mmo/aoi/AOIComponent.py#L1761) | Open the Golden Snitch preparation panel. |
| [snitch_game_join_snitch_game](../../../script/module/mmo/aoi/AOIComponent.py#L1764) | Open Snitch preparation as the invited participant with the supplied host. |
| [play_music_instrument_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1792) | Apply a note press/release to an occupied instrument. |
| [occupy_music_instrument_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1795) | Attach a character to an instrument. |
| [leave_music_instrument_cb](../../../script/module/mmo/aoi/AOIComponent.py#L1798) | Release a character's instrument occupancy. |
| [new_year_photo](../../../script/module/mmo/aoi/AOIComponent.py#L1812) | Open the invited participant's shared-photo UI with the deadline. |
| [add_photo_friend](../../../script/module/mmo/aoi/AOIComponent.py#L1829) | Add a participant to the shared-photo activity. |
| [end_new_year_photo](../../../script/module/mmo/aoi/AOIComponent.py#L1834) | Complete the photo activity and pass its result/image URL to the UI. |

### Personal-space objects and magical items — AOIComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [sync_store_info](../../../script/module/mmo/aoi/AOIComponent.py#L1460) | Publish personal-space store information. |
| [sync_herb_info](../../../script/module/mmo/aoi/AOIComponent.py#L1463) | Apply plant growth/watering state and rebuild changed decoration models. |
| [herbal_sync_plants_to_space](../../../script/module/mmo/aoi/AOIComponent.py#L1489) | Publish a plant snapshot or update for the current space. |
| [herbal_delete_plants](../../../script/module/mmo/aoi/AOIComponent.py#L1493) | Publish removal of the specified plants. |
| [cook_sync_data_to_space](../../../script/module/mmo/aoi/AOIComponent.py#L1496) | Update the other space's cooking pipeline state. |
| [sync_easter_egg](../../../script/module/mmo/aoi/AOIComponent.py#L1499) | Publish personal-space easter-egg information. |
| [on_enter_sync_item](../../../script/module/mmo/aoi/AOIComponent.py#L1955) | Initialize synchronized magical items and associated game/team data by item type. |
| [sync_red_packet_light](../../../script/module/mmo/aoi/AOIComponent.py#L1976) | Update a lantern/red-packet item's data. |
| [space_cancel_use_item](../../../script/module/mmo/aoi/AOIComponent.py#L1982) | Remove a synchronized lantern, cauldron, tarot item or other magical item. |
| [sync_magic_info](../../../script/module/mmo/aoi/AOIComponent.py#L1993) | Update a magical item's state and relevant character effects. |
| [sync_gobstone_info](../../../script/module/mmo/aoi/AOIComponent.py#L2012) | Update a Gobstones session/team and its invitation prompt. |
| [gobstone_cancel_use_item](../../../script/module/mmo/aoi/AOIComponent.py#L2020) | Remove a Gobstones session/team. |
| [sync_pet_info](../../../script/module/mmo/aoi/AOIComponent.py#L2024) | Update a pet-game session/team and invitation prompt. |
| [pet_cancel_use_item](../../../script/module/mmo/aoi/AOIComponent.py#L2033) | Remove a pet-game session/team. |
| [op_pumpkin_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2038) | Begin pumpkin-item interaction animation. |
| [op_snowman_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2041) | Begin snowman-item interaction. |
| [op_snowman_fire_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2046) | Play a snowball attack. |
| [end_op_snowman_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2051) | Update item data and end snowman interaction. |
| [op_snowman_rotate_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2058) | Apply snowman aiming/rotation. |
| [op_enter_operation_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2063) | Begin magic-hat interaction. |
| [op_magic_item_fire_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2067) | Play a magic-hat attack. |
| [op_quit_operation_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2071) | Update item data and end magic-hat interaction. |
| [op_magic_item_rotate_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2076) | Update the magic-hat user's rotation. |
| [op_magic_item_hit_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2080) | Play hit feedback for the magic-hat participants. |
| [op_exit_magic_hit_state_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2093) | Declared end-of-hit-state callback; currently no action. |
| [op_join_aircraft_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2096) | Add a player to the magical aircraft interaction. |
| [op_quit_aircraft_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2101) | Remove a player from the aircraft interaction. |
| [op_enter_aircraft_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2106) | Enter the aircraft interaction state. |
| [op_use_cookie_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2110) | Enter the cookie-item interaction. |
| [op_cancel_cookie_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2115) | Leave the cookie-item interaction. |
| [op_start_dancing_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2120) | Start cookie-related dancing with the supplied participants and transforms. |
| [op_join_multi_dance_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2125) | Add a player to the cookie-related group dance. |
| [op_cancel_dancing_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2130) | Cancel the cookie-related dance. |
| [op_enter_tarot_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2135) | Update tarot participants and open/restart the tarot UI. |
| [op_apply_tarot_game_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2159) | Deliver an application to join a tarot game. |
| [op_invite_new_tarot_game_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2164) | Display an invitation to a new tarot game. |
| [op_exit_tarot_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2167) | Remove a tarot participant and update the UI. |
| [op_sync_tarot_game_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2172) | Publish the tarot game's state update. |
| [op_answer_apply_tarot_game_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2176) | Continue an accepted application by sending the nested item command to enter tarot. |
| [op_answer_invite_tarot_game_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2179) | Process acceptance/refusal of a tarot invitation and update participants/UI. |
| [be_pumpkin_scared_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2197) | Apply the pumpkin scare reaction and acknowledge completion. |
| [pumpkin_scare_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2204) | Play pumpkin scare behavior for the affected characters. |
| [end_op_pumpkin_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2214) | Update pumpkin data and end the interaction. |
| [end_op_crucible_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2220) | Play the cauldron completion smoke effect. |
| [op_crucible_make_laugh_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2231) | Play cauldron success/laughter reactions for the listed players. |
| [op_use_ghost_fire_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2250) | Update the mind-control item and begin its interaction. |
| [op_unused_ghost_fire_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2257) | Update the mind-control item and end its interaction. |
| [op_control_other_player_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2264) | Apply a mind-control item's action to the target player. |
| [op_lucky_puppet_interact_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2269) | Update the lucky puppet and show the interaction result. |
| [op_get_helmet_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2284) | Declared bubble-helmet acquisition callback; currently no action (buff update is separate). |
| [op_on_basic_expired_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2293) | Update bubble-gum item state when its basic effect expires. |
| [op_cast_spell_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2301) | Update bubble-gum item state after a spell. |
| [op_bubble_cast_spell_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2310) | Apply the broadcast bubble-gum spell effect to caster/target. |
| [op_quit_helmet_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2320) | Declared bubble-helmet exit callback; currently no action. |
| [notify_gobstone_invite_cb](../../../script/module/mmo/aoi/AOIComponent.py#L2335) | Present the invitation described by the supplied Gobstones interaction data. |

### Azkaban exploration — AOIAzkabanComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L25) | Remove the character and notify the activity that the player left. |
| [sync_space_info](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L29) | Extend initial synchronization with boxes, monsters and item drops. |
| [update_box_object](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L38) | Create/update boxes and remove those already collected. |
| [update_monster_object](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L51) | Create/update live monsters and remove dead ones. |
| [sync_remove_box](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L64) | Remove a particular box object. |
| [sync_bag_info](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L67) | Replace the scene's temporary bag state. |
| [sync_add_card](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L70) | Add received card data to the scene. |
| [sync_add_echo](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L73) | Pass echo data to the scene; this implementation calls `sync_add_card`. |
| [sync_actived_cards](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L76) | Update the activity's selected/active cards. |
| [sync_add_drops](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L79) | Spawn received item drops. |
| [remove_drop_item](../../../script/module/mmo/aoi/AOIAzkabanComponent.py#L82) | Remove a collected/expired drop. |

### Castle and tents — AOICastleComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [sync_meteor](../../../script/module/mmo/aoi/AOICastleComponent.py#L25) | Create/update meteor activity logic from status and unit positions. |
| [op_gain_meteor_piece_cb](../../../script/module/mmo/aoi/AOICastleComponent.py#L35) | Notify the client that a meteor fragment was obtained. |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOICastleComponent.py#L39) | Remove a nearby character and discard any queued creation for it. |
| [leave_tent_space](../../../script/module/mmo/aoi/AOICastleComponent.py#L111) | Log a tent-departure notification; no state change in this implementation. |
| [update_tent_space_info](../../../script/module/mmo/aoi/AOICastleComponent.py#L114) | Update the current tent's state through the tent manager. |
| [get_tent_people](../../../script/module/mmo/aoi/AOICastleComponent.py#L119) | Deliver the returned tent occupant list. |

### Custom rooms — AOICustomRoomComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [on_enter_my_aoi](../../../script/module/mmo/aoi/AOICustomRoomComponent.py#L4) | Add a nearby character and notify the custom-room activity. |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOICustomRoomComponent.py#L8) | Remove a nearby character and notify the custom-room activity. |

### Dormitory — AOIDormComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [on_enter_my_aoi](../../../script/module/mmo/aoi/AOIDormComponent.py#L35) | Create/reuse a dorm occupant and restore their seating state and AOI adapter. |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOIDormComponent.py#L110) | Remove the departing dorm entity. |
| [sit_down_cb](../../../script/module/mmo/aoi/AOIDormComponent.py#L114) | Apply seating/bed occupancy or show the returned error. |
| [stand_up_cb](../../../script/module/mmo/aoi/AOIDormComponent.py#L161) | Release seating/bed occupancy or show the returned error. |
| [sync_online_state](../../../script/module/mmo/aoi/AOIDormComponent.py#L149) | Update dorm occupants' online-dependent bed animations. |
| [sync_dorm_space_data](../../../script/module/mmo/aoi/AOIDormComponent.py#L195) | Log the supplied dorm data; no state change in this implementation. |
| [sync_camera_action_cb](../../../script/module/mmo/aoi/AOIDormComponent.py#L198) | Play the requested avatar camera/pose action. |

### Dragon-egg and guild PvE staging — AOIDragonEggComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [sync_battle_room_change](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L7) | Update the list/state of available battle rooms. |
| [sync_egg_waiting_num](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L11) | Update waiting egg counts. |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L18) | Remove a character and notify the activity of departure. |
| [get_dragon_egg_cb](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L22) | Deliver the egg-acquisition result and egg type. |
| [sync_game_total_score](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L25) | Update the activity's total score. |
| [player_add_score](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L28) | Show the player's egg-score gain. |
| [update_dragon_battle](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L39) | Update the current dragon battle identifier. |
| [dragon_message_change](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L42) | Cache changed dragon activity information and notify listeners. |
| [update_game_state](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L46) | Update the activity phase and its associated data. |
| [game_reward](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L49) | Open the dragon-egg result/ranking panel. |
| [update_attack_cd](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L54) | Store and display the next attack time. |
| [update_game_player_num](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L60) | Update the player count and notify listeners. |
| [player_join_stream_cb](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L68) | Hand voice-stream setup information to the voice subsystem. |
| [dragon_leave_battle](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L72) | Notify the scene of leaving a dragon battle with the supplied buff. |
| [update_all_gather_player_info](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L75) | Cache gathered players/guild information and refresh the gathering UI. |
| [update_mgr_game_info](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L86) | Update activity rank/open-access management settings. |
| [sync_avatar_team_map](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L98) | Update the avatar-to-team mapping. |
| [invite_enter_team](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L102) | Present an invitation to join the activity team. |
| [apply_enter_team](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L116) | Declared team-application callback; currently no action. |
| [update_team_info](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L119) | Replace the local activity team state. |
| [sync_boss_info](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L123) | Update primary boss state. |
| [sync_branch_boss_info](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L127) | Update branch-boss state. |
| [sync_gve_level](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L131) | Update the guild PvE level. |
| [sync_level_record_map](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L135) | Update per-level progress/records. |
| [sync_daily_level_list](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L139) | Update available daily levels. |
| [sync_top_three_playerd](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L143) | Update the top-three-player display; spelling preserved from source. |
| [sync_challenge_boss_times](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L147) | Update remaining/recorded boss-challenge counts. |
| [sync_pass_buff_list](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L151) | Update buffs earned through cleared stages. |
| [query_player_damage_record_cb](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L155) | Populate personal damage records in the ranking UI. |
| [get_teamhand_buff_cb](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L159) | Refresh the team buff display and show a newly acquired buff. |
| [sync_teamhand_info](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L167) | Log the supplied team-assistance data; no state change in this implementation. |
| [sync_endless_level](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L170) | Update endless-mode progress. |
| [sync_buff_add_log](../../../script/module/mmo/aoi/AOIDragonEggComponent.py#L174) | Update the activity's buff acquisition log. |

### Great Hall feast — AOIGreatHallComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [sync_status](../../../script/module/mmo/aoi/AOIGreatHallComponent.py#L8) | Update the feast phase/status. |
| [sync_red_packet](../../../script/module/mmo/aoi/AOIGreatHallComponent.py#L14) | Update red-packet phase and remaining quantity. |
| [sync_all_meals](../../../script/module/mmo/aoi/AOIGreatHallComponent.py#L18) | Initialize meals, seats, end time and status. |
| [sync_change_meal](../../../script/module/mmo/aoi/AOIGreatHallComponent.py#L22) | Update one meal's food, portions and unlimited flag. |
| [start_refresh_meals](../../../script/module/mmo/aoi/AOIGreatHallComponent.py#L26) | Begin a meal refresh with the supplied information. |
| [op_eat_meal_cb](../../../script/module/mmo/aoi/AOIGreatHallComponent.py#L29) | Apply the result of attempting to eat a meal. |
| [notify_enter_seat](../../../script/module/mmo/aoi/AOIGreatHallComponent.py#L33) | Place a player in a meal's seat. |
| [notify_leave_seat](../../../script/module/mmo/aoi/AOIGreatHallComponent.py#L37) | Remove a player from a meal's seat. |

### Guild meeting room — AOIGuildComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [update_meeting_enter_player](../../../script/module/mmo/aoi/AOIGuildComponent.py#L29) | Store meeting participant information and membership. |
| [sync_all_garbages](../../../script/module/mmo/aoi/AOIGuildComponent.py#L32) | Publish the full room-garbage snapshot. |
| [add_garbages](../../../script/module/mmo/aoi/AOIGuildComponent.py#L36) | Publish added garbage objects. |
| [remove_garbages](../../../script/module/mmo/aoi/AOIGuildComponent.py#L40) | Publish removal of a garbage object by a player. |

### Halloween feast — AOIHalloweenGreatHallComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [sync_all_meals](../../../script/module/mmo/aoi/AOIHalloweenGreatHallComponent.py#L7) | Initialize Halloween meals, remaining portions and pre-end state. |
| [pre_end](../../../script/module/mmo/aoi/AOIHalloweenGreatHallComponent.py#L19) | Set the feast's pre-end state. |
| [sync_change_meal](../../../script/module/mmo/aoi/AOIHalloweenGreatHallComponent.py#L22) | Change a meal's type/remaining portions and reset its eaten state. |
| [op_eat_meal_cb](../../../script/module/mmo/aoi/AOIHalloweenGreatHallComponent.py#L29) | Apply an eating result and associated rewards/animation. |
| [notify_enter_seat](../../../script/module/mmo/aoi/AOIHalloweenGreatHallComponent.py#L38) | Apply another player's seat entry. |
| [notify_leave_seat](../../../script/module/mmo/aoi/AOIHalloweenGreatHallComponent.py#L44) | Apply another player's seat departure. |
| [sync_eat_meal](../../../script/module/mmo/aoi/AOIHalloweenGreatHallComponent.py#L50) | Play another player's eating action. |

### Halloween collection room — AOIHalloweenRoomComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [get_halloween_room_info_cb](../../../script/module/mmo/aoi/AOIHalloweenRoomComponent.py#L8) | Initialize collection targets, room state, timing, occupants and reward status. |
| [halloween_reward_stage](../../../script/module/mmo/aoi/AOIHalloweenRoomComponent.py#L21) | Switch to the reward stage with its deadline. |
| [kick_out_halloween](../../../script/module/mmo/aoi/AOIHalloweenRoomComponent.py#L25) | Leave the activity and enter the castle. |
| [sync_item_cb](../../../script/module/mmo/aoi/AOIHalloweenRoomComponent.py#L29) | Update the collected-item list. |
| [sync_player_num_cb](../../../script/module/mmo/aoi/AOIHalloweenRoomComponent.py#L33) | Update the room's player count. |

### Hogsmeade — AOIHogsmeadeComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [sync_op_activity_egg](../../../script/module/mmo/aoi/AOIHogsmeadeComponent.py#L122) | Apply the Hogsmeade dance-festival easter-egg interaction. |

### Lake exploration — AOILakeComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOILakeComponent.py#L33) | Remove the character and cancel any queued lazy creation for its UID. |

### Quidditch staging — AOIQuidditchComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [enter_guild_quidditch](../../../script/module/mmo/aoi/AOIQuidditchComponent.py#L167) | Initialize gathering time, area state, robots, scores and head information. |
| [sync_robot_team_info](../../../script/module/mmo/aoi/AOIQuidditchComponent.py#L187) | Update an NPC's team-membership status. |
| [sync_area_state_change](../../../script/module/mmo/aoi/AOIQuidditchComponent.py#L194) | Apply a gathering-area state change. |
| [receive_aoi_info](../../../script/module/mmo/aoi/AOIQuidditchComponent.py#L205) | Decode the native AOI collector through the local player's adapter. |
| [update_all_gather_player_info](../../../script/module/mmo/aoi/AOIQuidditchComponent.py#L243) | Cache gathered players/guilds and refresh the gathering UI. |
| [update_game_state](../../../script/module/mmo/aoi/AOIQuidditchComponent.py#L254) | Apply the activity phase and countdown. |
| [update_mgr_game_info](../../../script/module/mmo/aoi/AOIQuidditchComponent.py#L262) | Update rank and public-entry settings. |
| [update_guild_score_rank](../../../script/module/mmo/aoi/AOIQuidditchComponent.py#L274) | Update guild score rankings and player head information. |

### House common rooms — AOIRestroomComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [sync_space_info](../../../script/module/mmo/aoi/AOIRestroomComponent.py#L24) | Apply initial shared state and initialize the player's position. |
| [on_enter_my_aoi](../../../script/module/mmo/aoi/AOIRestroomComponent.py#L30) | Add a real player and rebalance the number of local dummy characters. |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOIRestroomComponent.py#L37) | Remove a real player and rebalance local dummies. |

### Tea-house interactions — AOITeaHouseComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [notify_other_enter_space](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L36) | Declared participant-entry callback; currently no action. |
| [notify_enter_seat](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L39) | Declared generic tea-house seat-entry callback; currently no action. |
| [notify_leave_seat](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L42) | Declared generic tea-house seat-leave callback; currently no action. |
| [op_order_tea_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L45) | Update tea selection and play order/drinking presentation. |
| [op_enter_tea_seat_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L58) | Apply a player's tea-seat entry. |
| [op_leave_tea_seat_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L65) | Apply a player's tea-seat departure and update the local interaction. |
| [op_buy_tea_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L78) | Declared tea-purchase result callback; currently no action. |
| [op_customize_action_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L81) | Play the specified customized tea-house action. |
| [player_join_stream_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L102) | Hand voice-stream setup information to local listeners. |
| [receive_chat_msg](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L106) | Decode tea-house chat with team/anonymous-chat presentation rules. |
| [on_enter_my_aoi](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L134) | Create/update a tea-house participant while preserving cached tea-party information. |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L151) | Remove a participant and update the result panel. |
| [teaparty_party_game_start_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L190) | Start the selected table minigame. |
| [teaparty_party_game_stop_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L195) | Stop and destroy the current table minigame. |
| [teaparty_game_stage_enter_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L199) | Enter a named minigame stage with its state. |
| [teaparty_game_stage_leave_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L205) | Leave a named minigame stage with its results. |
| [teaparty_game_stage_add_score_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L210) | Update participant and final stage scores. |
| [on_use_table_service](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L214) | Run the requested tea-house table service. |
| [resync_teaparty_info](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L218) | Restore the tea-house scene from recovery information. |
| [op_use_tea_skill_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L222) | Apply a tea skill's result/cooldown to the acting side. |
| [op_use_tea_skill_cb_to_target](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L227) | Apply the corresponding tea-skill effect to its target. |
| [teaparty_assist_leave_cb](../../../script/module/mmo/aoi/AOITeaHouseComponent.py#L232) | End an assisting participant's tea-house interaction. |

### Pub tables and minigame groups — AOIThreeBroomsticksComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [sync_all_groups](../../../script/module/mmo/aoi/AOIThreeBroomsticksComponent.py#L11) | Synchronize occupied tables, seats and group membership. |
| [op_query_group_seat_cb](../../../script/module/mmo/aoi/AOIThreeBroomsticksComponent.py#L62) | Apply the returned table/seat assignment and mark the snapshot received. |
| [notify_enter_group_seat](../../../script/module/mmo/aoi/AOIThreeBroomsticksComponent.py#L81) | Seat a player and update table state and leader marker. |
| [notify_leave_seat](../../../script/module/mmo/aoi/AOIThreeBroomsticksComponent.py#L106) | Release a seat and update group and character indicators. |
| [notify_group_info](../../../script/module/mmo/aoi/AOIThreeBroomsticksComponent.py#L122) | Update table-group state and open/close the minigame preparation UI. |
| [notify_player_leave_seat](../../../script/module/mmo/aoi/AOIThreeBroomsticksComponent.py#L140) | End the local player's sitting state. |

### World-boss staging — AOIWorldBossComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [sync_game_total_score](../../../script/module/mmo/aoi/AOIWorldBossComponent.py#L8) | Update the activity total score. |
| [update_game_state](../../../script/module/mmo/aoi/AOIWorldBossComponent.py#L11) | Apply the world-boss activity phase, end time and extra state. |
| [sync_boss_info](../../../script/module/mmo/aoi/AOIWorldBossComponent.py#L14) | Update boss state, participating teams and participant count. |
| [world_boss_chat_cb](../../../script/module/mmo/aoi/AOIWorldBossComponent.py#L17) | Deliver world-boss chat to the scene. |
| [sync_raid_msg](../../../script/module/mmo/aoi/AOIWorldBossComponent.py#L20) | Apply a raid notification/update. |

### User-created exploration rooms — WizardAOIComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [sync_space_info](../../../script/module/mmo/aoi/WizardAOIComponent.py#L7) | Apply initial shared state and the current room level's configured birth position. |

### Creature/personal room — ZooAOIComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [op_update_player_room_cb](../../../script/module/mmo/aoi/ZooAOIComponent.py#L8) | Update whether a player is inside the room and refresh visibility. |
| [notify_beast_produce_reward](../../../script/module/mmo/aoi/ZooAOIComponent.py#L24) | Notify the creature system that a production reward is available. |

### Dance rooms and shared dance activity — AOIDanceComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [update_object_nt](../../../script/module/mmo/aoi/AOIDanceComponent.py#L34) | Publish object changes to the dance scene's object-management listeners. |
| [sync_activity_data](../../../script/module/mmo/aoi/AOIDanceComponent.py#L38) | Update available activity dance counts. |
| [suggest_choose_music](../../../script/module/mmo/aoi/AOIDanceComponent.py#L42) | Suggest a song in the song-selection UI. |
| [check_dance_with_npc_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L46) | Deliver NPC dance eligibility/preparation result. |
| [reconnect_update_music_info](../../../script/module/mmo/aoi/AOIDanceComponent.py#L50) | Restore dance session, partner, positioning and song selection after reconnect. |
| [sync_unit_pos](../../../script/module/mmo/aoi/AOIDanceComponent.py#L58) | Apply a scene unit's synchronized position. |
| [query_dance_scene_member_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L65) | Publish the room's dancer list. |
| [dance_game_hit_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L68) | Publish a human player's note-hit/combo result. |
| [npc_dance_game_hit_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L72) | Publish an NPC's note-hit/combo result. |
| [set_player_list_dancing_status](../../../script/module/mmo/aoi/AOIDanceComponent.py#L75) | Set dance status for the listed avatars. |
| [sync_space_players_info_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L116) | Restore dance partner mappings and player snapshot context. |
| [dance_scene_init_info](../../../script/module/mmo/aoi/AOIDanceComponent.py#L172) | Initialize dance theme, participants, candles, stage, timing, music and activity data. |
| [get_optional_music_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L254) | Populate the private-room song choices. |
| [select_music_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L258) | Apply the chosen song/difficulty to room state and UI. |
| [update_player_num](../../../script/module/mmo/aoi/AOIDanceComponent.py#L268) | Update dancer and spectator counts. |
| [sync_space_players_num](../../../script/module/mmo/aoi/AOIDanceComponent.py#L280) | Update the displayed space population. |
| [candle_set_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L286) | Update a candle's state and responsible player. |
| [dance_great_effect](../../../script/module/mmo/aoi/AOIDanceComponent.py#L290) | Trigger a player's successful-dance visual effect. |
| [change_face_radian](../../../script/module/mmo/aoi/AOIDanceComponent.py#L294) | Rotate the specified scene unit. |
| [receive_chat_msg](../../../script/module/mmo/aoi/AOIDanceComponent.py#L300) | Decode and deliver dance-room chat. |
| [play_unit_anim](../../../script/module/mmo/aoi/AOIDanceComponent.py#L308) | Play a requested animation/list on a scene unit. |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOIDanceComponent.py#L420) | Remove a dance-scene unit and update related lighting state. |
| [dance_finished](../../../script/module/mmo/aoi/AOIDanceComponent.py#L427) | Notify listeners that the pair's dance finished. |
| [play_dance_index](../../../script/module/mmo/aoi/AOIDanceComponent.py#L435) | Start the specified paired/NPC dance sequence at its scheduled time. |
| [pos_reset](../../../script/module/mmo/aoi/AOIDanceComponent.py#L443) | Notify the scene of a paired-player position reset. |
| [sync_pos_from_server](../../../script/module/mmo/aoi/AOIDanceComponent.py#L446) | Publish authoritative dance positioning information. |
| [receive_dance_partner_invite](../../../script/module/mmo/aoi/AOIDanceComponent.py#L449) | Add a partner invitation to the player and scene. |
| [receive_invite](../../../script/module/mmo/aoi/AOIDanceComponent.py#L458) | Add a dance invitation to the player and scene. |
| [unlock_music](../../../script/module/mmo/aoi/AOIDanceComponent.py#L467) | Record/display a newly unlocked song difficulty. |
| [cancel_invite](../../../script/module/mmo/aoi/AOIDanceComponent.py#L480) | Remove an invitation and update the UI. |
| [reject_invite](../../../script/module/mmo/aoi/AOIDanceComponent.py#L488) | Display a rejected dance invitation. |
| [reject_dance_partner_invite](../../../script/module/mmo/aoi/AOIDanceComponent.py#L498) | Handle a rejected partner invitation and restore presentation state. |
| [go_dance_pos](../../../script/module/mmo/aoi/AOIDanceComponent.py#L512) | Move into the assigned dance position/session. |
| [go_dance_pos_with_npc](../../../script/module/mmo/aoi/AOIDanceComponent.py#L517) | Prepare the assigned NPC dance position, session and skin. |
| [frog_sing](../../../script/module/mmo/aoi/AOIDanceComponent.py#L531) | Play the requested frog performance. |
| [set_pos_immediately_with_npc](../../../script/module/mmo/aoi/AOIDanceComponent.py#L535) | Apply immediate positioning for the NPC dance flow. |
| [set_pos_start_dance](../../../script/module/mmo/aoi/AOIDanceComponent.py#L540) | Place both participants for the selected song. |
| [set_camera_pos_immediately](../../../script/module/mmo/aoi/AOIDanceComponent.py#L544) | Apply the dance camera position. |
| [accept_dance_partner](../../../script/module/mmo/aoi/AOIDanceComponent.py#L548) | Update an accepted partnership and notify the UI. |
| [agree_to_dance](../../../script/module/mmo/aoi/AOIDanceComponent.py#L555) | Continue an accepted dance invitation for the two players. |
| [server_leave_dance_pos](../../../script/module/mmo/aoi/AOIDanceComponent.py#L567) | Restore the supplied position after leaving dance placement. |
| [update_music_info](../../../script/module/mmo/aoi/AOIDanceComponent.py#L571) | Update both partners' song availability and selected competition song. |
| [dance_filepicker_upload](../../../script/module/mmo/aoi/AOIDanceComponent.py#L585) | Ask the scene to upload its dance photo. |
| [trig_combo_reward](../../../script/module/mmo/aoi/AOIDanceComponent.py#L590) | Apply the supplied combo-score reward effect. |
| [get_free_flower](../../../script/module/mmo/aoi/AOIDanceComponent.py#L602) | Grant/display the scene's free-flower action when allowed. |
| [enter_next_round](../../../script/module/mmo/aoi/AOIDanceComponent.py#L607) | Advance private-room round number, deadline and state. |
| [set_ball_end_time](../../../script/module/mmo/aoi/AOIDanceComponent.py#L618) | Set the private ball's end time and trigger presentation updates. |
| [end_private_dance_xml](../../../script/module/mmo/aoi/AOIDanceComponent.py#L630) | End the private-dance cutscene. |
| [update_leave_timestamp](../../../script/module/mmo/aoi/AOIDanceComponent.py#L634) | Update the result-screen departure deadline. |
| [update_own_flowers_to_client](../../../script/module/mmo/aoi/AOIDanceComponent.py#L638) | Update owned/free flowers, purchase type and refresh time. |
| [update_house_cup_score_rank](../../../script/module/mmo/aoi/AOIDanceComponent.py#L642) | Update house-cup scores and participant head information. |
| [player_leave_private_dance](../../../script/module/mmo/aoi/AOIDanceComponent.py#L651) | Remove a departing player from private-room pair state. |
| [ball_owner_changed](../../../script/module/mmo/aoi/AOIDanceComponent.py#L661) | Apply the private ball's new owner/room information. |
| [change_player_pair_state](../../../script/module/mmo/aoi/AOIDanceComponent.py#L672) | Update pairing state, partner mapping and head indicators. |
| [update_dance_room_pair](../../../script/module/mmo/aoi/AOIDanceComponent.py#L697) | Publish private-room pair information. |
| [invite_dance_partner_npc](../../../script/module/mmo/aoi/AOIDanceComponent.py#L702) | Apply an NPC partnership and notify the room UI. |
| [update_head_info](../../../script/module/mmo/aoi/AOIDanceComponent.py#L708) | Update participant head/profile presentation information. |
| [eat_food_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L712) | Apply a dance-room food-consumption result. |
| [guild_dance_stage_change](../../../script/module/mmo/aoi/AOIDanceComponent.py#L716) | Change the guild dance stage. |
| [sync_area_state_change](../../../script/module/mmo/aoi/AOIDanceComponent.py#L720) | Apply shared area phase/state. |
| [update_meeting_num](../../../script/module/mmo/aoi/AOIDanceComponent.py#L724) | Update gathered-player count. |
| [update_player_visible](../../../script/module/mmo/aoi/AOIDanceComponent.py#L728) | Apply the server's player invisibility list. |
| [receive_guild_chat_msg](../../../script/module/mmo/aoi/AOIDanceComponent.py#L762) | Deliver guild chat to dance-scene and chat listeners. |
| [finish_dance_with_npc](../../../script/module/mmo/aoi/AOIDanceComponent.py#L769) | Remove the player's temporary NPC partner. |
| [eat_cake_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L775) | Publish cake-consumption completion. |
| [sync_dance_room_rank](../../../script/module/mmo/aoi/AOIDanceComponent.py#L779) | Apply round ranks/results and refresh room presentation. |
| [get_dance_room_rank_cb](../../../script/module/mmo/aoi/AOIDanceComponent.py#L794) | Apply requested ranks and open the overall-results UI. |
| [private_dance_final](../../../script/module/mmo/aoi/AOIDanceComponent.py#L802) | Show the final private-ball winners and results. |
| [choose_music_xml](../../../script/module/mmo/aoi/AOIDanceComponent.py#L827) | Prepare the song-selection cutscene and NPC partner presentation. |
| [update_all_gather_player_info](../../../script/module/mmo/aoi/AOIDanceComponent.py#L838) | Cache gathered players/guilds and refresh the gathering UI. |
| [update_game_state](../../../script/module/mmo/aoi/AOIDanceComponent.py#L848) | Update guild dance activity phase and timing. |
| [update_mgr_game_info](../../../script/module/mmo/aoi/AOIDanceComponent.py#L856) | Update activity rank and public-entry management settings. |

### Magic History quiz — AOIMagicHistoryComponent

| Operation (handler) | Effect on the client |
| --- | --- |
| [test_cb](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L17) | Log a diagnostic round-trip response. |
| [receive_aoi_info](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L20) | Decode the native AOI collector. |
| [update_rank_info](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L24) | Update quiz rankings. |
| [push_magic_history_answer](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L27) | Reveal the correct answer, scores, streaks and first-answer presentation. |
| [push_magic_history_quesion](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L64) | Display the question and answer choices; spelling preserved from source. |
| [show_start_notice](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L72) | Show the quiz-start notice. |
| [start_magic_history_round](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L80) | Show the round number and prepare the question UI. |
| [player_magic_history_answer](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L94) | Decode and display another participant's submitted answer. |
| [player_magic_history_discussion](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L103) | Display a participant's discussion/answer suggestion. |
| [magic_history_camera](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L109) | Switch the quiz camera with the requested transition time. |
| [start_magic_history_answer](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L117) | Start the timed answer phase with score/question context. |
| [show_battle_countdown](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L123) | Display the quiz countdown. |
| [player_join_stream_cb](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L147) | Initialize quiz voice-stream information and microphone indicators. |
| [end_magic_history](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L154) | End the quiz and deliver player results. |
| [on_leave_my_aoi](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L157) | Notify listeners that a quiz participant left. |
| [on_other_player_leave_game](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L164) | Remove a quiz participant and notify listeners. |
| [on_other_player_enter_game](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L169) | Create/update a quiz participant using its rank and avatar information. |
| [on_enter_game](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L221) | Notify the scene that quiz entry is complete. |
| [receive_battle_command](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L234) | Publish a participant's tactical/scene command and world position. |
| [receive_guild_chat_msg](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L237) | Publish quiz guild-chat content. |
| [use_potion_cb](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L245) | Apply a potion-use result and remaining count. |
| [use_potion_error_cb](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L250) | Display the reason a quiz potion could not be used. |
| [show_wrong_answer](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L258) | Reveal an excluded/wrong answer through a potion effect. |
| [update_meeting_num](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L265) | Update the participant count. |
| [switch_voice_send_cb](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L272) | Apply a participant's voice-send/microphone setting. |
| [sync_space_info](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L276) | Apply shared state and initialize open-microphone mappings. |
| [update_all_gather_player_info](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L284) | Cache gathered players/guilds and refresh the gathering UI. |
| [update_game_state](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L295) | Apply the quiz activity phase. |
| [update_mgr_game_info](../../../script/module/mmo/aoi/AOIMagicHistoryComponent.py#L300) | Update quiz rank and public-entry management settings. |

## Registered minigame callbacks

The Golden Snitch minigame installs these names in `AOIComponent.rpc_map` while active and unregisters them during removal. Registration takes precedence over component method lookup.

| Operation (registration) | Effect on the client |
| --- | --- |
| [snitch_game_invite_avatar](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchMiniGame.py#L30) | Update the preparation panel with the invitee's information. |
| [snitch_game_start](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchMiniGame.py#L31) | Create the Snitch logic/view for the supplied game ID and close preparation UI. |
| [snitch_move](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchMiniGame.py#L32) | Move the Snitch toward the supplied position at the supplied speed. |
| [snitch_game_end](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchMiniGame.py#L33) | Remove the minigame and show its result and local flight statistics. |
| [notify_snitch_game_start](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchMiniGame.py#L34) | Ask the host-side minigame to start; its start method sends the server start request. |
| [snitch_game_refuse](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchMiniGame.py#L35) | Show the identified participant's invitation refusal. |
| [snitch_game_kick_out](../../../script/module/mmo/mini_game/golden_snitch/GoldenSnitchMiniGame.py#L36) | Clear the removed participant or close preparation when the local player is removed. |

## Inner AOI callbacks

`receive_aoi_info` contains a native AOI collector. It can hold position updates, properties, and per-entity RPC callbacks. Position updates go to the entity's transform synchronization; the base property handler recognizes `behavior` and `MMOPlayerState`, whose values are separately decoded.

`AOIClient.rpc_callback(selector, index, param)` resolves the selector through `comm.aoi_rpc_proto.decode`, decodes `param` into `[args, kwargs]`, and invokes the named method on the individual entity adapter. The restored `_encode` mapping is empty, so the decoder currently returns unknown selectors unchanged; no complete numeric/hash mapping is available here.

The following are receiver-shaped handlers on `AOIClient`. They are distinct from the component-level namespace, even where names coincide.

| Inner callback (handler) | Effect on the entity/client |
| --- | --- |
| [op_crucible_make_laugh_cb](../../../script/module/mmo/entity/player/AOIClient.py#L139) | Forward the cauldron laughter action to the scene component. |
| [add_buff](../../../script/module/mmo/entity/player/AOIClient.py#L142) | Add a buff to the entity; update the local-player buff cache when applicable. |
| [add_clear_buff](../../../script/module/mmo/entity/player/AOIClient.py#L151) | Apply the paired clear-buff effect through the scene component. |
| [remove_buff](../../../script/module/mmo/entity/player/AOIClient.py#L154) | Remove a buff and update local-player cached buff state when applicable. |
| [force_remove_buff](../../../script/module/mmo/entity/player/AOIClient.py#L161) | Remove one buff directly from the entity. |
| [force_remove_buffs](../../../script/module/mmo/entity/player/AOIClient.py#L164) | Remove each listed buff directly from the entity. |
| [sync_client_info](../../../script/module/mmo/entity/player/AOIClient.py#L169) | Forward an interaction/visual update to the scene component. |
| [redress_play](../../../script/module/mmo/entity/player/AOIClient.py#L172) | Apply clothing/appearance changes and optional dress-transformation handling. |
| [sync_player_attr](../../../script/module/mmo/entity/player/AOIClient.py#L181) | Update the entity's supplied attributes when it supports that method. |
| [update_player_state](../../../script/module/mmo/entity/player/AOIClient.py#L186) | Forward player-state data to the scene. |
| [op_sync_players_info_cb](../../../script/module/mmo/entity/player/AOIClient.py#L189) | Apply player synchronization data to the entity holder. |
| [update_player_hp](../../../script/module/mmo/entity/player/AOIClient.py#L192) | Update the entity's health. |
| [magic_item_update](../../../script/module/mmo/entity/player/AOIClient.py#L195) | Update the entity's magical-item information when supported. |
| [sync_temp_player_state](../../../script/module/mmo/entity/player/AOIClient.py#L200) | Decode and apply a temporary state/joint-action update. |
| [update_act_info](../../../script/module/mmo/entity/player/AOIClient.py#L218) | Update activity-specific appearance information and face decals. |

`AOIDanceClient` and `AOIZooClient` override `rpc_callback`: if an inner name is absent on the adapter, they try the current AOI component. A decoder must therefore retain the adapter/component context rather than assuming every collector callback has an AOIClient-only handler.

The separate `SpaceClientRpc` helper is constructed on each adapter, but the reviewed call sites do not establish an active named outbound peer-RPC catalog. Its implementation also uses `rpc_proto.encode.get(...)` while the restored `encode` is a function. Do not treat this path as verified peer-to-peer networking.

## Nested beast synchronization

The `op_sync_owner_beast_info_cb` / `op_sync_own_beast_info_cb` handlers pass lists to `HostSyncSystem`. Each ordinary encoded list item is a zlib-compressed `Globals.protoencoder` dictionary with `func`, `args` and `kwargs`. Host-origin messages additionally carry timestamp, message ID and elected-host ID. The corresponding send path uses `op_call_space_comp_method(FantasticBeast, nested_method, [message_list])`.

`ReceiveMessageFactory` decodes each item and looks up `func` on `HostSyncSystem`. Host-origin updates are skipped by the elected host; general synchronization is processed by all recipients. This is a further operation namespace inside MMO Scene, not a separate direct connection. The decoder also contains compatibility handling for binary/string representations; the entire wire format has not been validated against captures.

Sources: [encoding and nested dispatch](../../../script/module/mmo/host_sync/MessageFactory.py), [host synchronization handlers](../../../script/module/mmo/host_sync/HostSyncSystem.py).

| Nested handler (source) | Effect |
| --- | --- |
| [sync_wizard_beast_state_by_model_name](../../../script/module/mmo/host_sync/HostSyncSystem.py#L46) | Trigger an event on the beast identified by scene model name. |
| [sync_wizard_beast_pos_by_model_name](../../../script/module/mmo/host_sync/HostSyncSystem.py#L55) | Set a named model's position and optional facing. |
| [sync_wizard_beast_behavior_model_func](../../../script/module/mmo/host_sync/HostSyncSystem.py#L63) | Invoke the named function on a model's behavior logic, passing remaining arguments. |
| [sync_wizard_beast_transformation_by_uid](../../../script/module/mmo/host_sync/HostSyncSystem.py#L92) | Apply a beast's transformation by UID. |
| [sync_wizard_beast_face_to_by_uid](../../../script/module/mmo/host_sync/HostSyncSystem.py#L102) | Set a beast's facing angle. |
| [sync_wizard_beast_move_anim_type_by_uid](../../../script/module/mmo/host_sync/HostSyncSystem.py#L109) | Set the beast's movement animation type. |
| [sync_wizard_beast_move_to_by_uid](../../../script/module/mmo/host_sync/HostSyncSystem.py#L116) | Move the beast toward the supplied position. |
| [sync_wizard_beast_stop_move_by_uid](../../../script/module/mmo/host_sync/HostSyncSystem.py#L123) | Stop the beast's movement. |
| [sync_wizard_beast_animation_by_uid](../../../script/module/mmo/host_sync/HostSyncSystem.py#L130) | Play a beast animation. |
| [sync_wizard_beast_state_change_by_uid](../../../script/module/mmo/host_sync/HostSyncSystem.py#L137) | Force entry to a registered beast state with trigger/context. |
| [sync_wizard_beast_i_touch_your_pet](../../../script/module/mmo/host_sync/HostSyncSystem.py#L148) | Notify a beast of another player touching it. |
| [sync_wizard_beast_group_behavior_invite](../../../script/module/mmo/host_sync/HostSyncSystem.py#L156) | Validate a group-behavior invitation for locally controlled beasts and send acceptance/refusal. |
| [sync_wizard_beast_group_behavior_reply](../../../script/module/mmo/host_sync/HostSyncSystem.py#L221) | Publish a beast group-behavior invitation reply. |
| [sync_wizard_beast_group_behavior_start](../../../script/module/mmo/host_sync/HostSyncSystem.py#L226) | Start the accepted group behavior for matching locally controlled beasts. |
| [sync_wizard_beast_record_growth_diary](../../../script/module/mmo/host_sync/HostSyncSystem.py#L246) | Record a growth-diary event when the beast belongs to the local player. |

The `sync_wizard_beast_behavior_model_func` payload itself names a model-specific behavior function. That data-selected function set is open-ended and is not a fixed MMO Scene RPC table.

## Coverage and exclusions

The static inventory searched restored Python scripts for `spacerpc`, both space-routing names and callback registrations, then reviewed all **589 method definitions** in the AOI component directory (excluding the unrelated position scanner), the AOIClient adapters and the registered Snitch handlers. Python 2 numeric/print syntax was normalized only in memory for parsing; game code was not imported or executed. Dance/Quidditch wrapper calls in their scene and dance UI files were also examined.

The documented outgoing names all have source call sites. The component inventory is broader than an observed message list: dispatch is open-ended, so methods used locally can technically be selected too. Constructor/update/rendering helpers, getters, local callbacks, outgoing wrappers and private helpers are not promoted to incoming message types merely because they are attributes of the component.

Components adding no separately identified receiving operation in this review are `AOICoatroomComponent`, `AOIForestisSearchComponent`, `AOIGuildPVPComponent`, `AOIKnockoutReadyComponent` and `AOITeaShopComponent`; they inherit the base interface and customize local setup/presentation. Lake and other subclasses also override internal construction/movement behavior without introducing new operation names.

Known open ends: runtime-generated names through `SpaceRpc`/scene wrappers; complete deployed server handlers; complete native AOI collector binary layout and selector mapping; and confirmation of individual operations in decrypted direct captures. These limitations do not prevent recognizing the outer MMO Scene envelope and its explicit operation names.

### Local methods excluded from the incoming catalog

This audit list makes the selection reviewable. It records the remaining public component methods, rather than silently equating all methods with RPC types. It is not an allowlist enforced by the dispatcher.

- **AOIAzkabanComponent**: `init_basic_func`, `init_object`, `update`.

- **AOICastleComponent**: `check_lazy_create`, `create_player`, `reset_my_player`, `update`.

- **AOICoatroomComponent**: `create_player`.

- **AOIComponent**: `add_buff`, `add_clear_buff`, `add_entity_load_cb`, `check_cached_state_transition`, `check_join_space_stream`, `check_my_player_pos_sync`, `clear_extra_stranger_amount`, `clear_old_aoi_cache`, `create_dummy`, `create_dummy_by_baseinfo`, `create_player`, `cur_dummy_count`, `del_entity_load_cb`, `dispatch_rpc`, `do_dress_transformation`, `dummy_amount`, `enter_space`, `fill_dementor_makeup_info_dress_info`, `fix_move_type`, `fixed_update`, `get_aoi_client_class`, `get_aoi_level`, `get_aoi_level_amount`, `get_aoi_stranger_level_amount`, `get_dummy_config`, `get_dummy_limit_rate`, `get_dummy_recommend_house`, `get_entity`, `get_entity_by_oid`, `get_entity_by_sid`, `get_entity_by_unit_id`, `get_entity_or_dummy_by_uid`, `get_extra_stranger_amount`, `get_leave_area_extra_data`, `get_player_config`, `get_speaking_list_cb`, `init_basic_func`, `init_dummy`, `init_dummy_amount`, `init_host_sync_system`, `init_local_mode`, `init_my_enter_state`, `init_my_player`, `init_my_space_config`, `init_object`, `is_me_host`, `need_more_show_chat_player`, `on_clear_dummy`, `on_clear_entity`, `on_dummy_created`, `on_dummy_removed`, `on_entity_created`, `on_entity_removed`, `on_get_private_invite_on_query_cb`, `on_moving_change`, `on_quality_changed`, `on_query_baseinfo_cb`, `on_query_click_count_cb`, `op_change_aoi_level`, `pack_chat_info`, `query_baseinfo`, `query_click_count`, `randomize_born_pos`, `redress_player`, `refresh_mirco_icon`, `refresh_voice_icon`, `register_rpc`, `remove`, `remove_buff`, `reset_my_player`, `send_chat_message`, `send_hello_bubble_message`, `send_my_player_behavior`, `send_my_player_pos`, `send_scene_message`, `set_extra_stranger_amount`, `set_leave_area_extra`, `should_sync_my_pos`, `show_chat_notice`, `show_scene_notice_type_1`, `sync_my_player_pos_from_aoi`, `sync_player_pos_from_aoi_entity`, `sync_pos_to_aoi_entity`, `sync_state_transition`, `try_add_show_chat_player`, `unregister_rpc`, `update`, `update_query_baseinfo`, `update_query_click_count`, `update_show_player_chat`.

- **AOIDanceComponent**: `add_buff`, `convert_server_info`, `dance_log`, `dance_log_aoi`, `get_aoi_client_class`, `get_aoi_level`, `get_entity`, `get_entity_by_oid`, `get_entity_by_sid`, `get_entity_or_dummy_by_uid`, `get_idle_anim`, `init_my_player`, `init_my_player_again`, `op_invite_to_guild_game`, `op_player_join_stream`, `op_send_guild_chat_msg`, `redress_player`, `remove_buff`, `send_my_player_pos`, `update`.

- **AOIDormComponent**: `get_player_config`, `init_my_player`, `switch_action_in_bad`.

- **AOIDragonEggComponent**: `get_player_config`, `op_invite_to_guild_game`, `op_player_join_stream`.

- **AOIGreatHallComponent**: `get_aoi_level_amount`.

- **AOIGuildComponent**: `init_basic_func`, `init_dummy`, `update`.

- **AOIGuildPVPComponent**: `get_player_config`.

- **AOIHogsmeadeComponent**: `check_prom_action_egg`, `check_snowman_area`, `create_snowman_dummy_by_baseinfo`, `create_test_dummy_by_baseinfo`, `get_aoi_level`, `get_snowman_dummy_config`, `get_test_dummy_config`, `init_test_dummy`, `remove_all_entity`.

- **AOIKnockoutReadyComponent**: `get_player_config`, `query_baseinfo`, `query_knockout_dummy_cb`, `update_query_baseinfo`.

- **AOILakeComponent**: `check_lazy_create`, `close_mmo_team_comp`, `get_my_team_info`, `get_player_config`, `is_open_mmo_team`, `reset_my_player`, `should_sync_my_pos`, `update`, `update_mmo_team_comp`.

- **AOIMagicHistoryComponent**: `checkOnlySelfRight`, `create_player_ex2`, `init_my_player`, `model_loaded`, `op_invite_to_guild_game`, `op_on_choose_answer`, `op_on_discussion`, `op_player_join_stream`, `op_send_battle_command`, `op_send_guild_chat_msg`, `op_switch_voice_send`, `op_test_in`, `op_use_potion`.

- **AOIQuidditchComponent**: `create_qte`, `get_dummy_recommend_house`, `get_player_config`, `get_selected_baseinfo`, `on_click_model`, `on_query_baseinfo_cb`, `op_invite_to_guild_game`.

- **AOIRestroomComponent**: `get_dummy_recommend_house`, `init_dummy_amount`, `on_aoi_entity_change`.

- **AOITeaHouseComponent**: `enter_space`, `get_oid_to_uid`, `op_player_join_stream`, `reset_my_player`, `show_2v2_chat`, `show_tea_chat`, `switch_default_bubble`, `switch_team_bubble`.

- **AOITeaShopComponent**: `init_my_player`.

- **AOIThreeBroomsticksComponent**: `get_leave_area_extra_data`.

- **AOIWorldBossComponent**: `get_player_config`.

- **WizardAOIComponent**: `create_player`, `get_player_config`.

- **ZooAOIComponent**: `refresh_other_visible`.
