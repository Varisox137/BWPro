# 测试项清单（自动生成）

- 当前共 2437 个测试函数；引入/最近编辑版本按 Git 历史中该测试函数的提交及其后首个 Release 标签判定。
- “引入原因”保留对应提交主题，测试 docstring 保留当时的行为说明；无法考据版本的留空。
- 本清单只作审计索引，不替代测试本身；删除冗余时须复核行为覆盖，不删除结算/安全硬门禁。

<!-- 由 `python scripts/test_inventory.py` 生成，请勿手工维护行号。 -->

## tests/test_balance_2021_effects.py（16 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_balance_2021_effects.py:22 `test_destroy_damaged_enemy_and_damage_response` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | 记仇 20210204：主动消灭本回合伤害来源，牌手受敌方式神伤害时响应其来源。 |
| `tests/test_balance_2021_effects.py:39 `test_three_six_enhancement_grants_haste_only_in_new_version` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | 送祝福 20210330：三次 6 点增强追加[迅捷]，旧环境不提前获得。 |
| `tests/test_balance_2021_effects.py:54 `test_field_play_divines_before_entry` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | 彼岸归航 20210330：使用时先占卜 2，再按既有幻境流程进场。 |
| `tests/test_balance_2021_effects.py:64 `test_coffin_family_attack_has_battle_immunity` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | 棺材 20210330：复活跳跳家族后的当次攻击免疫战斗伤害，不再获得[不屈]。 |
| `tests/test_balance_2021_effects.py:71 `test_combat_damage_to_player_attaches_invocation` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | 麓鸣·穿 20210330：命中式神不结附，伤害敌方牌手后才结附八尺琼曲玉。 |
| `tests/test_balance_2021_effects.py:84 `test_divine_gain_orb_also_attaches_invocation` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | 月海潮生 20210204：占卜与得火后，为追月神结附宵月。 |
| `tests/test_balance_2021_effects.py:92 `test_reconcile_snapshot_scopes_destroy_and_revive` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | 月盈则亏 20210204：只消灭敌方旧气绝者，只复活己方旧存活者。 |
| `tests/test_balance_2021_effects.py:114 `test_deck_top_match_grants_turn_power` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | 鬼童丸 20210330：牌顶本家牌改为本回合 +1 力量，非本家牌仍置底。 |
| `tests/test_balance_2021_effects.py:136 `test_damage_auto_use_has_once_per_turn_gate` | v0.6.0 | v0.8.0 | feat(平衡性): 补录 2021 年版本改动 | 冥界领路人 20210304：受伤自动使用魂狩改为每回合一次。 |
| `tests/test_balance_2021_effects.py:145 `test_reveal_top_scales_damage_and_empty_deck_is_noop` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_effects.py:169 `test_combat_power_applies_to_active_and_response` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_effects.py:184 `test_transformed_spell_loses_new_fast_keyword` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_effects.py:194 `test_awaken_keyword_recovers_after_revive` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_effects.py:207 `test_enter_combat_response_requires_holder_in_combat` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_effects.py:222 `test_removed_followup_immunity_allows_counter_damage` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_effects.py:238 `test_revive_bonus_is_unconditional_and_enhancement_moves` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |

## tests/test_balance_2021_stats.py（15 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_balance_2021_stats.py:15 `test_20210204_turn_start_armor_gain` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | （无 docstring） |
| `tests/test_balance_2021_stats.py:28 `test_20210330_form_level_and_base_stats` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | （无 docstring） |
| `tests/test_balance_2021_stats.py:49 `test_awaken_stat_versions_preserve_rules` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | （无 docstring） |
| `tests/test_balance_2021_stats.py:67 `test_corrected_awaken_release_stats` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | （无 docstring） |
| `tests/test_balance_2021_stats.py:74 `test_20210107_combat_power_buff` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | （无 docstring） |
| `tests/test_balance_2021_stats.py:86 `test_20210107_form_base_stats` | v0.6.0 | v0.6.0 | feat(平衡性): 补录 2021 年版本改动 | （无 docstring） |
| `tests/test_balance_2021_stats.py:98 `test_20210107_transform_stats_and_keywords` | v0.6.0 | v0.8.0 | feat(平衡性): 补录 2021 年版本改动 | （无 docstring） |
| `tests/test_balance_2021_stats.py:114 `test_20210304_defeat_switch_energy_cost` | v0.6.0 | v0.8.0 | feat(平衡性): 补录 2021 年版本改动 | （无 docstring） |
| `tests/test_balance_2021_stats.py:154 `test_balance_snapshot_versions` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_stats.py:164 `test_20210422_card_levels` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_stats.py:168 `test_20210520_awaken_and_form_stats` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_stats.py:180 `test_combat_power_snapshots` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_stats.py:189 `test_20210422_form_energy_costs` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_stats.py:196 `test_form_versions_have_no_entry_effect` | v0.8.0 | v0.8.0 | fix(平衡性): 录入四相琉璃同期调整并修正旧卡面 | （无 docstring） |
| `tests/test_balance_2021_stats.py:202 `test_20210605_form_stats_preserve_rules` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | （无 docstring） |

## tests/test_build_exe.py（9 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_build_exe.py:9 `test_exe_data_include_only_standalone_runtime_resources` | v0.6.1 | v0.8.0 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_build_exe.py:48 `test_exe_build_uses_local_application_icon` | v0.3.0 | v0.6.1 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_build_exe.py:70 `test_exe_smoke_requires_cache_reuse_and_skipped_manifest` | v0.3.0 | v0.8.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_build_exe.py:102 `test_exe_smoke_requires_libyaml` | v0.8.0 | v0.8.0 | perf(测试): 提高并发并加固缓存隔离 | （无 docstring） |
| `tests/test_build_exe.py:114 `test_exe_version_uses_shared_runtime_constant` | v0.3.0 |  | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_build_exe.py:122 `test_launcher_dispatches_apply_update_before_gui` | v0.3.0 |  | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_build_exe.py:139 `test_launcher_passes_hidden_cleanup_to_normal_gui_startup` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_build_exe.py:157 `test_exe_prunes_releases_before_smoke_failure` | v0.4.0 | v0.6.0 | fix(界面): 修正构建清理与浏览状态重置 | （无 docstring） |
| `tests/test_build_exe.py:194 `test_prune_releases_keeps_only_current_zip_and_checksum` | v0.6.0 | v0.6.0 | build(发布): 打包仅保留本次版本与校验文件 | （无 docstring） |

## tests/test_card_zone_effects.py（15 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_card_zone_effects.py:9 `test_return_to_deck_shuffles_and_accumulates_same_name_damage` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:37 `test_dynamic_values_count_defeated_and_source_level` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:52 `test_hand_to_deck_choice_places_original_on_top_and_skips_empty_hand` | v0.6.0 |  | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:75 `test_combat_card_leaves_hand_before_hand_to_deck` |  |  | fix(结算): 统一卡牌使用前离区顺序 | 战斗牌使用时先离手，只有自身时没有可置库候选。 |
| `tests/test_card_zone_effects.py:91 `test_reveal_deck_top_emits_public_visual` | v0.8.0 |  | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_card_zone_effects.py:109 `test_destroy_deck_top_owner_requires_matching_living_shikigami` | v0.6.0 | v0.8.2 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:131 `test_zero_orb_invocation_fast_and_consume_on_play` | v0.6.0 | v0.8.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:151 `test_invocation_override_extends_fast_to_all_friendly_cards` | v0.6.0 | v0.8.2 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:178 `test_zero_orb_invocation_not_consumed_by_paid_play` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 原有鬼火支付费用后变 0，不追溯触发宵月；觉醒扩域也遵循同一时点。 |
| `tests/test_card_zone_effects.py:211 `test_field_clears_orb_only_after_actual_spend` | v0.6.0 | v0.8.2 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:234 `test_drawn_card_belongs_to_holder_triggers_attach_only_while_alive` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:255 `test_detach_all_invocations_and_full_heal` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:279 `test_consume_orb_can_target_opponent_with_zero_floor` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:294 `test_add_mod_persistent_defaults_to_played_card` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_card_zone_effects.py:308 `test_orb_change_condition_matches_exact_new_value` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |

## tests/test_client.py（19 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_client.py:14 `test_hand_stats_labels` | v0.3.0 | v0.4.1 | feat: 手牌数值段显示 + 卡组构筑选择与卡组码导入导出 | 手牌数值段：战斗牌力量/护甲、形态身材、觉醒永久身材。 |
| `tests/test_client.py:53 `test_hand_stats_live_enhance` | v0.3.0 | v0.4.1 | feat(客户端): 场况入队尾、对手回合输入门控、按视角终局与手牌实时增强数值 | 持久增强未装配进实例时也计入手牌显示，且不污染实例修饰。 |
| `tests/test_client.py:78 `test_hand_render_stats_share_runtime_evaluation` | v0.3.0 | v0.4.1 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_client.py:88 `test_hand_awaken_render_stats_share_label` | v0.3.0 | v0.6.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_client.py:100 `test_hand_awaken_schema_stats_render` | v0.6.0 | v0.6.0 | feat(对局): 修复交互与动画并完善牌库顶出牌 | （无 docstring） |
| `tests/test_client.py:110 `test_hand_aura_display_live` | v0.3.0 | v0.6.0 | fix(引擎): 守护追猎响应、光环手牌显示、气绝硬门控与检索洗牌修正（第十三阶段） | 手牌光环实时反映数值与授予关键字。 |
| `tests/test_client.py:131 `test_result_text_by_viewer` | v0.3.0 | v0.4.1 | feat(客户端): 场况入队尾、对手回合输入门控、按视角终局与手牌实时增强数值 | （无 docstring） |
| `tests/test_client.py:140 `test_normalize_and_display_server_url` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | （无 docstring） |
| `tests/test_client.py:155 `test_machine_id_is_persistent_hex` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | （无 docstring） |
| `tests/test_client.py:163 `test_probe_connection_retries` | v0.3.0 | v0.4.1 | fix(联机): 裸地址协议推断与穿透间歇拦截重试 | （无 docstring） |
| `tests/test_client.py:192 `test_public_ip_rejects_private_address_and_uses_fallback` | v0.3.3 | v0.4.1 | feat(客户端): 完善 DIY 配置与联机自动重连 | （无 docstring） |
| `tests/test_client.py:223 `test_debug_console_parser` | v0.4.1 |  | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | （无 docstring） |
| `tests/test_client.py:235 `test_debug_give_card_zones` | v0.3.0 |  | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | （无 docstring） |
| `tests/test_client.py:248 `test_debug_set_stat` | v0.3.0 | v0.4.1 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | （无 docstring） |
| `tests/test_client.py:266 `test_debug_play_and_assault_bypass_checks` | v0.3.0 | v0.4.1 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | （无 docstring） |
| `tests/test_client.py:289 `test_debug_draw_set_turn_and_guards` | v0.3.0 | v0.4.1 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | （无 docstring） |
| `tests/test_client.py:305 `test_settle_log_channels` | v0.3.0 | v0.4.1 | feat(客户端): 对战结算明细逐条展示 | 阶段、升级、力量、护甲与伤害进入结算明细通道。 |
| `tests/test_client.py:332 `test_timeline_merges_log_and_settle_in_order` | v0.3.0 | v0.4.1 | feat(客户端): 场况入队尾、对手回合输入门控、按视角终局与手牌实时增强数值 | （无 docstring） |
| `tests/test_client.py:351 `test_settle_numeric_events_not_duplicated_in_log` | v0.3.0 | v0.4.1 | fix(客户端): 联机阶段提示滞后与目标编号基准，优化结算明细格式 | （无 docstring） |

## tests/test_combat.py（94 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_combat.py:25 `test_negative_power_combat_damage_clamped_to_zero` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | 有效力量可以为负以保留增减益账本，但攻击与反击的战斗伤害最低按 0 计算。 |
| `tests/test_combat.py:43 `test_combo_kill_second_strike_still_resolves` | v0.4.0 | v0.4.1 | fix(对战): 修正结算动画与卡牌实例回手 | 连击：先攻阶段消灭被攻击者后仍执行第二段；无贯通时第二段继续以原角色为目标， |
| `tests/test_combat.py:60 `test_combo_kill_revive_second_strike_original` | v0.3.0 | v0.4.0 | feat(铃鹿御前): 02包第7位式神全卡+20200520平衡数据；贯通连击重选目标改正 | 连击第一段击杀的被攻击者在求值点前已复活：战斗继续，第二段打回原目标 |
| `tests/test_combat.py:86 `test_combo_piercing_retarget_player` | v0.3.0 | v0.8.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 连击+贯通：先攻阶段消灭被攻击者后，交战阶段被攻击者改为敌方牌手。 |
| `tests/test_combat.py:102 `test_combo_piercing_explicit_retarget_player` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 显式改目标的连击贯通：最终目标先攻气绝后，第二段改打对应牌手且不重新随机。 |
| `tests/test_combat.py:136 `test_combo_hits_player_twice` | v0.3.0 | v0.8.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 连击对牌手：先攻与交战阶段各造成一次伤害。 |
| `tests/test_combat.py:147 `test_initiative_skips_clash` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 先攻 initiative：先攻阶段造成伤害，交战阶段不再造成（仍吃反击）。 |
| `tests/test_combat.py:161 `test_piercing_overflow` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 贯通：伤害超过当前生命的部分改对敌方牌手造成（同队列新事件）。 |
| `tests/test_combat.py:177 `test_piercing_ability_damage_overflow` | v0.3.0 | v0.3.0 | fix: 贯通限定为"伤害原因"属性——能力伤害继承、卡牌效果伤害不继承 | 贯通（伤害原因）：式神持有的贯通传导至其基础/觉醒/形态能力伤害——能力伤害溢出。 |
| `tests/test_combat.py:194 `test_piercing_spell_damage_no_overflow` | v0.3.0 | v0.3.0 | fix: 贯通限定为"伤害原因"属性——能力伤害继承、卡牌效果伤害不继承 | 贯通（伤害原因）：式神持有的贯通不传导至其法术牌伤害——无溢出； |
| `tests/test_combat.py:226 `test_piercing_combat_card_overflow` | v0.3.0 | v0.3.0 | feat: 新增随机分配伤害动作 distribute_damage + 战斗牌贯通继承测试 | 贯通（伤害原因）：战斗牌本身的效果伤害不继承贯通，但其发起的战斗继承。 |
| `tests/test_combat.py:242 `test_distribute_damage_flow` | v0.3.0 | v0.3.0 | feat: 新增随机分配伤害动作 distribute_damage + 战斗牌贯通继承测试 | 随机分配伤害：总计 x 点逐 1 点随机分配；已标记气绝（生命≤0）目标不再是合法 |
| `tests/test_combat.py:267 `test_pierce_strips_shield` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 穿刺：造成伤害前移除受伤者所有护甲（经护甲变化事件）。 |
| `tests/test_combat.py:281 `test_pierce_strips_barrier` | v0.3.0 | v0.3.0 | fix: 穿刺/待结束/瞬发名额边界 + 组织结构小修（审查批） | 穿刺：造成伤害前同时移除受伤者的所有屏障实例，此后正常受伤。 |
| `tests/test_combat.py:296 `test_pierce_applies_to_effect_damage` | v0.3.0 | v0.3.0 | feat: 穿刺改为"造成伤害前"生效 + 尘缚之阵锁定补全响应/效果路径 | 穿刺：适用于任意来源伤害（含非战斗）——效果伤害同样在造成伤害前移除护甲/屏障。 |
| `tests/test_combat.py:310 `test_pierce_strips_despite_immunity` | v0.3.0 | v0.6.0 | feat: 穿刺改为"造成伤害前"生效 + 尘缚之阵锁定补全响应/效果路径 | 穿刺：即使受伤者免疫此次伤害，护甲/屏障仍被移除（与伤害是否生效无关）。 |
| `tests/test_combat.py:327 `test_pierce_armor_strips_shield_keeps_barrier` | v0.3.0 | v0.6.0 | feat(数据): 觉/酒吞/判官/青坊主/青行灯/青蛙瓷器/清姬/犬神/山童接入 20191212 公测开服数据 | 仅护甲穿刺（保留变体）：造成伤害前只移除受伤者护甲、不动屏障—— |
| `tests/test_combat.py:344 `test_remote_no_counter_no_move` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 远程：不受反击伤害，且不进入战斗区。 |
| `tests/test_combat.py:360 `test_unyielding_preserves_original_damage_amount` | v0.3.0 | v0.3.0 | fix(规则): 修正怪力不屈并延后胜负动画 | 不屈只限制生命扣减；原伤害量仍用于 dealt、日志、事件、记账与吸血。 |
| `tests/test_combat.py:395 `test_unyielding_one_shot_consumed` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 不屈（一次性）：生命>1 受致命伤害保留 1 点生命，全部一次性不屈一并消耗。 |
| `tests/test_combat.py:406 `test_unyielding_continuous_retrigger` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 不屈（持续性）：触发后不移除，回血后可再次触发。 |
| `tests/test_combat.py:421 `test_unyielding_ignored_at_1_hp` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 不屈：生命 = 1 时不触发，致命伤害照常气绝（不屈随气绝清除）。 |
| `tests/test_combat.py:432 `test_haste_free_assault` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 迅捷：出击不消耗鬼火、移除一个一次性迅捷；出击次数照扣。 |
| `tests/test_combat.py:445 `test_barrier_zeroes_damage` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 屏障（一次性）：护甲计算前将伤害值改为 0 并移除一个屏障实例。 |
| `tests/test_combat.py:466 `test_keyword_multiset_grant` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 多重集：战斗后只移除战斗牌授予的那个实例，式神原有同名关键字保留。 |
| `tests/test_combat.py:478 `test_scoped_combat_immunity` | v0.3.0 | v0.8.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 作用域战斗伤害免疫：免疫本战斗的反击；effect 伤害不免疫；战后条目清除。 |
| `tests/test_combat.py:515 `test_battle_immunity_nested_kept_in_inserted_battle` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 雪童子基础/觉醒能力（全卡盘点(9)）：与眩晕角色交战获得的战斗免疫 nested=True—— |
| `tests/test_combat.py:567 `test_form_keyword_grant` | v0.3.0 | v0.3.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 形态授予：结附期间持有形态牌关键字，形态离场按实例移除。 |
| `tests/test_combat.py:587 `test_damage_pipeline_batches` | v0.3.0 | v0.8.0 | feat: 战斗关键字与全量伤害管线（4 式神 32 卡第一批） | 伤害批次顺序与监听者改伤害值：on_before_shield 的监听者可改写 damage.amount。 |
| `tests/test_combat.py:650 `test_attack_buff_consumed_after_own_attack` | v0.3.0 | v0.3.0 | feat: 攻击后到期强化与法术觉醒替换（4 式神 32 卡第二批） | 起弓型强化：自身出击的战斗终止点核销力量与授予的关键字。 |
| `tests/test_combat.py:667 `test_attack_buff_kept_when_attacked` | v0.3.0 | v0.3.0 | feat: 攻击后到期强化与法术觉醒替换（4 式神 32 卡第二批） | 作为被攻击者的战斗不核销：强化保留到自身下一次攻击后。 |
| `tests/test_combat.py:681 `test_attack_buff_haste_free_assault_full_consume` | v0.3.0 | v0.3.0 | feat: 攻击后到期强化与法术觉醒替换（4 式神 32 卡第二批） | 无我型强化：迅捷免鬼火出击（次数照扣），战斗后全部强化一并核销。 |
| `tests/test_combat.py:699 `test_keep_attack_buffs_survives_until_form_replaced` | v0.3.0 | v0.3.0 | feat: 攻击后到期强化与法术觉醒替换（4 式神 32 卡第二批） | 残心：持有 keep_attack_buffs 时攻击后不核销；形态替换失去后，下一次攻击核销。 |
| `tests/test_combat.py:727 `test_attack_buff_cleared_on_defeat` | v0.3.0 | v0.3.0 | feat: 攻击后到期强化与法术觉醒替换（4 式神 32 卡第二批） | 气绝清账：临时力量与挂账随气绝一并清空。 |
| `tests/test_combat.py:742 `test_base_ability_on_combat_damage` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 白狼基础能力：己方回合对敌方式神造成战斗伤害，即时对敌方牌手造成 2。 |
| `tests/test_combat.py:754 `test_base_ability_ignores_effect_damage` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 白狼基础能力：法术（effect 伤害）不触发。 |
| `tests/test_combat.py:768 `test_base_ability_active_self_only` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 白狼基础能力：非己方回合不触发（active: self 限定）。 |
| `tests/test_combat.py:782 `test_awaken_replaces_ability_and_perm_stats` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 觉醒·白狼：+2/+2 永久修正；能力替换为任意伤害版（法术伤害也触发，伤害 4）。 |
| `tests/test_combat.py:810 `test_awaken_persists_through_revive` | v0.3.0 | v0.8.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 觉醒状态气绝/复活保留：永久修正与觉醒能力在复活后仍生效。 |
| `tests/test_combat.py:831 `test_awaken_rebind_and_stats_survive_inserted_defeat` | v0.8.0 | v0.8.0 | feat(吉运缘结): 完善卡图与觉醒及牌库顶结算 | 普通式神在觉醒牌插入结算中气绝，仍保留能力替换并获得永久身材。 |
| `tests/test_combat.py:856 `test_awaken_shield_kept_and_stacked` | v0.3.0 | v0.8.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 觉醒·兵俑：打出 +3 护甲且不再于己方回合开始移除；之后每己方回合开始 +3（替换基础 +2）。 |
| `tests/test_combat.py:897 `test_launch_attack_basic` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | launch_attack：不耗鬼火/出击次数，准备区自动进战斗区，空战斗区时攻击牌手。 |
| `tests/test_combat.py:911 `test_launch_attack_with_counter` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | launch_attack 走正常战斗流程：敌方战斗区有式神时照常吃反击。 |
| `tests/test_combat.py:923 `test_launch_attack_by_id` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | launch_attack(shikigami=int)：按数据 id 定位控制者的式神（协战羁绊式）。 |
| `tests/test_combat.py:936 `test_launch_attack_noop` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | launch_attack 空操作路径：气绝/未出战（id 不在队）不发起攻击。 |
| `tests/test_combat.py:959 `test_counter_piercing_overflow_to_player` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 反击贯通：本战斗反击伤害具有贯通，击杀攻击者后溢出传导至攻击方牌手。 |
| `tests/test_combat.py:972 `test_counter_no_piercing_default` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 负面对照：未登记 counter_piercing 时反击不贯通（rules.md 第五章步骤3 默认排除）。 |
| `tests/test_combat.py:985 `test_counter_piercing_outside_battle_noop` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | counter_piercing 无战斗上下文时为空操作（非战斗牌主动使用）。 |
| `tests/test_combat.py:994 `test_counter_piercing_response_insert` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 响应插入使用的战斗牌：counter_piercing 作为普通动作登记到被插入的战斗。 |
| `tests/test_combat.py:1078 `test_hunt_assault_targeting` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 追猎出击：可任选合法敌方式神为目标（含准备区），该场战斗以其为被攻击者； |
| `tests/test_combat.py:1094 `test_hunt_assault_target_restrictions` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 追猎目标限制：无追猎出击不能选择目标；帷幕敌方式神不可选； |
| `tests/test_combat.py:1113 `test_hunt_combat_card_targeting` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 追猎战斗牌：主动使用必须选择合法敌方式神为目标，该场战斗以其为被攻击者； |
| `tests/test_combat.py:1139 `test_direct_hit_player_and_hunt_override` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 直击：无目标的战斗在确定目标前 1 被攻击者改为敌方牌手（无视战斗区式神）； |
| `tests/test_combat.py:1165 `test_veil_targeting_filter_and_cancel` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 帷幕：不能成为敌方用牌的合法目标（choose 过滤）；已确定的目标在结算时 |
| `tests/test_combat.py:1189 `test_veil_battle_recheck` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 帷幕的战斗发起前再校验：有目标的出击目标持帷幕 → 不发起战斗； |
| `tests/test_combat.py:1210 `test_force_enter_combat_move_and_lock` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 强制进场：将敌方准备区式神移入其战斗区（驻守者退回准备区）； |
| `tests/test_combat.py:1237 `test_followup_attack_after_battle` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 战斗结束追加攻击：自身消灭敌方式神触发登记，整场战斗结束后对生命最低 |
| `tests/test_combat.py:1257 `test_followup_attack_chain` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 战斗结束追加攻击可多次登记、战斗结束后依次结算（每次重新选取生命最低目标）。 |
| `tests/test_combat.py:1286 `test_force_enter_combat_pulls_bench_then_battle` | v0.3.0 | v0.3.0 | feat(卡牌): 新手式神与茨木童子批次——纸人武士/天邪鬼军团/茨木童子入库，酒吞童子基础数据（wip） | 鬼之手：敌方战斗区为空时选取一名敌方准备区式神移入战斗区（裁决(6)：效果 |
| `tests/test_combat.py:1297 `test_force_enter_combat_direct_hits_player` | v0.3.0 | v0.3.0 | feat(平衡性+盘点): 落实thoughts全卡盘点(1)-(11)——森罗之阵两段式贯通防护（on_pre_shield_1）、伤害插入帧（风神一扇/引燃）、鬼之手选取目标与无目标战斗分离、drain深度门控修嵌套排水截断；姑获鸟20200722四卡快照+best改标、雪女快照日期订正；文档同步 | 鬼之手+直击（裁决(6) 测试例）：敌方空场，直击茨木用鬼之手移敌方式神至 |
| `tests/test_combat.py:1309 `test_force_enter_combat_noop_when_enemy_combat_occupied` | v0.3.0 | v0.3.0 | feat(卡牌): 新手式神与茨木童子批次——纸人武士/天邪鬼军团/茨木童子入库，酒吞童子基础数据（wip） | 鬼之手空发：敌方战斗区非空时不拉人（选取的目标不动），战斗正常打战斗区驻守者。 |
| `tests/test_combat.py:1321 `test_followup_attack_on_kill` | v0.3.0 | v0.3.0 | feat(数据): 白狼/兵俑/茨木童子接入 20191212 公测开服数据 | 地狱之手：本次战斗中击杀式神后，战斗结束追加攻击生命最低的敌方式神 |
| `tests/test_combat.py:1333 `test_bench_damage_on_combat_kill` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 迁怒：茨木消灭敌方战斗区式神时，对其准备区式神各造成 2 点伤害。 |
| `tests/test_combat.py:1355 `test_retreat_after_assault` | v0.3.0 | v0.3.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 姑获鸟基础能力：攻击后移回准备区。 |
| `tests/test_combat.py:1364 `test_pre_assault_power_buff` | v0.3.0 | v0.3.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 影翼：姑获鸟每次攻击前获得 1 力量（攻击前批次，本场战斗即生效）。 |
| `tests/test_combat.py:1374 `test_haste_grant_on_ally_attack` | v0.3.0 | v0.3.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 慈乌稚子：其他己方式神攻击后，姑获鸟获得[迅捷]（一次性关键字）。 |
| `tests/test_combat.py:1384 `test_awaken_remote_no_followup` | v0.3.0 | v0.3.0 | feat(数据): 大天狗/凤凰火/姑获鸟/海坊主接入 20191212 公测开服数据 | 觉醒·姑获鸟（20191212 版）：觉醒授予[远程]（不进驻战斗区、无反击）；觉醒替换 |
| `tests/test_combat.py:1398 `test_awaken_kill_followup_attack` | v0.3.0 | v0.3.0 | feat(联机+数据): 变形/替换式神可升级且解除变形继承等级；房间10分钟无人员变动自动解散；录入200723/200820/200928平衡数据与别名'沧海刀鸣' | 觉醒·姑获鸟 20200723 版：追加"姑获鸟击杀敌方式神时，再发起一次攻击" |
| `tests/test_combat.py:1411 `test_bench_targeted_battle` | v0.3.0 | v0.3.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 天翔鹤斩（20191212 版）：指定 1 名敌方准备区式神（有目标战斗）；[贯通]溢出 |
| `tests/test_combat.py:1423 `test_bench_targeted_battle_immunity` | v0.3.0 | v0.3.0 | feat(联机+数据): 变形/替换式神可升级且解除变形继承等级；房间10分钟无人员变动自动解散；录入200723/200820/200928平衡数据与别名'沧海刀鸣' | 天翔鹤斩 20200723 版：追加"免疫战斗伤害"（battle_immunity 绑定本次战斗）， |
| `tests/test_combat.py:1435 `test_bench_targeted_battle_fallback_no_target` | v0.3.0 | v0.3.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 天翔鹤斩：敌方无未气绝准备区式神时可不带目标使用，退化为普通 |
| `tests/test_combat.py:1449 `test_defeated_response_full_battle` | v0.3.0 | v0.3.0 | feat(数据): 大天狗/凤凰火/姑获鸟/海坊主接入 20191212 公测开服数据 | 偷袭[响应]（20191212 快照）：敌方战斗区式神气绝时自动使用——无当前战斗的响应战斗牌 |
| `tests/test_combat.py:1468 `test_turn_end_response_after_queue_effects` | v0.3.0 | v0.8.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 回合结束响应排序（旧版偷袭答复3；现为合成场景，无实卡使用回合结束响应）： |
| `tests/test_combat.py:1508 `test_initiative_granted_on_attack_strikes_first` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 火吻之蛇型先攻：攻击时结算（on_before_assault）授予的先攻在伤害快照前生效 |
| `tests/test_combat.py:1533 `test_combat_card_field_summon_choice_precedes_initiative_battle` | v0.3.0 |  | fix(引擎): 战斗牌交互完成后发起战斗 | 残阳无影的选择召唤属于战斗牌效果：作答并召唤幻境后才入墓、发起一次战斗； |
| `tests/test_combat.py:1563 `test_visual_stat_refreshes_dynamic_aura_snapshot` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 生成小卡 stat 快照前必须重算动态光环，不能沿用旧缓存。 |
| `tests/test_combat.py:1581 `test_dynamic_stat_aura` | v0.3.0 |  | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 动态身材光环（stat_aura，ext dyn_power/dyn_health 通道）： |
| `tests/test_combat.py:1616 `test_combat_damage_temp_grant_insert_before_burst_followup` | v0.3.3 | v0.3.3 | fix(对局): 修复爆能时序与详情动画显示 | 战斗牌受伤临时触发按 insert 结算：原攻击后先结附破甲，爆能追加战斗再吃破甲。 |
| `tests/test_combat.py:1627 `test_destroy_on_combat_damage_transformed` | v0.3.0 | v0.3.3 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 夺命型[增强]：击杀账本（kill_total，check_defeated 单点记账）≥2 后， |
| `tests/test_combat.py:1675 `test_destroy_on_combat_damage_redirected` | v0.3.0 | v0.8.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 夺命型（裁决(6)）：战斗伤害被转移时消灭实际承受者——转移产生的新伤害事件 |
| `tests/test_combat.py:1716 `test_battle_retarget_redirects_strike_to_other_enemy` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | battle_retarget（声东击西"本次的交战目标改为另一个敌方角色并免疫战斗伤害"）： |
| `tests/test_combat.py:1770 `test_response_cancel_then_new_attack_excludes_attacker` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 声东击西响应重做（全卡盘点(16)）：响应使用终止触发响应的原战斗（交战/反击 |
| `tests/test_combat.py:1797 `test_response_cancel_vs_friendly_attacker` | v0.3.0 | v0.4.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 声东击西响应（全卡盘点(16) 括注）：因敌方效果镰鼬被己方式神攻击时也可响应—— |
| `tests/test_combat.py:1826 `test_conditional_critical_combat` | v0.4.0 | v0.4.0 | fix(卡牌): 同步原始数据修订与结算 | 义道（10020708）：攻击有破甲的式神时获得[暴击]；牌手不是式神， |
| `tests/test_combat.py:1847 `test_critical_keyword_not_stacking` | v0.3.0 | v0.4.0 | feat(引擎): 暴击/贯通/吸血定案——暴击锚定扣减生命前2、贯通修正次序重排（翻倍后口径分配）、关键字不叠加；破魔符改伤害开始时按受伤者置位（防守侧不生效）；手牌显示统一使用方式枚举usage_options（含爆能/协战子选项，预留蓄力/赐能扩展）；docs/tests精简复查 | 裁决(3)：[暴击] 不叠加生效（可临时共存多个来源）——式神已持 critical 时 |
| `tests/test_combat.py:1884 `test_battle_damage_per_event_trigger` | v0.3.0 | v0.8.0 | fix(引擎): 维护者定案——光影改单伤害事件触发、义道按[暴击]时机限定来源、连击无贯通击杀终止战斗 | 光影按单个伤害事件判定：该次伤害 >=6 才触发——贯通场合按贯通分配前的原始 |
| `tests/test_combat.py:1932 `test_unlimited_temp_grant_real_combo` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | 真实光影数据：连击两段均达到 6 伤时，每段各抽 1 并恢复。 |
| `tests/test_combat.py:1957 `test_counter_damage_matches_combat_kind` | v0.3.0 | v0.3.0 | refactor(伤害): 伤害分类三类化——战斗（含反击，counter独立kind删除改is_counter属性）/法术（法术牌效果）/其他（能力/灵咒/幻境等）；存量约20处kind:combat条件自动获得含反击口径；泷夜叉姬幻境等临时写法回正；反击击杀入账本、反击触发替身有测试锁死 | 反击伤害合并入战斗分类："受到/造成战斗伤害"条件（kind: combat）对反击同样 |
| `tests/test_combat.py:1978 `test_counter_kill_counts_kill_ledger` | v0.3.0 | v0.3.0 | refactor(伤害): 伤害分类三类化——战斗（含反击，counter独立kind删除改is_counter属性）/法术（法术牌效果）/其他（能力/灵咒/幻境等）；存量约20处kind:combat条件自动获得含反击口径；泷夜叉姬幻境等临时写法回正；反击击杀入账本、反击触发替身有测试锁死 | 反击击杀计入击杀账本（kill_total/kill_by 按消灭来源记账——三类化后反击与 |
| `tests/test_combat.py:1993 `test_stat_merge_does_not_cross_visual_boundaries` | v0.3.0 | v0.3.0 | fix(对局): 合并同源数值刷新并补充零伤害动画 | 同目标相邻增益也不能跨伤害、移动或气绝视觉事件合并。 |
| `tests/test_combat.py:2015 `test_stat_merge_does_not_cross_nested_effect_horizon` | v0.3.0 | v0.3.0 | fix(对局): 合并同源数值刷新并补充零伤害动画 | 外层增益→嵌套触发增益→外层增益即使视觉相邻，也按效果单元保留三段。 |
| `tests/test_combat.py:2036 `test_stat_merge_does_not_cross_empty_nested_effect` | v0.3.0 | v0.3.0 | fix(对局): 修正零伤去重与数值合并边界 | 外层 A→不产生视觉的嵌套效果→外层 A：执行边界本身阻止合并。 |
| `tests/test_combat.py:2055 `test_stat_merge_does_not_cross_silent_damage_step` | v0.3.0 | v0.8.0 | fix(对局): 修正零伤去重与数值合并边界 | 原始 0 伤害不产生视觉，但仍是伤害规则步骤，两侧同目标 stat 不合并。 |
| `tests/test_combat.py:2070 `test_conditional_combat_stats_not_extracted_as_base` | v0.4.0 | v0.8.0 | fix(对战): 修正结算动画与卡牌实例回手 | 条件力量/护甲不计入基础角标；不满足不提取，满足时作为战斗加成提取且只结算一次。 |

## tests/test_combat_reuse_on_defeat.py（3 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_combat_reuse_on_defeat.py:8 `test_conditional_combat_keywords_when_defeated` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_combat_reuse_on_defeat.py:25 `test_combat_card_reuses_same_instance_if_attacker_defeated` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_combat_reuse_on_defeat.py:51 `test_conditional_keyword_removal_suppresses_inherent_direct` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |

## tests/test_countdown.py（62 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_countdown.py:62 `test_ability_countdown_registered_at_game_start` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | 能力进场（对局开始）：基础能力的倒计时块注册三要素；首个回合开始已 -1。 |
| `tests/test_countdown.py:74 `test_set_countdown_replaces_ability` | v0.3.0 | v0.8.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | set_countdown：替换当前倒计时能力（initial/once 按参数，来源 = 式神 id）。 |
| `tests/test_countdown.py:93 `test_zero_resets_before_resolution` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 原版顺序：循环型先重置为初值并刷新，再执行归零块；生效后记录来源 id。 |
| `tests/test_countdown.py:108 `test_direct_countdown_self_delta_stops_at_event_budget` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 归零块直接自减也必须停止；不能在 emit 返回后继续递归归零。 |
| `tests/test_countdown.py:124 `test_once_countdown_removed_after_trigger` | v0.3.0 | v0.8.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | 一次型（once）倒计时：生效后移除而非重置。 |
| `tests/test_countdown.py:145 `test_countdown_visual_natural_zero_cycle` | v0.3.0 | v0.8.0 | feat(对局): 补齐倒计时与复活视觉事件 | 原版归零顺序依次留下减少至 0、重置初值、归零块生效前的快照。 |
| `tests/test_countdown.py:160 `test_countdown_visual_effect_delta` | v0.3.0 | v0.3.0 | feat(对局): 补齐倒计时与复活视觉事件 | 效果减少在实际字段修改后记录新值，不等待后续结算读取实时状态。 |
| `tests/test_countdown.py:175 `test_countdown_visual_register_and_form_clear` | v0.3.0 | v0.3.0 | fix(对局): 补齐倒计时移除与还原快照 | 效果注册、形态注册与形态离场分别记录最终倒计时/移除快照。 |
| `tests/test_countdown.py:193 `test_countdown_visual_upgrade_registers` | v0.3.0 | v0.3.0 | fix(对局): 补齐倒计时移除与还原快照 | 升至 1 级使倒计时能力真实进场时记录注册值。 |
| `tests/test_countdown.py:204 `test_countdown_visual_effect_level_up_reregisters` | v0.3.0 | v0.3.0 | fix(对局): 补齐效果升级倒计时快照 | 效果升级与指令升级一样，在能力重注册导致真实倒计时变化时发快照。 |
| `tests/test_countdown.py:222 `test_countdown_visual_awaken_rebinds` | v0.3.0 | v0.3.0 | fix(对局): 补齐倒计时移除与还原快照 | 觉醒替换倒计时能力后记录觉醒倒计时，而非中间清除状态。 |
| `tests/test_countdown.py:239 `test_countdown_visual_revive_reregisters` | v0.3.0 | v0.3.0 | fix(对局): 补齐倒计时移除与还原快照 | 复活先显示未复活倒计时能力，再记录能力重注册与同批自然减少。 |
| `tests/test_countdown.py:257 `test_countdown_visual_transform_restore_only_real_changes` | v0.3.0 | v0.3.0 | fix(对局): 补齐倒计时移除与还原快照 | 变形移除、还原继续剩余倒计时均发快照；无倒计时实体变形不产生假动画。 |
| `tests/test_countdown.py:276 `test_countdown_visual_once_zero_removes` | v0.3.0 | v0.3.0 | feat(对局): 补齐倒计时与复活视觉事件 | 一次型归零在生效快照后记录移除状态，而非残留实时倒计时。 |
| `tests/test_countdown.py:296 `test_revive_countdown_visual_zero_then_revive` | v0.3.0 | v0.3.0 | feat(对局): 补齐倒计时与复活视觉事件 | 自然复活先展示气绝中的 0，再展示已复活快照。 |
| `tests/test_countdown.py:318 `test_revive_countdown_visual_effect_delta_paths` | v0.3.0 | v0.8.0 | feat(对局): 补齐倒计时与复活视觉事件 | revive 与 include_revive 两条效果路径都记录复活倒计时变化。 |
| `tests/test_countdown.py:346 `test_countdown_replaced_during_zero_keeps_new` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 旧能力虽在归零前重置，但不得覆盖归零块内新注册的能力。 |
| `tests/test_countdown.py:361 `test_countdown_delta_immediate_zero_and_increase` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | countdown_delta 减到 ≤0 立即走归零流程（与回合开始批次同路径）；增加则延长。 |
| `tests/test_countdown.py:380 `test_form_replaces_ability_countdown` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | 形态结附授予的倒计时替换能力倒计时；形态离场仅清除形态授予的倒计时—— |
| `tests/test_countdown.py:403 `test_form_countdown_zero_records_history` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | 形态倒计时归零：来源记账为形态牌 id；离场后倒计时清除。 |
| `tests/test_countdown.py:419 `test_defeat_clears_and_revive_reregisters` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | 气绝清除倒计时能力；复活时能力进场重新注册（复活当回合的回合开始批次仍会 -1）。 |
| `tests/test_countdown.py:436 `test_upgrade_to_level1_registers` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | 升 1 级在场：0 级式神的能力进场，注册其倒计时能力块。 |
| `tests/test_countdown.py:449 `test_awaken_replaces_countdown` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | 觉醒替换：注册觉醒牌的倒计时能力块（来源 = 觉醒牌 id），替换基础能力倒计时。 |
| `tests/test_countdown.py:474 `test_recast_recorded_spell` | v0.3.0 | v0.8.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | 使用法术→记录并注册 once 倒计时；归零凭空生成同名牌免费自动使用（非从手牌）。 |
| `tests/test_countdown.py:506 `test_retreat_moves_back_to_bench` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | retreat：战斗区式神移回准备区（准备区式神为空操作）。 |
| `tests/test_countdown.py:523 `test_discard_by_shikigami` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | discard：弃掉手牌中来源式神所属的牌，其他式神的牌保留。 |
| `tests/test_countdown.py:537 `test_gain_orb` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | gain_orb：控制者获得鬼火，发出 on_orb_changed。 |
| `tests/test_countdown.py:551 `test_step_condition_skips_step` | v0.3.0 | v0.3.0 | feat(引擎): 式神级倒计时框架与机制地基模型扩展（阶段A0-A2） | Step 级条件：结算时求值，不满足则跳过该 step（其余步骤照常）。 |
| `tests/test_countdown.py:603 `test_countdown_cycle_projectile` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 风符·破：己方回合开始 -1，归零先重置再触发；投射优先命中战斗区式神。 |
| `tests/test_countdown.py:631 `test_projectile_falls_back_to_player` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 风符·破：敌方战斗区为空时，投射退回敌方牌手。 |
| `tests/test_countdown.py:644 `test_player_shield_on_countdown` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 风符·护：倒计时触发，己方牌手获得 5 护甲（回合开始清甲之后）。 |
| `tests/test_countdown.py:657 `test_assault_boost_assault_only` | v0.3.0 | v0.4.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 风符·势：鼓舞登记出击加成；战斗牌不消耗；出击时力量本次生效、护甲保留。 |
| `tests/test_countdown.py:683 `test_boost_on_combat_card_consumes_boost` | v0.3.0 | v0.4.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 不夜之舞（boost_on_combat_card 旗标）：战斗牌发起的攻击也获得并消耗出击加成； |
| `tests/test_countdown.py:705 `test_boost_no_consume_keeps_boosts` | v0.3.0 | v0.4.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 离殇之舞（boost_no_consume 旗标）：出击照常获得出击加成，但加成不清空—— |
| `tests/test_countdown.py:725 `test_inspire_bonus_adds_to_basic_boost` | v0.3.0 | v0.4.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 觉醒·不知火（inspire_bonus 旗标）：[鼓舞]（basic_boost）数值额外 +1/+1； |
| `tests/test_countdown.py:745 `test_destroy_form_triggers_countdown_and_draw` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 罡风：消灭一目连的形态触发其倒计时（破投射 3），并抽两张牌。 |
| `tests/test_countdown.py:764 `test_replace_form_triggers_countdown` | v0.3.0 | v0.3.0 | feat: 倒计时系统与一目连全卡（4 式神 32 卡第四批） | 形态替换：旧形态（破）离场同样触发倒计时效果。 |
| `tests/test_countdown.py:778 `test_form_leave_zero_max_health_defeats` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 形态离场上限≤0 气绝（全卡盘点(20)，一目连形态替换场合）：_destroy_form 身材 |
| `tests/test_countdown.py:794 `test_defeat_form_destruction_still_triggers` | v0.3.0 | v0.3.0 | fix: 气绝流程消灭形态早于能力离场；CLI 生命修正与觉醒名显示 | 一目连气绝：形态随之消灭并清除倒计时；消灭形态早于能力离场（rules.md ch7 step 3/6）， |
| `tests/test_countdown.py:812 `test_destroy_enemy_combat` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 风符·湮：倒计时触发，直接消灭敌方战斗区式神。 |
| `tests/test_countdown.py:828 `test_instance_counter_target_scaling` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 风符·龙：实例计数器——每次触发后目标数 +1（1 → 2 个随机敌方角色）。 |
| `tests/test_countdown.py:856 `test_form_self_destruct_turn_end` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 风符·瞬：回合结束自毁（形态能力块）；无倒计时效果，离场为空操作。 |
| `tests/test_countdown.py:873 `test_awaken_generate_and_attach_trigger_countdown` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 觉醒·一目连：+2 永久力量、生成 1 张形态牌；觉醒后形态进场也触发倒计时。 |
| `tests/test_countdown.py:902 `test_generate_three_combat_cards` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 杀念：随机生成 3 张妖刀姬的战斗牌置入手牌（可重复）。 |
| `tests/test_countdown.py:944 `test_countdown_proc_buffs_before_launched_attack` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | on_countdown_proc（烈/刚型"当触发[倒计时]能力时"）：即时时机先于归零块结算—— |
| `tests/test_countdown.py:967 `test_countdown_proc_next_battle_keyword` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | on_countdown_proc + grant_keyword scope="next_battle"（斩型"本次攻击获得[必杀]"）： |
| `tests/test_countdown.py:994 `test_next_battle_immunity_full_battle` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | grant_immunity scope="next_battle"（觉醒·山风型"本次战斗免疫战斗伤害"）： |
| `tests/test_countdown.py:1015 `test_countdown_reduced_original_attack_buff` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | on_countdown_reduced + attack_buff 动态力量 {event: original}（势型"当倒计时 |
| `tests/test_countdown.py:1040 `test_countdown_overkill_memo_and_holders_enhance` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 突型：countdown_delta 动态减少量 {base: 2, countdown_holders: friendly_others, |
| `tests/test_countdown.py:1070 `test_countdown_sum_repeat` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 岚型：repeat count={"countdown_sum": true} = 己方所有式神当前倒计时总和 |
| `tests/test_countdown.py:1094 `test_awakened_countdown_share` | v0.3.0 | v0.8.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 觉醒·山风型共享：任何己方减少倒计时效果（含在场能力来源）对山风以外 |
| `tests/test_countdown.py:1182 `test_awakened_countdown_share_delay_horizon` | v0.3.0 | v0.8.0 | feat(引擎): 觉醒山风倒计时共享扩域——任意己方减少倒计时效果（含在场能力/无倒计时目标）复制生效，复制延时界精确化 | 觉醒·山风复制延时界 = 引起该次减少的结算单元（定案）：在场能力块引起的减少 |
| `tests/test_countdown.py:1244 `test_next_battle_immunity_nested_default` | v0.3.0 | v0.3.0 | fix(引擎): 月夜幻响批次12条暂定项按维护者定案对齐 | next_battle 免疫消费时 nested 缺省 True（维护者答复(10) 定案：默认覆盖本战斗内 |
| `tests/test_countdown.py:1260 `test_next_battle_lethal_nested_effective` | v0.3.0 | v0.3.0 | refactor(引擎): 幻境耐久定名intensity；斩/觉醒·山风范围统一为含嵌套战斗 | 斩型"本次攻击获得[必杀]"（维护者改判：范围与觉醒·山风免疫一致——持续到该次 |
| `tests/test_countdown.py:1308 `test_turn_start_countdown_entry_order_after_transform` | v0.3.0 | v0.3.0 | feat(引擎): 进场顺序规则——变形/还原再进场排本队最后，倒计时批次按进场顺序处理 | 进场顺序规则（维护者定案）：再进场（变形为变形物、解除变形还原）排到本队最后， |
| `tests/test_countdown.py:1336 `test_turn_start_countdown_entry_order_seat_default` | v0.3.0 | v0.3.0 | feat(引擎): 进场顺序规则——变形/还原再进场排本队最后，倒计时批次按进场顺序处理 | 对照：未变形时进场顺序 = 座位顺序——山风类（座位在前）倒计时先处理： |
| `tests/test_countdown.py:1356 `test_revive_keeps_entry_order` | v0.3.0 | v0.3.0 | feat(引擎): 幻境机制框架+进场顺序答复(1)-(6)定案对齐 | 答复(1)：气绝复活不改变实体进场顺序（entry_order 保持原值）。 |
| `tests/test_countdown.py:1367 `test_summon_entry_order_newest` | v0.3.0 | v0.3.0 | feat(引擎): 幻境机制框架+进场顺序答复(1)-(6)定案对齐 | 答复(2)：召唤物 = 新进场者，entry_order 排本队最后。 |
| `tests/test_countdown.py:1380 `test_replace_entry_order_newest` | v0.3.0 | v0.3.0 | feat(引擎): 幻境机制框架+进场顺序答复(1)-(6)定案对齐 | 答复(3)：式神替换（replace）的替换物 = 新进场者，entry_order 排本队最后。 |
| `tests/test_countdown.py:1398 `test_ability_entry_order_drives_trigger` | v0.3.0 | v0.3.0 | feat(引擎): 幻境机制框架+进场顺序答复(1)-(6)定案对齐 | 答复(4)：同时机能力按"能力进场序号"排序而非座位——后登记者后触发； |
| `tests/test_countdown.py:1419 `test_countdown_batch_dynamic_new_entrant` | v0.3.0 | v0.3.0 | feat(引擎): 幻境机制框架+进场顺序答复(1)-(6)定案对齐 | 答复(5)：回合开始倒计时批次动态取序——批次结算中被复活（倒计时重新进场） |
| `tests/test_countdown.py:1447 `test_untransform_ability_reentry_sequence` | v0.3.0 | v0.3.0 | feat(引擎): 幻境机制框架+进场顺序答复(1)-(6)定案对齐 | 答复(6)：解除变形还原时，基础/觉醒能力 → 形态能力 → 卡牌赋予的延迟能力 |

## tests/test_damage.py（94 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_damage.py:47 `test_shield_gain_loss_clamped` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 获得/失去护甲：失去只能扣已有的同向值（不能减到反向、不持有则终止）。 |
| `tests/test_damage.py:61 `test_fragile_gain_loss_clamped` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 获得/失去破甲：破甲为负值；失去破甲只能扣已有的破甲。 |
| `tests/test_damage.py:76 `test_gain_cancels_opposite` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 获得先抵消反向值再盈余同向：3 破甲获得 5 护甲 → 2 护甲（反之亦然）。 |
| `tests/test_damage.py:89 `test_shield_changed_event_carries_kind` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | on_shield_changed payload 带 kind 区分方向（获得护甲/获得破甲属不同事件）。 |
| `tests/test_damage.py:107 `test_fragile_boosts_damage_then_zeroed` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 伤害批次 4：受伤者持有破甲 → 伤害 += 破甲值，破甲归零。 |
| `tests/test_damage.py:118 `test_piercing_skips_fragile` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 贯通修正跳过破甲计算（只吸收正护甲）：破甲不消耗、伤害不增加。 |
| `tests/test_damage.py:129 `test_pierce_removes_armor_only` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 穿刺（造成伤害前）：只移除正护甲/屏障，不动破甲；破甲仍加成后续伤害。 |
| `tests/test_damage.py:147 `test_turn_start_clears_both_directions` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 回合开始双向清除护甲/破甲；keep_shield 仅保留正值部分。 |
| `tests/test_damage.py:164 `test_fragile_to_damage_anchor` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 碧羽散华锚点（全卡盘点(9)+维护者修正）：获得破甲事件的来源是**结附了 |
| `tests/test_damage.py:188 `test_heal_capped_by_lost_health` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 治疗量 = min(治疗量, 已损失生命）。 |
| `tests/test_damage.py:200 `test_heal_zero_fires_on_heal_not_after` | v0.3.0 | v0.3.0 | fix(引擎): 治疗时机分层、鬼火重复语义与变化事件、觉醒前倒计时、turn 免疫清理 | 满血治疗（实际恢复 0）：治疗前照常发出，治疗时 on_heal 仍触发，治疗后 on_after_heal 不触发。 |
| `tests/test_damage.py:216 `test_heal_event_order` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 治疗事件顺序：on_before_heal（即时）→ on_heal → on_after_heal（均延时）。 |
| `tests/test_damage.py:232 `test_defeated_and_dying_no_heal` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 气绝/濒死者不受治疗（管线早退，不产生事件）。 |
| `tests/test_damage.py:256 `test_lifesteal_heals_player_after_damage` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 吸血：来源式神造成伤害后（延时、优先级 1 锚点）为控制者牌手恢复等量生命。 |
| `tests/test_damage.py:276 `test_lifesteal_ability_damage` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | 吸血传导（灵视形态 [吸血]）：能力伤害（on_card_played → damage 敌方牌手） |
| `tests/test_damage.py:295 `test_dying_marked_before_defeat_event` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 伤害扣减生命至 ≤0 → 先标 dying，气绝事件延时；check_defeated 清除 dying。 |
| `tests/test_damage.py:307 `test_dying_no_damage_not_targetable_not_destroyed` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 濒死者：不受伤害、不进随机/选择目标池、不能再次被消灭。 |
| `tests/test_damage.py:330 `test_dying_can_assault` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 濒死者可以攻击（气绝事件延时的窗口内仍可发起战斗）。 |
| `tests/test_damage.py:340 `test_on_before_defeat_insert` | v0.3.0 | v0.8.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 气绝前/消灭前 1：即时时机，先于形态消灭与气绝后事件。 |
| `tests/test_damage.py:358 `test_on_before_defeat_fires_for_destroy` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 直接消灭（非伤害）同样经过气绝前 1。 |
| `tests/test_damage.py:372 `test_defeated_only_perm_buffs_apply` | v0.3.0 | v0.3.0 | feat(引擎): 破甲合并、治疗管线与吸血、濒死与气绝前1（阶段A3-A5） | 已气绝式神：非永久 buff 不生效，perm 照常（perm 生命不上调当前生命）。 |
| `tests/test_damage.py:423 `test_boost_damage_ability` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | boost_damage：伤害开始时点改写事件中伤害 +1（只增）。 |
| `tests/test_damage.py:432 `test_boost_damage_source_mismatch_noop` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 负面对照：来源不是持有者（source_shikigami:self 不满足）不增幅。 |
| `tests/test_damage.py:442 `test_boost_damage_kind_filter` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 负面对照：战斗伤害（kind=combat，含反击）不匹配条件，不增幅。 |
| `tests/test_damage.py:453 `test_boost_damage_zero_noop` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | boost_damage amount=0：空操作（伤害值不变）。 |
| `tests/test_damage.py:472 `test_victim_player_enemy` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | victim_player：消灭敌方式神后对其牌手造成 2 伤。 |
| `tests/test_damage.py:485 `test_victim_player_friendly` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | victim_player：消灭己方式神则对己方牌手造成伤害。 |
| `tests/test_damage.py:511 `test_effect_immunity_enemy_source` | v0.3.0 | v0.3.0 | feat(数据): 凤凰火/山童/姑获鸟/青行灯落地（13 式神 91 卡）+ 非战斗伤害免疫扩展 | 免疫敌方非战斗伤害：敌方来源的 effect 伤害被免疫。 |
| `tests/test_damage.py:520 `test_effect_immunity_friendly_or_none_source_not` | v0.3.0 | v0.3.0 | feat(数据): 凤凰火/山童/姑获鸟/青行灯落地（13 式神 91 卡）+ 非战斗伤害免疫扩展 | from=enemy 限定：己方来源与无来源的 effect 伤害不免疫。 |
| `tests/test_damage.py:532 `test_effect_immunity_not_combat` | v0.3.0 | v0.3.0 | feat(数据): 凤凰火/山童/姑获鸟/青行灯落地（13 式神 91 卡）+ 非战斗伤害免疫扩展 | 非战斗伤害免疫（kind=effect 条目）不覆盖战斗伤害（combat 含反击， |
| `tests/test_damage.py:543 `test_effect_immunity_covers_spell_damage` | v0.3.0 | v0.3.0 | refactor(伤害): 伤害分类三类化——战斗（含反击，counter独立kind删除改is_counter属性）/法术（法术牌效果）/其他（能力/灵咒/幻境等）；存量约20处kind:combat条件自动获得含反击口径；泷夜叉姬幻境等临时写法回正；反击击杀入账本、反击触发替身有测试锁死 | 非战斗伤害免疫覆盖法术伤害（三类化口径：法术属非战斗伤害——觉醒·山童 |
| `tests/test_damage.py:556 `test_immunity_after_armor_and_barrier` | v0.3.0 | v0.3.0 | fix(引擎): 免疫判定后移至护甲计算后优先级3——转移链定终后按最终受伤者判定，转移伤害可被免疫拦截 | 屏障/护甲计算先于免疫：免疫目标的屏障照常抵消（消耗）、护甲照常吸收， |
| `tests/test_damage.py:575 `test_lethal_delayed_defeat` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 必杀：造成伤害后受伤者延时结算气绝（不提前标濒死——剩余生命 >0 也气绝）； |
| `tests/test_damage.py:598 `test_lethal_not_damage_property` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 必杀不是伤害属性：伤害被免疫（未造成）则不触发；与伤害免疫/屏障等无关。 |
| `tests/test_damage.py:614 `test_overheal_converts_on_friendly_heal` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 过量治疗转化（海坊主）：on_heal payload 带 overheal = 治疗量-实际治疗量； |
| `tests/test_damage.py:656 `test_heal_reversal_to_enemy` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 治疗反转（法界唯心，裁决(10)）：来源己方、执行者敌方的治疗事件"治疗前" |
| `tests/test_damage.py:686 `test_heal_trigger_abilities_once_per_turn` | v0.3.0 | v0.8.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 恢复触发型能力（青坊主/禅心）：挂治疗后 on_after_heal——己方任意角色实际恢复 |
| `tests/test_damage.py:755 `test_damage_total_memo_heal` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 伤害合计 memo（巨浪）：damage 记录 last_damage_total（扣减生命口径，护甲吸收 |
| `tests/test_damage.py:787 `test_parallel_damage_and_immune_share_visual_group` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | （无 docstring） |
| `tests/test_damage.py:802 `test_parallel_damage_and_other_immune_share_visual_group` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | （无 docstring） |
| `tests/test_damage.py:827 `test_sequential_single_damage_queues_use_distinct_visual_groups` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_damage.py:843 `test_piercing_overflow_shares_visual_group_and_stat_wave` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_damage.py:862 `test_damage_parallel_queue` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 并行伤害通道（群鸦乱舞）：parallel=true 的 damage 把全部目标的伤害事件放进 |
| `tests/test_damage.py:898 `test_side_of_last_heal_pool` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | side_of_last_heal 池（佛光）：为上一步治疗目标所属方的所有角色恢复。 |
| `tests/test_damage.py:915 `test_heal_player_triggers_self_heal` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 灵能（裁决(1)）：挂治疗后 on_after_heal——来源式神为所属牌手实际恢复生命时， |
| `tests/test_damage.py:944 `test_damage_to_fragile_conversion` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 清姬型伤害转化（伪关键字 damage_to_fragile）：来源持标记且受伤者无破甲 → |
| `tests/test_damage.py:968 `test_blessing_negates_enemy_spell_damage` | v0.3.0 | v0.5.2 | fix(引擎): 答复(4)(5)(7)落实——吸取选目标、森佑灵引命中洗牌、庇佑仅抵消法术伤害（DamageEvent spell 分类）；search_deck shuffle 参数删除；docs/questions 归档 | 庇佑（消耗型关键字）：抵消一次敌方造成的法术伤害（法术牌效果伤害，kind=spell） |
| `tests/test_damage.py:997 `test_crit_attribute_effect_damage_doubles` | v0.3.0 | v0.5.2 | fix(伤害): 暴击与伤害类型解耦——携带暴击属性的任意类型伤害事件均翻倍（反击仍豁免）；破魔符给效果伤害赋予暴击贯通的场景按新口径生效 | 来源式神的 critical 关键字仍使普通效果伤害翻倍，与破魔标记新门控无关。 |
| `tests/test_damage.py:1011 `test_crit_pierce_mark_effect_damage_not_double` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 破魔标记只增强来源式神的非反击攻击，普通效果伤害不再获得暴击。 |
| `tests/test_damage.py:1021 `test_counter_damage_doubled_by_crit` | v0.3.0 | v0.5.2 | fix(伤害): 反击伤害携带暴击属性同样翻倍（义道反击天然不可达、豁免删除无行为变化）；docs: rules.md继续精简至1397行+terminology灵咒过时表述修正 | 反击携带暴击属性同样翻倍（2026-08 裁决：[暴击]是伤害事件本身的属性，反击 |
| `tests/test_damage.py:1034 `test_buff_health_negative_clamps_current` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 墨笔夺魂型"降低生命"：上限下调同步钳当前生命；上限降至不大于 0 目标气绝。 |
| `tests/test_damage.py:1053 `test_fragile_kept_by_enemy_awaken` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 觉醒·清姬型破甲保留（keep_enemy_fragile 标记觉醒牌在场）：己方回合开始时 |
| `tests/test_damage.py:1072 `test_transfer_fragile` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 腐坏直拳型破甲转移：来源破甲等量转移给每个目标（多名各获全量、非分配）后 |
| `tests/test_damage.py:1100 `test_keep_fragile_form_scoped` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 肿胀体质型破甲保留（keep_fragile）：形态在场时破甲不随己方回合开始清除； |
| `tests/test_damage.py:1121 `test_fragile_of_as_combat_power` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 僵硬扑击型：战斗牌获得等同于自身破甲量的战力（amount {"fragile_of": "self"}， |
| `tests/test_damage.py:1138 `test_card_aura_damage_boost` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 寒冬之心型卡牌光环伤害加成（tag 通道 + damage_boost + scope="game"）： |
| `tests/test_damage.py:1162 `test_on_damage_source_condition_any_kind` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 原初能力型：on_damage 以来源匹配（{source_shikigami: self}），不分伤害种类—— |
| `tests/test_damage.py:1182 `test_cap_damage_fixed_value` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 雪融之时型受伤上限：cap_damage to=<int> 将本次伤害面板值封顶定值—— |
| `tests/test_damage.py:1205 `test_cap_damage_after_armor_at_before_health` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 雪融之时（全卡盘点(13)）：伤害上限挂"扣减生命前"——护甲先吸收、余量再封 3 |
| `tests/test_damage.py:1218 `test_fragile_on_damage_gated_by_dying` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 跳跳弟弟基础/觉醒能力（全卡盘点(2)）："若跳跳弟弟生命>0"门控——致死伤害 |
| `tests/test_damage.py:1237 `test_on_after_heal_player_side_condition` | v0.3.0 | v0.3.0 | fix(引擎): 月夜幻响批次12条暂定项按维护者定案对齐 | on_after_heal（治疗后，延时时机）牌手条件组合 {target_kind: player, |
| `tests/test_damage.py:1261 `test_on_after_heal_zero_amount_not_triggers` | v0.3.0 |  | fix(引擎): 月夜幻响批次12条暂定项按维护者定案对齐 | 恢复量为 0 不触发"治疗后"（on_after_heal——维护者答复(1) 定案：0 治疗不触发）； |
| `tests/test_damage.py:1287 `test_lifesteal_between_combo_strikes_and_piercing_parallel_damage` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 先攻吸血早于交战；贯通对式神与牌手各治疗一次，并先于第二段攻击。 |
| `tests/test_damage.py:1320 `test_delayed_lifesteal_grant_stacks` | v0.3.0 |  | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 初拥型"本回合获得造成战斗伤害时为其牌手恢复等量生命"（delay_grant bind=chosen |
| `tests/test_damage.py:1367 `test_delayed_lifesteal_grant_combat_only` | v0.3.0 | v0.3.0 | fix(引擎): 月夜幻响批次12条暂定项按维护者定案对齐 | 初拥型延迟吸血限战斗伤害类别（kind: combat，维护者答复(9) 定案；三类化合并后 |
| `tests/test_damage.py:1406 `test_card_aura_lifesteal_on_spell_damage` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 猩红之月型"你的法术牌获得[吸血]"：card_aura(keywords=["lifesteal"], |
| `tests/test_damage.py:1434 `test_damage_redirect_to_player` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 血蝠之盾型伤害转移（grant_redirect）：下一次将受到的伤害以其牌手为受伤者重新 |
| `tests/test_damage.py:1467 `test_damage_redirect_after_armor` | v0.3.0 | v0.8.0 | fix(引擎): 月夜幻响批次12条暂定项按维护者定案对齐 | 伤害转移挂点 = 护甲计算后批次优先级 2（rules.md 第五章步骤6②，维护者答复(5) 定案）： |
| `tests/test_damage.py:1495 `test_grant_redirect_after_piercing_does_not_double_critical_twice` | v0.8.0 | v0.8.0 | fix(结算): 修正伤害转移并修复抽牌动画与 portrait 适配 | 挂账转移与能力转移共用批次完成状态：贯通暴击不得在给牌手时再翻倍。 |
| `tests/test_damage.py:1511 `test_combat_immunity_nested_scope` | v0.3.0 | v0.8.0 | fix(引擎): 月夜幻响批次12条暂定项按维护者定案对齐 | 作用域战斗伤害免疫的嵌套覆盖（维护者答复(10) 定案）：nested=True 的免疫条目 |
| `tests/test_damage.py:1553 `test_cancel_damage_after_shield_lethal_gate` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 同生共死重做（全卡盘点(17)）：致死判定按护甲计算后伤害值（damage_lethal 读 |
| `tests/test_damage.py:1584 `test_cancel_damage_triggers_even_when_immune` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 同生共死（全卡盘点(17)）：免疫类效果固定在"护甲计算后"批次最晚（优先级 3） |
| `tests/test_damage.py:1601 `test_cancel_damage_energy_free_bypass` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 同生共死免单豁免（全卡盘点(17)）：本回合觉醒·日和坊免单名额未用时不检测 |
| `tests/test_damage.py:1645 `test_damage_redirect_preserves_pending_critical_once` | v0.8.0 | v0.8.0 | fix(结算): 修正伤害转移并修复抽牌动画与 portrait 适配 | 非贯通暴击尚未到扣减生命前批次就转移：新承伤者只承受一次翻倍。 |
| `tests/test_damage.py:1657 `test_damage_redirect_after_piercing_does_not_double_critical_twice` | v0.8.0 | v0.8.0 | fix(结算): 修正伤害转移并修复抽牌动画与 portrait 适配 | 贯通已在分配前执行暴击：转移后保留事件属性，但不重复翻倍。 |
| `tests/test_damage.py:1671 `test_piercing_overflow_finishes_before_shikigami_defeat` | v0.8.0 | v0.8.0 | fix(结算): 修正伤害转移并修复抽牌动画与 portrait 适配 | 贯通溢出与式神段同队并行：牌手受伤完成后才生成式神气绝。 |
| `tests/test_damage.py:1690 `test_damage_parallel_redirect_dying_taker` | v0.3.0 | v0.8.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 并行×转移互动（裁决 2(1)，羽刃暴风式并行 AOE）：被转移到的实际承伤者在 |
| `tests/test_damage.py:1711 `test_damage_parallel_deparallelize_on_fragile_conversion` | v0.3.0 | v0.6.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 并行中途转队列（裁决 2(1)，清姬-淬毒）：来源持伤害转化能力 |
| `tests/test_damage.py:1748 `test_player_heals_are_parallel` | v0.6.0 | v0.6.0 | fix(对局): 修正调度交互与牌库动画结算 | 佛印对双方牌手同批恢复，两个治疗前时点均先于任何治疗时。 |
| `tests/test_damage.py:1766 `test_card_heal_triggers_after_whole_effect` | v0.6.0 | v0.6.0 | fix(对局): 修正调度交互与牌库动画结算 | 佛光全部治疗完成后，青坊主再按己方牌手实际恢复次数逐个触发。 |
| `tests/test_damage.py:1779 `test_heal_parallel_queue` | v0.3.0 | v0.6.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 并行治疗通道（裁决 2(1)，佛光第二段"为其操控者的所有角色"）：parallel |
| `tests/test_damage.py:1801 `test_heal_parallel_converted_to_sequential_damage` | v0.3.0 | v0.3.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 法界唯心下的并行治疗（裁决 2(1)，佛光）：并行治疗在"治疗前"被转化 |
| `tests/test_damage.py:1833 `test_zero_damage_visual_from_positive_damage` | v0.3.0 | v0.3.0 | fix(对局): 合并同源数值刷新并补充零伤害动画 | 正伤害被防护/减伤/覆写/封顶归零：只发一个 -0，不进入实际伤害规则。 |
| `tests/test_damage.py:1866 `test_zero_damage_visual_excludes_non_damage_terminations` | v0.3.0 | v0.3.0 | fix(对局): 合并同源数值刷新并补充零伤害动画 | 原始 0、免疫、终止、转移与转化均不补发 -0。 |
| `tests/test_damage.py:1890 `test_zero_damage_visual_emitted_once_per_event` | v0.3.0 | v0.8.0 | fix(对局): 修正零伤去重与数值合并边界 | 减 3→增 3→减 3，及护甲归零后的后续修正，同一事件都只发一个 -0。 |
| `tests/test_damage.py:1913 `test_pre_shield_0_and_before_health_3_event_order` | v0.8.0 | v0.8.0 | feat(引擎): 增加派系伤害时点与倍率修正 | 同派系 4 伤先由守护减为 3，再由觉醒面灵气型能力减半向上取整为 2。 |
| `tests/test_damage.py:1942 `test_before_health_3_after_critical_for_normal_and_piercing` | v0.8.0 | v0.8.0 | feat(引擎): 增加派系伤害时点与倍率修正 | 普通与贯通路径均为 3 暴击至 6、基础减伤至 5、最终减半向上取整至 3。 |
| `tests/test_damage.py:1961 `test_pre_shield_0_double_precedes_combat_fragile_conversion` | v0.8.0 | v0.8.0 | feat(引擎): 增加派系伤害时点与倍率修正 | 不同派系反击在护甲计算前 0 翻倍，随后仍由毒蚀转化为等量破甲。 |
| `tests/test_damage.py:1992 `test_zero_damage_visual_piercing_and_segmented_protection` | v0.3.0 | v0.8.0 | fix(对局): 修正零伤去重与数值合并边界 | 贯通护甲归零与森罗之阵分段保护归零均只向原受伤者发一个 -0。 |
| `tests/test_damage.py:2017 `test_real_faction_damage_base_and_awakened_replacement` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 正式面灵气基础/觉醒按当前派系增减或缩放伤害，觉醒替换而非叠加基础能力。 |
| `tests/test_damage.py:2038 `test_real_awakened_faction_half_after_guard_and_rounds_up` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 觉醒面灵气同派系受伤：4 先由鸮之守护减至 3，再最终减半向上取整为 2。 |
| `tests/test_damage.py:2054 `test_real_awakened_faction_double_precedes_combat_fragile` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 不同派系攻击在护甲计算前 0 翻倍，再被响应毒蚀转化为等量破甲。 |
| `tests/test_damage.py:2080 `test_revive_countdown_memo_and_repeat_base_addition` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装阿修罗己方伤害体系 | revive 在复活清倒计时前写 memo；repeat 的 memo 次数可与基础一次相加。 |
| `tests/test_damage.py:2104 `test_recursive_projectile_cycle_is_capped` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 初版鬼使白在双方锁血时互相投射，递归事件必须在统一入口截断。 |

## tests/test_data.py（153 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_data.py:29 `test_persistent_stat_gains_are_not_permanent_by_default` | v0.8.1 | v0.8.1 | feat(版本): 完成 0.8.1 界面与结算修正 | 未写“永久”的非光环力量/生命增益只走临时层，复活不保留。 |
| `tests/test_data.py:48 `test_yaml_faction_codes_normalize_only_faction_fields` | v0.8.1 | v0.8.1 | feat(版本): 完成 0.8.1 界面与结算修正 | 英文派系代码仅在派系语义字段映射，文本与颜色外观值保持原样。 |
| `tests/test_data.py:73 `test_description_quote_conversion` | v0.3.0 | v0.8.1 | refactor(文本): 统一卡牌描述嵌套引号 | （无 docstring） |
| `tests/test_data.py:82 `test_quote_migration_preserves_file_bytes` | v0.3.0 | v0.3.0 | refactor(文本): 统一卡牌描述嵌套引号 | （无 docstring） |
| `tests/test_data.py:115 `test_card_identity_matches_raw` | v0.3.0 | v0.3.0 | fix(数据): 校正山兔卡牌身份映射 | 山兔 05–08 的 id、名称与 20191212 基础数据一一对应。 |
| `tests/test_data.py:123 `test_no_unwritten_base_effect` | v0.3.0 | v0.3.0 | fix(对局): 修正运势交互与全卡版本数据 | 增强才生效的牌在未转化时不应携带原文没有的常规效果。 |
| `tests/test_data.py:128 `test_combat_keyword_ids_match_raw` | v0.3.0 | v0.3.0 | fix(对局): 修正运势交互与全卡版本数据 | [贯通]使用 piercing；pierce 是另一个[穿刺]关键字，不得混用。 |
| `tests/test_data.py:196 `test_base_ability_full_cycle` | v0.3.0 | v0.3.0 | feat(数据): 大天狗（100104）8 卡与基础/觉醒倒计时能力（阶段B-1） | 用法术→记录+一次型[倒计时2]→归零凭空免费复用同名牌（不耗火、非从手牌） |
| `tests/test_data.py:219 `test_record_lost_on_defeat` | v0.3.0 | v0.3.0 | feat(数据): 大天狗（100104）8 卡与基础/觉醒倒计时能力（阶段B-1） | 气绝丢失：倒计时能力与 recorded_card 随气绝清除；复活后不再具有， |
| `tests/test_data.py:244 `test_projectile_retreats_damaged_to_bench` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 投射命中战斗区式神：受伤者移回准备区（伤害"造成伤害后"立即插入移动，裁决(7)）。 |
| `tests/test_data.py:256 `test_projectile_insert_retreat_before_defeat` | v0.3.0 | v0.3.0 | feat(平衡性+盘点): 落实thoughts全卡盘点(1)-(11)——森罗之阵两段式贯通防护（on_pre_shield_1）、伤害插入帧（风神一扇/引燃）、鬼之手选取目标与无目标战斗分离、drain深度门控修嵌套排水截断；姑获鸟20200722四卡快照+best改标、雪女快照日期订正；文档同步 | 风神一扇（裁决(7) 测试例）：觉醒鸦天狗 2 生命受投射 2 伤→濒死即移回准备区 |
| `tests/test_data.py:278 `test_yuji_atomic_into_combat` | v0.3.0 | v0.8.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 羽迹（全卡盘点）：整卡一段结算（mode=atomic）+ 单向移入（into_combat）。 |
| `tests/test_data.py:314 `test_lasting_stun_release_subject_only` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 英雄无畏（全卡盘点+裁决 2(2)）：持续眩晕解除时机 = 鸦天狗"使用牌前" |
| `tests/test_data.py:366 `test_first_dance_draw_on_assault_only` | v0.3.0 | v0.8.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 初会之舞（全卡盘点）：仅"因出击而发起攻击"时该出击式神获得"对敌方牌手造成 |
| `tests/test_data.py:403 `test_transform_after_ten_spells` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 本局使用 10 张法术后增强生效：打出消灭所有敌方式神（计数含吾即正义之外的法术）。 |
| `tests/test_data.py:417 `test_no_effect_before_transform_threshold` | v0.3.0 | v0.3.0 | feat(数据): 大天狗/凤凰火/姑获鸟/海坊主接入 20191212 公测开服数据 | 9 张法术时增强未生效：打出无效果（开服版吾即正义无基础效果、无[瞬发]）。 |
| `tests/test_data.py:431 `test_shield_active_and_delayed` | v0.3.0 | v0.3.0 | feat(数据): 大天狗（100104）8 卡与基础/觉醒倒计时能力（阶段B-1） | 主动使用：目标 +2 护甲；下个己方回合开始再 +2（回合开始先清护甲，延迟能力后结算）。 |
| `tests/test_data.py:443 `test_shield_response_on_assault` | v0.3.0 | v0.3.0 | feat(数据): 大天狗（100104）8 卡与基础/觉醒倒计时能力（阶段B-1） | 响应：己方战斗区式神被攻击时自动对其使用（付 1 火；+2 护甲先于战斗伤害）。 |
| `tests/test_data.py:462 `test_kuroba_fast_projectile` | v0.3.0 | v0.3.0 | feat(数据): 大天狗/凤凰火/姑获鸟/海坊主接入 20191212 公测开服数据 | 黑羽之刃：[瞬发]（回合内首张免费）投射 2 伤；战斗区无人则落空至牌手。 |
| `tests/test_data.py:477 `test_storm_lord_pings_affected` | v0.3.0 | v0.3.0 | feat(数据): 大天狗（100104）8 卡与基础/觉醒倒计时能力（阶段B-1） | 形态能力：使用法术后，对该次效果伤害过的敌方式神各造成 1 伤（affected_refs）。 |
| `tests/test_data.py:491 `test_storm_lord_no_damage_no_ping` | v0.3.0 | v0.3.0 | feat(数据): 大天狗（100104）8 卡与基础/觉醒倒计时能力（阶段B-1） | 法术未伤害敌方式神（暴风之盾）：affected_refs 为空，形态能力空结算。 |
| `tests/test_data.py:502 `test_distribute_damage_all_enemies` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 天狗风乱：合计 6 点伤害随机分配给所有敌方角色（含牌手；生命≤0 退出分配）。 |
| `tests/test_data.py:511 `test_damage_each_enemy_shikigami` | v0.3.0 | v0.3.0 | feat(数据): 大天狗/凤凰火/姑获鸟/海坊主接入 20191212 公测开服数据 | 羽刃暴风：所有敌方式神各 3 伤（牌手不受）。 |
| `tests/test_data.py:519 `test_storm_lord_enemy_shikigami_only` | v0.3.0 | v0.3.0 | feat(机制): 按维护者答复调整觉醒流程与七项出入（答复 1/2/5/7/8/10/11） | 维护者答复(7)：受影响列表只计敌方式神（去重）——构造性验证出牌伤害帧内 |
| `tests/test_data.py:537 `test_awaken_replace_and_initial_one` | v0.3.0 | v0.8.0 | feat(数据): 大天狗（100104）8 卡与基础/觉醒倒计时能力（阶段B-1） | 觉醒（维护者答复(10)+法术觉醒流程）：替换在法术效果之前——继承原能力记录的 |
| `tests/test_data.py:600 `test_base_countdown_heals` | v0.3.0 | v0.3.0 | feat(数据): 妖琴师（100124）8 卡与倒计时重放/响应覆盖（阶段B-4，阶段B收尾） | 静态倒计时（initial 3 → 开局批次 -1 = 2）；归零：己方所有角色恢复 3 生命、 |
| `tests/test_data.py:618 `test_awaken_countdown_minus_before_replacement` | v0.3.0 | v0.3.0 | fix(引擎): 治疗时机分层、鬼火重复语义与变化事件、觉醒前倒计时、turn 免疫清理 | 法术觉醒牌共用流程（觉醒·入阵歌/神乐歌/镇魂歌；维护者答复）： |
| `tests/test_data.py:671 `test_countdown_delta_include_revive` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 觉醒·神乐歌（全卡盘点(18)）："倒计时-1"能够减少任意倒计时，包含气绝倒计时—— |
| `tests/test_data.py:693 `test_replay_countdown_history_order` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 大合奏：固定按 基础→入阵歌→神乐歌→镇魂歌（来源 id 升序）依次重放，每种至多一次 |
| `tests/test_data.py:721 `test_replay_countdown_fixed_order` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 大合奏固定顺序（全卡盘点(17)）：生效顺序与 id 序相反时仍按 id 升序重放 |
| `tests/test_data.py:735 `test_replay_countdown_skips_form_sources` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 维护者答复(8)：大合奏只计入基础/觉醒能力，形态来源跳过——妖琴师当前无形态牌， |
| `tests/test_data.py:751 `test_nullify_next_enemy_card` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 主动使用：登记一次性延迟能力——敌方本回合下一张牌的使用手牌前无效化 |
| `tests/test_data.py:768 `test_nullify_unique_replaces` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 魔音扰心[唯一]（全卡盘点(19)）：重复主动使用替换旧的延迟条目，不叠加。 |
| `tests/test_data.py:777 `test_nullify_current_card_response` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 响应：敌方牌手将使用牌时自动使用（response 覆盖块）——直接无效化该次使用。 |
| `tests/test_data.py:795 `test_countdown_delta_immediate_trigger_and_noop` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 惊弦：使一个式神倒计时 -2——点妖琴师自己立即归零结算；点无倒计时能力者 |
| `tests/test_data.py:809 `test_countdown_reset_all_enemies` | v0.3.0 | v0.3.0 | feat(数据): 妖琴师/一目连/以津真天/萤草/鸩/座敷童子/妖狐接入 20191212 公测开服数据 | 疯魔琴心（20191212 版 countdown_delta reset）：重置所有敌方角色的倒计时为 |
| `tests/test_data.py:825 `test_countdown_plus_enemy_self_minus` | v0.3.0 | v0.3.0 | feat(数据): S3=20200227环境——跳跳弟弟回退20191212、跳跳妹妹正式加入、凤鸣/疯魔琴心/命运之人等平衡性快照 | 疯魔琴心 20200227 版（默认环境）：选择一名敌方式神倒计时 +2（正向累加、无能力者 |
| `tests/test_data.py:839 `test_countdown_delta_allies_minus` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 余音：妖琴师 -3（立即归零），己方其他未气绝式神 -1。 |
| `tests/test_data.py:889 `test_base_countdown_generates_feather` | v0.3.0 | v0.3.0 | feat(数据): 以津真天（100126）8 卡与黄金羽 token（阶段B-3） | 静态倒计时能力开局注册（2 → 对局开始批次 -1 = 1）；归零：黄金羽入手、 |
| `tests/test_data.py:904 `test_generate_two_by_card_id` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 金羽焕生：将两张黄金羽置入手牌（指定 id 生成，token 不入随机池）。 |
| `tests/test_data.py:913 `test_fast_free_and_tag_accounting` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 黄金羽：瞬发（本回合首张瞬发免费，鬼火不变）对敌方牌手 2 伤； |
| `tests/test_data.py:926 `test_wind_dance_enhance` | v0.3.0 | v0.3.0 | feat(数据): 以津真天（100126）8 卡与黄金羽 token（阶段B-3） | 每用过一张黄金羽 +1/+1（持久计数，打出装配快照）：用 2 张后 +2/+2。 |
| `tests/test_data.py:942 `test_free_cost_after_tag_accounting` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 20191212 版金风流羽不再"视为黄金羽"（不记账 feather_used_turn）：未用过 |
| `tests/test_data.py:959 `test_turn_scoped_immunity_grant` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | grant_immunity(scope=turn)：结附后本回合用过黄金羽则免疫战斗伤害（反击不扣血， |
| `tests/test_data.py:983 `test_before_defeat_response_discard_draw` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 响应：以津真天将气绝时自动使用——弃掉所有她的专属牌并抽等量（瞬发免费）。 |
| `tests/test_data.py:1003 `test_awaken_countdown_one` | v0.3.0 | v0.3.0 | feat(数据): 以津真天（100126）8 卡与黄金羽 token（阶段B-3） | 觉醒：永久 +1/+1；觉醒倒计时（initial 1，来源=觉醒牌 id）归零黄金羽入手。 |
| `tests/test_data.py:1017 `test_method_requires_awaken_gating` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 黄金羽以敌方角色为目标（答复(11)）：未觉醒门控 IllegalAction；觉醒后可狙击 |
| `tests/test_data.py:1040 `test_conditional_step_by_player_ext` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 千羽风之舞（transform_card，step 级条件 player_ext=feather_used_turn）：本回合 |
| `tests/test_data.py:1059 `test_random_damage_on_tagged_play` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 结附期间使用黄金羽：对所有敌方式神各造成 2 点伤害（20191212 版，合计 8）。 |
| `tests/test_data.py:1070 `test_random_damage_on_tagged_play_twice` | v0.3.0 | v0.3.0 | feat(联机+数据): 变形/替换式神可升级且解除变形继承等级；房间10分钟无人员变动自动解散；录入200723/200820/200928平衡数据与别名'沧海刀鸣' | 流浪之羽 20200928 版：对随机敌方式神造成 2 点伤害、执行 2 次（两次取样独立， |
| `tests/test_data.py:1108 `test_base_countdown_gives_fragile` | v0.3.0 | v0.3.0 | feat(数据): 鸩（100128）8 卡与破甲体系实卡落地（阶段B-2） | 静态倒计时能力开局注册（2 → 对局开始批次 -1 = 1）；归零：敌方牌手 2 破甲、 |
| `tests/test_data.py:1122 `test_countdown_delta_immediate_zero` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 鸩羽苏生：鸩倒计时 -2（1→0 立即归零结算）+ 抽 1。 |
| `tests/test_data.py:1134 `test_ext_counter_survives_defeat` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | x 跨气绝保留：气绝清除倒计时能力，ext["zhen_proc"] 不清；复活重注册倒计时。 |
| `tests/test_data.py:1152 `test_battle_immunity_conditioned_on_victim_fragile` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 战斗牌条件免疫（victim_has_fragile）：攻击有破甲的角色免疫反击；无破甲正常扣血。 |
| `tests/test_data.py:1172 `test_battle_immunity_conditioned_on_player_health` | v0.3.0 | v0.3.0 | feat(联机+数据): 变形/替换式神可升级且解除变形继承等级；房间10分钟无人员变动自动解散；录入200723/200820/200928平衡数据与别名'沧海刀鸣' | 血香 20200928 版[增强]（match_condition 新键 player_health_ge）：使用时牌手生命 |
| `tests/test_data.py:1195 `test_convert_damage_both_sides_active` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 主动使用：本次战斗中双方造成的伤害转化为等量破甲；战斗结束后转化清除。 |
| `tests/test_data.py:1208 `test_convert_damage_response` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 响应：当鸩被攻击时自动使用——插入的战斗同样全程转化。 |
| `tests/test_data.py:1223 `test_convert_damage_net_effect` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 维护者答复(5)净效果：碧羽散华形态的鸩使用毒蚀——敌方式神正常受伤（伤害事件 |
| `tests/test_data.py:1239 `test_awaken_ext_scaling_countdown` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 觉醒：牌面-2 为效果步（先替换觉醒能力、后对刚注册的新觉醒倒计时 -2——归零即触发 |
| `tests/test_data.py:1261 `test_lifesteal_granted_vs_fragile` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 攻击有破甲的角色：获得[吸血]（实卡路径：伤害后为牌手恢复等量生命）。 |
| `tests/test_data.py:1272 `test_lifesteal_denied_without_fragile` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 被攻击者无破甲：不获得吸血。 |
| `tests/test_data.py:1283 `test_battle_condition_evaluated_after_responses` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点经典包收官批（以津真天/萤草/鸩/座敷童子/妖狐/跳跳妹妹(1)-(17)）——黄金羽方式替换常规使用、闪烁不覆光环层、鸩条件授予改确定目标后求值、毒蚀转化锚点护甲计算前1、碧羽散华破甲来源穿线、福寿双全形态进出鬼火、和气满满战斗内临时力量、无羁风弹停止条件链；fix(数据): 觉醒雪女雪球条件恢复'你造成眩晕'、今日委托·贰战斗改法术鼓舞（raw已修正为正式服版）；feat(gui): 对局可操作性补齐——协战子选项/使用方式/target2出牌全流程、state附hand_info手牌数值段、timeline结算展示、pending_choice全kind作答；docs同步 | 全卡盘点(4)：鸩羽条件免疫在战斗步骤"确定战斗目标后"求值——（被）攻击时响应 |
| `tests/test_data.py:1307 `test_lifesteal_condition_after_response_swap` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点经典包收官批（以津真天/萤草/鸩/座敷童子/妖狐/跳跳妹妹(1)-(17)）——黄金羽方式替换常规使用、闪烁不覆光环层、鸩条件授予改确定目标后求值、毒蚀转化锚点护甲计算前1、碧羽散华破甲来源穿线、福寿双全形态进出鬼火、和气满满战斗内临时力量、无羁风弹停止条件链；fix(数据): 觉醒雪女雪球条件恢复'你造成眩晕'、今日委托·贰战斗改法术鼓舞（raw已修正为正式服版）；feat(gui): 对局可操作性补齐——协战子选项/使用方式/target2出牌全流程、state附hand_info手牌数值段、timeline结算展示、pending_choice全kind作答；docs同步 | 全卡盘点(7)：致命诱惑条件吸血按（被）攻击时响应结算后的实际交战另一方 |
| `tests/test_data.py:1336 `test_fragile_gain_converts_to_damage` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 结附期间：来源为结附碧羽散华的鸩的获得破甲事件转化为等量伤害；形态离场（替换） |
| `tests/test_data.py:1360 `test_fragile_gain_converts_only_if_already_fragile` | v0.3.0 | v0.3.0 | feat(数据): 妖琴师/一目连/以津真天/萤草/鸩/座敷童子/妖狐接入 20191212 公测开服数据 | 碧羽散华 20191212 版（fragile_to_damage_if 锚点）：仅对本已持有破甲的角色 |
| `tests/test_data.py:1379 `test_half_health_fragile` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 对敌方角色造成战斗伤害后：目标获得等同于其当前生命一半（向下取整）的破甲。 |
| `tests/test_data.py:1391 `test_fragile_countdown_once_per_turn_gate` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 20191212 版：敌方式神本回合第一次获得破甲 → 鸩倒计时 -1（开局批次后为 1， |
| `tests/test_data.py:1410 `test_player_fragile_not_triggered` | v0.3.0 | v0.3.0 | feat(数据): 妖琴师/一目连/以津真天/萤草/鸩/座敷童子/妖狐接入 20191212 公测开服数据 | 20191212 版：敌方牌手获得破甲不触发寂寥心象（无牌手分支、不耗门控）， |
| `tests/test_data.py:1432 `test_form_fast_and_draw_on_form_play` | v0.3.0 | v0.3.0 | feat(数据): 妖琴师/一目连/以津真天/萤草/鸩/座敷童子/妖狐接入 20191212 公测开服数据 | 20191212 版：萤草的形态牌获得[瞬发]（能力光环）且使用时抽一张牌——同形态 |
| `tests/test_data.py:1443 `test_form_fast_and_draw_require_holder_form` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 20200327 版（默认环境）：若萤草上有形态，她的形态牌才获得[瞬发]且使用时 |
| `tests/test_data.py:1454 `test_form_aura_removed_on_defeat` | v0.3.0 | v0.3.0 | feat(数据): 妖琴师/一目连/以津真天/萤草/鸩/座敷童子/妖狐接入 20191212 公测开服数据 | 能力离场/进场：觉醒·萤草的通配形态光环随萤草气绝移除（其他式神的形态牌 |
| `tests/test_data.py:1490 `test_projectile_on_own_spell` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 基础能力：凤凰火使用专属法术（凤鸣）→ [投射]1（B 战斗区空 → 打脸）。 |
| `tests/test_data.py:1497 `test_kill_pings_enemy_player` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 引燃消灭敌方式神：再对它的牌手造成 2（victim_player 语境目标）。 |
| `tests/test_data.py:1506 `test_kill_pings_own_player` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 引燃可对己方式神使用（维护者确认）：消灭己方式神 → 对己方牌手造成 2。 |
| `tests/test_data.py:1516 `test_kill_ping_insert_order` | v0.3.0 | v0.8.0 | feat(平衡性+盘点): 落实thoughts全卡盘点(1)-(11)——森罗之阵两段式贯通防护（on_pre_shield_1）、伤害插入帧（风神一扇/引燃）、鬼之手选取目标与无目标战斗分离、drain深度门控修嵌套排水截断；姑获鸟20200722四卡快照+best改标、雪女快照日期订正；文档同步 | 引燃（裁决(9)）：牌手 2 伤在该伤害的"受到伤害后"立即插入——结算次序 = |
| `tests/test_data.py:1549 `test_boost_effect_damage` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 焚羽：凤凰火造成的非战斗伤害 +1——凤鸣直击与基础投射均吃增幅。 |
| `tests/test_data.py:1557 `test_awaken_projectile_any_spell` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 觉醒·凤凰火：己方式神使用任意专属法术均投射 1（觉醒牌本身已触发一次）； |
| `tests/test_data.py:1571 `test_enhance_per_player_damage` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 炎舞增强：凤凰火每对敌方牌手造成 1 次伤害 +1——凤鸣直击与投射各计 1 次。 |
| `tests/test_data.py:1580 `test_piercing_projectile_overflow` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 炎舞贯通：投射命中战斗区式神，溢出给牌手；随后基础投射再打脸。 |
| `tests/test_data.py:1590 `test_generate_on_spell_play` | v0.3.0 | v0.6.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 出云：凤凰火使用法术牌时，[运势4]成功才将一张'凤火'置入手牌。 |
| `tests/test_data.py:1636 `test_innate_piercing_overflow` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 先天[贯通]：出击击杀战斗区式神，溢出伤害给牌手。 |
| `tests/test_data.py:1647 `test_auto_attack_turn_start` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 鲁莽：己方回合开始山童自动发起攻击（不耗鬼火/出击次数）。 |
| `tests/test_data.py:1660 `test_fragile_combat_real_card_gain` | v0.3.0 | v0.3.0 | fix(规则): 修正怪力不屈并延后胜负动画 | 负护甲战斗牌（怪力/腐坏直拳）按破甲方向结算并保留。 |
| `tests/test_data.py:1669 `test_fragile_combat_armor_offset_and_20191212` | v0.3.0 | v0.3.0 | fix(规则): 修正怪力不屈并延后胜负动画 | 怪力获得破甲先抵消已有护甲；20191212 版本没有负护甲，不产生破甲。 |
| `tests/test_data.py:1685 `test_perm_power_not_battle_power` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 怪力：永久 +1 力量按常规效果步执行（不提取为本次战斗战力）；当次战斗已生效。 |
| `tests/test_data.py:1696 `test_temp_power_all_allies` | v0.3.0 | v0.3.0 | feat(数据): 觉/酒吞/判官/青坊主/青行灯/青蛙瓷器/清姬/犬神/山童接入 20191212 公测开服数据 | 怒吼：所有己方式神临时 +1 力量（含山童自身；气绝清除层）。 |
| `tests/test_data.py:1705 `test_power_zero_enemy_turn` | v0.3.0 | v0.6.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 笨拙：敌方回合力量覆写为 0，己方回合开始解除。 |
| `tests/test_data.py:1717 `test_pierce_strips_shield_before_damage` | v0.3.0 | v0.6.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 碎岩[穿刺]：先移除目标全部护甲再结算伤害；+2 战力/+2 一次性护甲。 |
| `tests/test_data.py:1731 `test_pierce_strips_barrier_before_damage` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | 碎岩[穿刺]：与护甲一样，目标的屏障也不能阻止本次战斗伤害。 |
| `tests/test_data.py:1743 `test_awaken_enemy_effect_immunity` | v0.3.0 | v0.6.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 觉醒·山童：免疫敌方非战斗伤害——己方来源与战斗伤害不免疫。 |
| `tests/test_data.py:1758 `test_counter_piercing_response` | v0.3.0 | v0.6.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 伺机：敌方回合开始登记"此牌 +2 力量"光环（card_id 谓词）；山童被攻击时响应 |
| `tests/test_data.py:1776 `test_perm_power_enhance_snapshot` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 崩山增强：山童每永久 1 力量，战斗区/准备区伤害各自 +1（先怪力：5/2）。 |
| `tests/test_data.py:1786 `test_zone_base_damage` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 崩山无永久力量时：战斗区 4、准备区 1。 |
| `tests/test_data.py:1803 `test_token_on_enemy_turn_with_orb` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 敌方回合开始时若你有剩余鬼火 → 获得一张'明灯'（手牌明灯数 +1； |
| `tests/test_data.py:1812 `test_no_token_without_orb` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 无剩余鬼火：不获得明灯。 |
| `tests/test_data.py:1821 `test_token_fast_gains_orb` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 明灯：[瞬发] 获得 1 点鬼火（本回合首张瞬发免费 → 净 +1）。 |
| `tests/test_data.py:1853 `test_upgrade_generates_token` | v0.3.0 |  | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 升级生成衍生牌：犬神升级时'心身炼磨'置入手牌——指令升级与 level_up op |
| `tests/test_data.py:1868 `test_tag_count_aura` | v0.3.0 |  | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 计数光环（心技一体）：本局每使用过一张'心身炼磨'（tags lianmo 记账），犬神 |
| `tests/test_data.py:1884 `test_form_aura_grants_fast` | v0.3.0 | v0.3.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 关键字光环（心剑乱舞）：犬神的牌获得[瞬发]；形态离场失去（scope=form）。 |
| `tests/test_data.py:1896 `test_response_combat_swaps_target` | v0.3.0 | v0.3.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 守护：其他式神被攻击时响应插入使用——犬神移入战斗区、攻击目标改为犬神， |
| `tests/test_data.py:1913 `test_response_vs_hunt_no_retarget` | v0.3.0 | v0.3.0 | fix(引擎): 守护追猎响应、光环手牌显示、气绝硬门控与检索洗牌修正（第十三阶段） | 守护 vs 追猎：响应有目标的战斗（追猎类）时守护者照常移入战斗区并获得 |
| `tests/test_data.py:1931 `test_revive_self_playable_when_defeated` | v0.3.0 | v0.3.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 气绝时可用（心即归处）：复活犬神。 |
| `tests/test_data.py:1939 `test_only_when_defeated_gate` | v0.3.0 | v0.6.0 | fix(引擎): 守护追猎响应、光环手牌显示、气绝硬门控与检索洗牌修正（第十三阶段） | 气绝限定（心即归处）：only_when_defeated 硬门控——犬神存活时既不能主动 |
| `tests/test_data.py:1960 `test_awaken_trigger_only_when_defeated` | v0.3.0 | v0.6.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 觉醒·犬神 20210204：觉醒 +1/+1；回合结束仅气绝才复活并再永久 +1/+1。 |
| `tests/test_data.py:1997 `test_heal_revive_buff` | v0.3.0 | v0.3.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 治疗/复活赋益（桃花妖基础能力）：治疗或复活己方式神时该式神 +1 力量（临时）； |
| `tests/test_data.py:2015 `test_enter_leave_combat_heal` | v0.3.0 | v0.3.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 进出战斗区治疗（桃红簇簇）：己方式神进入/离开战斗区时恢复 2 生命， |
| `tests/test_data.py:2029 `test_lethal_immunity_once_then_form_removed` | v0.3.0 | v0.3.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 致命免疫（桃红簇簇）：己方准备区式神受到致命伤害时免疫一次并移除此形态； |
| `tests/test_data.py:2042 `test_mass_revive` | v0.3.0 | v0.3.0 | feat(数据): 桃花妖回退20191212（卡序03/04互换）、山童怪力20200327快照、不夜之火环境别名 | 群体复活（桃华灼灼 20191212）：复活己方所有式神（无全员迅捷——现代版效果已去）； |
| `tests/test_data.py:2059 `test_awaken_heal_revive_buff_perm` | v0.3.0 | v0.6.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 觉醒·桃花妖（20191212 去使用效果治疗 5）：赋益改为永久 +2/+2（替换基础能力）； |
| `tests/test_data.py:2078 `test_search_deck` | v0.3.0 | v0.3.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 检索（花信风）：[瞬发]选择己方式神，牌库随机一张该式神的牌置入手牌并洗牌 |
| `tests/test_data.py:2093 `test_search_deck_miss_no_shuffle` | v0.3.0 | v0.3.5 | fix(引擎): 守护追猎响应、光环手牌显示、气绝硬门控与检索洗牌修正（第十三阶段） | 检索未命中（花信风）：牌库中没有该式神的牌时检索落空——不补牌也不洗牌 |
| `tests/test_data.py:2105 `test_search_deck_target_any_state` | v0.3.5 | v0.3.5 | fix(结算): 修正花信风目标与焰尾力量光环 | 检索目标含未升级与气绝（花信风）：任一己方式神均可选并检索其牌。 |
| `tests/test_data.py:2121 `test_random_injured_heal` | v0.3.0 | v0.6.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 随机受伤治疗（丰实/盛开）：进场与己方回合开始时随机为受伤己方式神恢复 |
| `tests/test_data.py:2138 `test_repeat_heal_interleaves_triggered_stat_updates` | v0.6.0 | v0.6.0 | fix(对局): 修复目标选择、占卜与手牌动画 | 重复治疗的每轮都先结算其永久赋益；同一目标的力量/生命刷新合并为一个动画。 |
| `tests/test_data.py:2166 `test_inspire_assault_boost` | v0.3.0 | v0.6.0 | feat(数据): 犬神（100115）、桃花妖（100119）全卡落地（21 式神 169 卡） | 鼓舞（桃之夭夭）：不消耗鬼火；+2战力/+2护甲出击加成下一次出击全部消耗。 |
| `tests/test_data.py:2188 `test_spirit_form_self_heal_on_friendly_player_heal` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 灵能（裁决(1)）：挂"治疗后"（on_after_heal 延时）——海坊主为己方牌手实际 |
| `tests/test_data.py:2205 `test_sea_shield_delayed_heal_source_is_chosen` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 沧海之盾（裁决(2)）："为你恢复2点生命"的来源是被选己方式神（bind=chosen） |
| `tests/test_data.py:2222 `test_tidal_wave_heals_by_actual_damage_total` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 巨浪（裁决(3)）：并行 2 伤按实际造成伤害总量（护甲减/破甲增）恢复海坊主。 |
| `tests/test_data.py:2242 `test_mind_read_any_state_pool` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 读心（裁决(4)）：可选任一敌方式神——含气绝与未升级（any_state 目标池）。 |
| `tests/test_data.py:2257 `test_mind_read_transformed_counts_as_original` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 读心（裁决(4)）：变形式神在"该式神的专属牌"判定中视为原式神 |
| `tests/test_data.py:2279 `test_random_two_enemy_characters_single_when_short` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 青坊主基础（裁决(8)）：随机对两个敌方角色——可选角色不足两名时只取一名。 |
| `tests/test_data.py:2292 `test_sacrifice_response_lethal_and_crit_prediction` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 舍生（裁决(9)）：响应时机=己方牌手受伤"护甲计算后"（on_after_shield）—— |
| `tests/test_data.py:2327 `test_sacrifice_response_blocked_when_holder_dying` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 舍生（裁决(9)）：青坊主已濒死（生命≤0、气绝未结算）时不可响应—— |
| `tests/test_data.py:2342 `test_sacrifice_response_executes_when_holder_defeated` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 舍生（裁决(9)）：响应收集后、执行前青坊主被消灭仍生效（response_when_defeated |
| `tests/test_data.py:2361 `test_dharma_form_converts_enemy_heal_to_damage` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 法界唯心（裁决(10)）：来源己方、执行者敌方的治疗"治疗前"改 0 量 + |
| `tests/test_data.py:2394 `test_kill_trigger_pings_enemy_player_and_heals` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 基础能力：判官消灭一个式神 → 对敌方牌手造成 1 点伤害且你恢复 1 生命。 |
| `tests/test_data.py:2404 `test_negative_buff_health_then_power_le_destroy` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 墨笔夺魂（-2力量/-1生命，非永久，上限下调同步钳当前生命）接勾诀 |
| `tests/test_data.py:2417 `test_response_destroy_both_combat_zones` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 生死无常（主动使用）：消灭己方战斗区的式神，然后消灭敌方战斗区的式神。 |
| `tests/test_data.py:2427 `test_life_death_response_normal` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 生死无常（响应正例，裁决(7)）：己方战斗区式神被攻击时自动使用—— |
| `tests/test_data.py:2439 `test_life_death_response_exec_condition` | v0.3.0 | v0.8.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 生死无常（响应执行前检查，裁决(7)）：响应时机要求被攻击者=战斗区己方式神； |
| `tests/test_data.py:2460 `test_enemy_revive_countdown_plus` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 无情：敌方式神进入气绝的[倒计时]+1（基础 3 → 4）。 |
| `tests/test_data.py:2470 `test_awaken_kill_trigger_any_friendly_source` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 觉醒·判官：+1/+1 永久；[觉醒]能力——己方任意式神消灭式神即触发 |
| `tests/test_data.py:2484 `test_destroy_any_shikigami_including_friendly` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 死之宣告：消灭一个式神（任意方——可指定己方式神）。 |
| `tests/test_data.py:2491 `test_kill_count_grants_form_power_delta` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 断罪：本局你每消灭过一个式神（己方来源）此牌 +1 力量（结附时快照 4+击杀数）。 |
| `tests/test_data.py:2515 `test_damage_to_fragile_on_all_enemy_characters` | v0.3.0 | v0.4.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 清姬伤害转化（先天 damage_to_fragile）：淬毒对无破甲角色不扣血、改为等量 |
| `tests/test_data.py:2528 `test_fragile_conditional_return_preserves_card_instance` | v0.4.0 | v0.4.1 | fix(对战): 修正结算动画与卡牌实例回手 | 旧版蛇行击命中破甲目标后，原卡牌实例伤害+1并回手，不入墓也不生成复制。 |
| `tests/test_data.py:2546 `test_grant_fragile_then_aoe_has_fragile_filter` | v0.3.0 | v0.4.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 焚身之火：使一个角色获得 2 破甲，然后对所有有破甲的敌方角色造成 3 点伤害 |
| `tests/test_data.py:2556 `test_fast_projectile_converts_to_fragile` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 无名之毒：[瞬发]投射 4（战斗区为空打敌方牌手；牌手无破甲 → 伤害转化 |
| `tests/test_data.py:2566 `test_keep_enemy_fragile_skips_turn_start_clear` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 觉醒·清姬：+2/+2 永久，无进场效果；在场已觉醒期间敌方角色的破甲在回合 |
| `tests/test_data.py:2580 `test_enemy_fragile_power_aura_and_halfturn_reset` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 火吻之蛇：敌方回合开始时使所有敌方角色获得 1 破甲（回合开始的破甲清除 |
| `tests/test_data.py:2605 `test_game_start_draw_extra_card` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 基础能力（起始手牌数量+1）：游戏开始时抽一张牌——先手 7 张、后手 6 张。 |
| `tests/test_data.py:2612 `test_draw_two_and_hand_count_half_damage` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 开卷抽两张牌；墨染按当前手牌数一半（向上取整，全卡盘点(14)——本牌结算前 |
| `tests/test_data.py:2624 `test_draw_when_dealing_player_damage` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 纪行（[迅捷]形态 2/5）：当书翁对敌方牌手造成伤害时抽一张牌；全卡盘点(12) |
| `tests/test_data.py:2638 `test_generate_each_friendly_other_shikigami` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 万象之书：[瞬发]随机将其他己方式神的各一张牌置入手牌。 |
| `tests/test_data.py:2648 `test_turn_draw_replaced_by_deck_top_pick` | v0.3.0 | v0.8.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 明心：回合开始的抽牌改为检视牌库顶三张牌选一张置入手牌。 |
| `tests/test_data.py:2664 `test_deck_out_burn_instead_of_loss` | v0.3.0 | v0.6.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 觉醒·书翁：+2/+2 永久；牌库为空时抽牌改为对敌方牌手造成 10 点伤害， |
| `tests/test_data.py:2686 `test_choose_target_damage_with_boost_shield` | v0.3.0 | v0.4.0 | fix(引擎): 答复(4)(5)(7)落实——吸取选目标、森佑灵引命中洗牌、庇佑仅抵消法术伤害（DamageEvent spell 分类）；search_deck shuffle 参数删除；docs/questions 归档 | 吸取：使用时主动选择目标造成 2 点伤害（维护者答复(4)）+ [鼓舞] 获得 2 护甲。 |
| `tests/test_data.py:2695 `test_form_enter_turn_start_heal_all_shikigami` | v0.3.0 | v0.4.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 治愈之光（20191212 环境）：[瞬发]进场与己方回合开始时为己方所有式神恢复 2 点生命。 |
| `tests/test_data.py:2707 `test_dual_play_methods_and_turn_start_enhance` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 萤火点点：双择（己方式神+1生命 / 敌方式神 1 伤害）；[增强]己方回合开始时 |
| `tests/test_data.py:2726 `test_form_basic_boost_power_and_shield` | v0.3.0 | v0.4.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 勇气之光：进场与己方回合开始 [鼓舞]+2战力（[瞬发]由萤草能力光环授予）。 |
| `tests/test_data.py:2735 `test_power_zero_turn_via_response` | v0.3.0 | v0.4.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 闪烁（主动使用）：敌方战斗区的式神本回合力量变为 0（任一回合开始解除）； |
| `tests/test_data.py:2749 `test_awaken_form_aura_wildcard` | v0.3.0 | v0.3.0 | feat(数据): 妖琴师/一目连/以津真天/萤草/鸩/座敷童子/妖狐接入 20191212 公测开服数据 | 觉醒·萤草：+2/+2 永久；[觉醒]己方式神的形态牌获得[瞬发]且使用时抽一张牌 |
| `tests/test_data.py:2761 `test_form_gain_orb_and_generate_three_forms` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 安魂之光（20191212 环境）：进场获得 1 鬼火（瞬发由能力光环授予）； |

## tests/test_db.py（34 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_db.py:29 `test_fast_yaml_preserves_safe_nested_semantics` | v0.8.0 | v0.8.0 | perf(数据): 使用 C YAML 加速安全解析 | （无 docstring） |
| `tests/test_db.py:39 `test_card_id_must_be_8_digits` | v0.3.0 | v0.8.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_db.py:48 `test_shikigami_id_6_or_8_digits` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_db.py:60 `test_version_must_be_8_digit_date` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_db.py:68 `test_unknown_fields_preserved` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_db.py:74 `test_validate_catches_id_prefix_mismatch` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 卡牌 id 前缀必须与所属式神一致。 |
| `tests/test_db.py:81 `test_validate_catches_bad_faction` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_db.py:87 `test_validate_summon_rules` | v0.3.0 | v0.3.3 | Phase 1: core rules engine, card DB, CLI hot-seat | 召唤物：8 位 id、90-99 号段（从 99 递减）、从属式神必须存在。 |
| `tests/test_db.py:97 `test_validate_neutral_format` | v0.3.0 | v0.3.3 | Phase 1: core rules engine, card DB, CLI hot-seat | 中立牌 id 为 a999xxxx：首位异画、999 版本包、4 位递增序号。 |
| `tests/test_db.py:108 `test_alt_art_uses_first_id_digit_for_shikigami_and_cards` | v0.3.3 | v0.6.1 | feat(数据): 统一异画位与中立牌号段并完善 DIY 指南 | （无 docstring） |
| `tests/test_db.py:118 `test_validate_token_suffix` | v0.3.0 | v0.6.1 | Phase 1: core rules engine, card DB, CLI hot-seat | 衍生卡序号须在 51-99（从 51 递增）；可构筑卡牌序号须在 01-08。 |
| `tests/test_db.py:128 `test_awaken_is_subtype_not_card_type` | v0.3.0 | v0.3.0 | data: add CardDef.subtype for awaken cards | 觉醒牌 = 任意主类型 + subtype=awaken；card_type 不再接受 awaken。 |
| `tests/test_db.py:136 `test_field_and_reinforce_card_types_reserved` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 幻境牌 field / 协战牌 reinforce：预留主类型，校验放行。 |
| `tests/test_db.py:143 `test_rarity_reserved` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 稀有度 R/SR/SSR 预留（抽卡/账号系统用）：可构筑卡仅做取值校验； |
| `tests/test_db.py:154 `test_exclusive_subtype` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 专属子类型（EXCLUSIVE_SUBTYPES 登记表）：quest=委托，仅所属式神 |
| `tests/test_db.py:166 `test_reinforce_card_rules` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 协战牌：须记录两位所属式神；id 前六位为两者中较小者；序号从 21 递增。 |
| `tests/test_db.py:179 `test_dummy_db_is_valid` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_db.py:205 `test_scaffold_shikigami_validates` | v0.3.0 | v0.3.0 | feat(工具): 卡牌/式神 yaml 脚手架 db.scaffold | （无 docstring） |
| `tests/test_db.py:217 `test_scaffold_shikigami_with_cards` | v0.3.0 | v0.3.0 | feat(工具): 卡牌/式神 yaml 脚手架 db.scaffold | （无 docstring） |
| `tests/test_db.py:226 `test_scaffold_card_validates` | v0.3.0 | v0.3.0 | refactor(数据库): yaml 改为顶层 id/name/versions 三项结构 | （无 docstring） |
| `tests/test_db.py:241 `test_scaffold_card_requires_existing_shikigami` | v0.3.0 | v0.3.0 | feat(工具): 卡牌/式神 yaml 脚手架 db.scaffold | （无 docstring） |
| `tests/test_db.py:246 `test_scaffold_token_id_rules` | v0.3.0 | v0.3.0 | feat(工具): 卡牌/式神 yaml 脚手架 db.scaffold | （无 docstring） |
| `tests/test_db.py:259 `test_scaffold_reinforce_dual_owner` | v0.3.0 | v0.3.0 | feat(工具): 卡牌/式神 yaml 脚手架 db.scaffold | （无 docstring） |
| `tests/test_db.py:279 `test_scaffold_form_and_awaken_skeleton` | v0.3.0 | v0.3.0 | feat(工具): 卡牌/式神 yaml 脚手架 db.scaffold | （无 docstring） |
| `tests/test_db.py:289 `test_refuse_overwrite_and_force` | v0.3.0 | v0.3.0 | feat(工具): 卡牌/式神 yaml 脚手架 db.scaffold | （无 docstring） |
| `tests/test_db.py:341 `test_balance_version_resolve` | v0.3.0 | v0.3.0 | feat(数据库): 平衡性多版本与对局环境指定 | 环境解析：取不晚于环境日期的最晚完整快照；生效日期写入 version。 |
| `tests/test_db.py:359 `test_balance_version_availability` | v0.3.0 | v0.3.0 | feat(数据库): 平衡性多版本与对局环境指定 | 环境日期早于发布日期 → 该 id 在环境库中不存在；单快照卡按发布日期判定。 |
| `tests/test_db.py:370 `test_balance_version_malformed` | v0.3.0 | v0.3.0 | feat(数据库): 平衡性多版本与对局环境指定 | versions 结构校验：顶层多余字段/缺 versions/空 history/日期非法/乱序/ |
| `tests/test_db.py:397 `test_balance_version_factory_db_at_date` | v0.3.0 | v0.3.0 | feat(数据库): 平衡性多版本与对局环境指定 | 测试工厂库（无原始 dict）：at_date 退化为按 version 判可用。 |
| `tests/test_db.py:404 `test_balance_version_real_db` | v0.3.0 | v0.3.1 | feat(数据库): 平衡性多版本与对局环境指定 | 真实库：at_date 按 versions 日期判可用（白狼/兵俑/茨木童子发布于 20191212）； |
| `tests/test_db.py:423 `test_env_alias_parse_and_label` | v0.3.0 | v0.8.1 | feat(联机): 标准/自由对局模式与环境别名（S1/S2），构筑环境筛选与卡牌两行式打印 | 环境别名注册表（db/envs.py）：别名大小写不敏感、8/6 位日期校验、显示名。 |
| `tests/test_db.py:455 `test_key_whitelist_typo_keys` | v0.3.0 | v0.5.2 | feat(引擎): 规则评审批次②③⑤⑨⑩——ext集中登记/loader键白名单/kind=replace/响应窗口名额/击杀账本 | 键白名单校验（评审③）：condition/动态数值/target 过滤的未登记键 |
| `tests/test_db.py:479 `test_replace_transform_kind_guard` | v0.3.0 | v0.4.0 | feat(引擎): 规则评审批次②③⑤⑨⑩——ext集中登记/loader键白名单/kind=replace/响应窗口名额/击杀账本 | replace/transform 互斥守卫（评审⑤）：replace op 只能指向 kind=replace 的 |
| `tests/test_db.py:499 `test_raw_stat_badges_align_across_card_types` | v0.4.0 | v0.4.0 | fix(对战): 修正结算动画与卡牌实例回手 | raw 的式神/形态/觉醒/战斗/幻境角标逐版本进入硬校验。 |

## tests/test_deck.py（34 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_deck.py:14 `test_valid_deck` | v0.3.0 | v0.4.1 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_deck.py:18 `test_requires_four_shikigami` | v0.3.0 | v0.6.1 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_deck.py:33 `test_faction_limit_excluding_wuxiang` | v0.3.0 | v0.6.1 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_deck.py:43 `test_standard_faction_limit_starts_at_four_phase_date` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | 20210330 起标准卡组限两派；此前仅取消派系项，其余结构约束不变。 |
| `tests/test_deck.py:60 `test_new_game_uses_supplied_environment_rules` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | 旧环境四派系卡组通过开局复核；复核使用调用方给定的环境规则。 |
| `tests/test_deck.py:73 `test_store_standard_flag_resolves_each_entry_environment` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | 同一批本地卡组可各自使用不同环境；标准标记分别按条目环境计算。 |
| `tests/test_deck.py:89 `test_origin_conflict` | v0.3.0 | v0.6.1 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_deck.py:98 `test_neutral_banned` | v0.3.0 | v0.3.3 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_deck.py:104 `test_token_banned` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_deck.py:110 `test_summon_banned_in_team` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_deck.py:120 `test_too_many_copies` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_deck.py:126 `test_reinforce_deck_rules` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 协战牌：所属式神任一出战即可编入（占其 8 张名额）；同名仍限 2；均未出战则不可编。 |
| `tests/test_deck.py:150 `test_exactly_eight_cards_per_shikigami` | v0.3.0 | v0.3.0 | feat(db): validate_deck 按天梯规则参数化并收紧校验 | 天梯规则：每名式神恰好 8 张牌（多/少均不合法）。 |
| `tests/test_deck.py:160 `test_buildable_suffix_range` | v0.3.0 | v0.3.0 | feat(db): validate_deck 按天梯规则参数化并收紧校验 | 专属牌构筑序号仅 01-08；协战牌暂只开放 21。 |
| `tests/test_deck.py:171 `test_custom_deck_rules` | v0.3.0 | v0.3.0 | feat(db): validate_deck 按天梯规则参数化并收紧校验 | 对局模式卡组约束：DeckRules 各配置项可放宽/收紧；rules=None 无约束。 |
| `tests/test_deck.py:210 `test_deck_rules_config_validation` | v0.3.0 | v0.3.0 | feat(卡组): DeckRules 重构为对局模式卡组约束（逐位带卡数/全卡组同名限/None 无约束） | DeckRules 配置自校验：数量越界/列表长度不符/非正带卡数均拒绝。 |
| `tests/test_deck.py:222 `test_rules_summary_renders_rules` | v0.3.0 | v0.3.0 | feat(构筑): 规则提示改为 DeckRules 渲染的标准规则细节（rules_summary），构筑流程补空行 | 规则提示文本与 DeckRules 取值同步（构筑界面打印的标准规则细节）。 |
| `tests/test_deck.py:232 `test_card_of_benched_shikigami` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_deck.py:243 `test_deck_code_roundtrip` | v0.3.0 | v0.3.0 | feat: 手牌数值段显示 + 卡组构筑选择与卡组码导入导出 | 默认测试卡组：分组 → 编码 → 解码一致；deck_from_code 还原式神与卡牌列表。 |
| `tests/test_deck.py:255 `test_deck_code_compact_and_urlsafe` | v0.3.0 | v0.3.0 | feat: 手牌数值段显示 + 卡组构筑选择与卡组码导入导出 | 卡组码为简短的 urlsafe 纯文本（无 + / = 字符）。 |
| `tests/test_deck.py:264 `test_group_deck_sorts_cards_within_shikigami` | v0.3.0 | v0.3.0 | feat(卡组): 构筑保存时组内卡牌按 id 升序规范化 | 组内卡牌按 id 升序规范化（落盘/导出即有序）；式神顺序保留输入顺序。 |
| `tests/test_deck.py:279 `test_decode_rejects_garbage` | v0.3.0 | v0.3.0 | feat: 手牌数值段显示 + 卡组构筑选择与卡组码导入导出 | 非卡组码输入：抛 ValueError。 |
| `tests/test_deck.py:287 `test_deck_from_code_rejects_illegal_deck` | v0.3.0 | v0.3.0 | feat: 手牌数值段显示 + 卡组构筑选择与卡组码导入导出 | 结构合法但违反组卡规则（仅 3 名式神）：抛 ValueError。 |
| `tests/test_deck.py:295 `test_available_deck_from_code_skips_rule_validation` | v0.3.0 | v0.3.0 | fix(构筑): 编辑/导入卡组仅校验可用性允许非标准卡组；战斗牌卡面数值战力改力量；环境别名新增经典/公测、提示改 alias | available_deck_from_code（构筑编辑/导入用）：仅校验可用性——违反组卡规则的 |
| `tests/test_deck.py:332 `test_store_roundtrip` | v0.3.0 | v0.3.0 | feat(client): 本地卡组文件与战前选卡 | （无 docstring） |
| `tests/test_deck.py:341 `test_store_missing_file` | v0.3.0 | v0.3.0 | feat(client): 统一卡牌表格格式化 + 本地卡组 v2（天梯标记与模式校验） | （无 docstring） |
| `tests/test_deck.py:345 `test_store_legacy_migration` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 旧路径 ~/.bwp.decks.json：新文件不存在时自动迁移（复制后删旧）。 |
| `tests/test_deck.py:357 `test_store_legacy_kept_when_new_exists` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 新文件已存在时不迁移不覆盖，旧文件原样保留。 |
| `tests/test_deck.py:369 `test_store_legacy_malformed_deleted` | v0.3.0 | v0.3.0 | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 旧文件格式异常：迁移后按惯例提示并删除（作用于新路径）。 |
| `tests/test_deck.py:381 `test_store_malformed_file_deleted` | v0.3.0 | v0.3.0 | feat(client): 统一卡牌表格格式化 + 本地卡组 v2（天梯标记与模式校验） | 文件数据不符合应有格式：提示异常并删除文件。 |
| `tests/test_deck.py:394 `test_non_standard_deck_flag` | v0.3.0 | v0.4.1 | feat(client): 统一卡牌表格格式化 + 本地卡组 v2（天梯标记与模式校验） | 结构合法但不满足天梯规则的卡组：保留但 is_standard=False。 |
| `tests/test_deck.py:405 `test_buildable_cards_reinforce_listed_under_both_owners` | v0.3.0 | v0.4.1 | feat(卡组): 协战牌构筑双列、同名限2改为一次性提示不强制、非标准卡组可保存 | 协战牌同时列入两位所属式神的可选卡牌（海国共主 = 铃鹿御前 & 大岳丸）； |
| `tests/test_deck.py:416 `test_buildable_cards_main_first_reinforce_last` | v0.3.0 | v0.4.1 | feat(卡组构筑): 式神二级目录选择与协战牌列表排序 | 可携带卡牌排序：本家 8 张（01-08）按 id 升序在前，协战牌列最后—— |
| `tests/test_deck.py:428 `test_available_shikigami_excludes_wip_and_unreleased` | v0.3.0 | v0.4.1 | refactor(爆能): 符咒爆能转化拆为单卡自带 methods（光环 grant_method 同 id 键级合并、text 后缀追加），御馔津能力仅余[充能]、100407/10040706 删除 20201015 传导快照；feat(数据): 33 张未加入卡（新手包 10+协战牌 23）加 unreleased 顶层标记——环境解析/构筑池/validate_deck/局内生成与牌名池统一排除，webgui catalog buildable=false；fix(测试): 20 个受波及用例按棋子用 check_deck=False/构筑用改已上线协战归类修复，新增 unreleased 拒绝用例；docs 同步 | 构筑可选池：wip=true 的半成品式神不可选（当前 wip 已清零——04 沧海刀鸣包 |

## tests/test_deck_info.py（5 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_deck_info.py:17 `test_deck_info_groups_unknown_ranges_and_hides_ids` | v0.6.0 | v0.6.0 | feat(占卜): 增加牌库知识与详情弹窗 | （无 docstring） |
| `tests/test_deck_info.py:37 `test_deck_knowledge_survives_non_shuffle_moves_and_shuffle_clears_it` | v0.6.0 | v0.6.0 | feat(占卜): 增加牌库知识与详情弹窗 | （无 docstring） |
| `tests/test_deck_info.py:59 `test_enemy_divination_knowledge_belongs_to_source_and_shuffle_clears_all_viewers` | v0.6.0 | v0.6.0 | feat(占卜): 增加牌库知识与详情弹窗 | （无 docstring） |
| `tests/test_deck_info.py:82 `test_card_status_entries_are_ordered_and_remove_hand_only_effects` | v0.6.0 | v0.6.0 | feat(对局): 完善状态详情与调度交互 | 状态条目固定排序、每种灵咒去重；加护/蚀印离开手牌即移除且回手不恢复。 |
| `tests/test_deck_info.py:98 `test_online_deck_info_is_per_viewer_and_never_serializes_unknown_ids` | v0.6.0 | v0.6.0 | feat(占卜): 增加牌库知识与详情弹窗 | （无 docstring） |

## tests/test_defeated_actionable_form.py（8 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_defeated_actionable_form.py:27 `test_defeated_transform_preserves_countdown_and_allows_actions` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_defeated_actionable_form.py:50 `test_defeated_transform_restores_original_at_zero` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_defeated_actionable_form.py:66 `test_no_revive_keeps_spirit_and_permanent_haste` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_defeated_actionable_form.py:85 `test_cannot_block_entity_is_bypassed_by_untargeted_attack` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_defeated_actionable_form.py:101 `test_spirit_defeat_does_not_run_defeat_flow_twice` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_defeated_actionable_form.py:113 `test_awaken_keywords_survive_defeat_transform` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_defeated_actionable_form.py:137 `test_spirit_permanent_power_stacks_without_leaking_to_original` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_defeated_actionable_form.py:163 `test_ids_power_aura_applies_to_actionable_defeated_entity` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |

## tests/test_divination.py（8 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_divination.py:26 `test_divine_orders_each_card_on_top_and_bottom` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_divination.py:47 `test_divine_batch_placements_match_sequential_order` | v0.6.0 | v0.6.0 | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_divination.py:67 `test_divine_mirror_does_not_move_cards` | v0.6.0 | v0.6.0 | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_divination.py:84 `test_divine_batch_rejects_duplicate_without_mutating_deck` | v0.6.0 | v0.6.0 | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_divination.py:101 `test_divine_enemy_deck_is_controlled_by_source_and_emits_actual_count` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_divination.py:126 `test_divine_bonus_only_applies_to_source_friendly_shikigami` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_divination.py:153 `test_divine_pending_choice_sanitizes_target_deck_for_non_operator` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_divination.py:175 `test_divine_bonus_requires_shikigami_source` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |

## tests/test_diy.py（21 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_diy.py:63 `test_runtime_discovers_builtin_and_is_idempotent` | v0.3.3 | v0.4.0 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:80 `test_own_content_uses_global_directory` | v0.4.0 | v0.4.0 | feat(界面): 完善后台重建与手牌状态标记 | （无 docstring） |
| `tests/test_diy.py:90 `test_diy_and_official_ids_are_isolated` | v0.3.3 | v0.4.0 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:98 `test_diy_pack_is_available_to_deckbuilder` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:108 `test_runtime_discovers_pack_then_shikigami_extensions` | v0.3.3 | v0.4.0 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:139 `test_runtime_rejects_cross_source_id_conflict` | v0.3.3 | v0.4.0 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:155 `test_action_registration_is_idempotent_but_rejects_collision` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:174 `test_scaffold_and_versions_preserve_author` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:189 `test_leave_combat_base_armor_and_defeat_boundary` | v0.3.3 | v0.3.5 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:207 `test_form_power_adds_half_player_armor_to_base` | v0.3.5 | v0.3.5 | fix(结算): 修正花信风目标与焰尾力量光环 | （无 docstring） |
| `tests/test_diy.py:229 `test_draw_delay_orb_and_defeat_clears_delay` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:245 `test_response_redirects_attack_and_runs_move_draw` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:262 `test_after_attack_moves_chosen_ally` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:273 `test_awaken_replaces_leave_ability_and_launches_remote` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:288 `test_awaken_luck_redirects_and_nested_remote_attack` | v0.3.3 | v0.8.0 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:309 `test_combat_zone_wave_counts_actual_moves_and_conditional_fast` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:328 `test_cancel_response_runs_full_combat_zone_wave` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:345 `test_player_armor_condition_grants_combo_not_shikigami_armor` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:355 `test_form_luck_grants_lasting_unyielding_until_form_leaves` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:368 `test_form_player_damage_moves_in_and_enter_combat_grants_power_armor` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy.py:380 `test_field_moves_and_leave_combat_grants_natural_one_shots` | v0.3.3 | v0.5.2 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |

## tests/test_diy_sync.py（16 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_diy_sync.py:102 `test_package_hash_uses_normalized_yaml_and_ignores_embedded_hash` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:121 `test_package_validation_rejects_code_and_hash_mismatch` | v0.3.3 | v0.3.5 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:132 `test_import_shared_package_from_json_and_zip` | v0.3.5 | v0.3.5 | feat(客户端): 完善阵容编辑与 DIY 内容导入 | （无 docstring） |
| `tests/test_diy_sync.py:154 `test_download_store_atomic_versions_and_owned_content_cleanup` | v0.3.3 | v0.3.5 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:176 `test_failed_download_leaves_no_partial_version` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:193 `test_downloaded_loading_selects_hash_and_never_executes_code` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:218 `test_normal_room_ready_flow_has_no_diy_sync` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:234 `test_ready_starts_manifest_exchange_and_one_way_package_transfer` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:255 `test_bidirectional_missing_packages_upload_and_download` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:275 `test_same_pack_different_hash_and_cross_pack_entity_conflict_abort` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:301 `test_unknown_custom_event_is_not_registered_by_upload` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:315 `test_environment_revalidates_synced_deck_before_countdown` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:334 `test_duplicate_sync_messages_and_room_release_are_safe` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:361 `test_reconnect_resends_room_snapshot_for_exact_hash` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:379 `test_trusted_pack_reuse_rechecks_current_disk_hash` | v0.3.3 | v0.4.0 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_diy_sync.py:395 `test_builtin_trusted_pack_reuses_server_content_and_starts` | v0.3.3 | v0.4.0 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |

## tests/test_diy_tooling.py（21 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_diy_tooling.py:21 `test_catalog_tracks_runtime_registries` | v0.8.0 | v0.8.0 | feat(DIY): 新增能力目录与 JSON Schema 检查 | （无 docstring） |
| `tests/test_diy_tooling.py:32 `test_catalog_sorts_registries_and_exports_schemas` | v0.8.0 | v0.8.0 | feat(DIY): 新增能力目录与 JSON Schema 检查 | （无 docstring） |
| `tests/test_diy_tooling.py:71 `test_catalog_exports_current_model_schemas` | v0.8.0 | v0.8.0 | fix(DIY): 加固能力目录写入与校验 | （无 docstring） |
| `tests/test_diy_tooling.py:89 `test_catalog_reads_registries_at_call_time` | v0.8.0 | v0.8.0 | feat(DIY): 新增能力目录与 JSON Schema 检查 | （无 docstring） |
| `tests/test_diy_tooling.py:126 `test_catalog_write_creates_parent_directories` | v0.8.0 | v0.8.0 | fix(DIY): 加固能力目录写入与校验 | （无 docstring） |
| `tests/test_diy_tooling.py:134 `test_catalog_check_rejects_invalid_utf8` | v0.8.0 | v0.8.0 | fix(DIY): 加固能力目录写入与校验 | （无 docstring） |
| `tests/test_diy_tooling.py:142 `test_catalog_write_and_check_detect_stale_content` | v0.8.0 | v0.8.0 | feat(DIY): 新增能力目录与 JSON Schema 检查 | （无 docstring） |
| `tests/test_diy_tooling.py:155 `test_catalog_cli_output_and_check_exit_codes` | v0.8.0 | v0.8.0 | feat(DIY): 新增能力目录与 JSON Schema 检查 | （无 docstring） |
| `tests/test_diy_tooling.py:187 `test_doctor_path_validation_returns_package_counts` | v0.8.0 | v0.8.0 | feat(DIY): 增加子进程隔离校验 | （无 docstring） |
| `tests/test_diy_tooling.py:199 `test_doctor_path_failure_does_not_pollute_parent_registries` | v0.8.0 | v0.8.0 | feat(DIY): 增加子进程隔离校验 | （无 docstring） |
| `tests/test_diy_tooling.py:222 `test_doctor_protocol_validation_returns_package_counts` | v0.8.0 | v0.8.0 | feat(DIY): 增加子进程隔离校验 | （无 docstring） |
| `tests/test_diy_tooling.py:236 `test_doctor_protocol_validation_rejects_invalid_schema` | v0.8.0 | v0.8.0 | feat(DIY): 增加子进程隔离校验 | （无 docstring） |
| `tests/test_diy_tooling.py:248 `test_doctor_cli_reports_success_and_failure` | v0.8.0 | v0.8.0 | feat(DIY): 增加子进程隔离校验 | （无 docstring） |
| `tests/test_diy_tooling.py:276 `test_doctor_worker_redirects_validation_stdout` | v0.8.0 | v0.8.0 | fix(DIY): 隔离校验协议输出 | （无 docstring） |
| `tests/test_diy_tooling.py:298 `test_import_package_rejects_invalid_package_without_writing` | v0.8.0 | v0.8.0 | fix(DIY): 隔离校验协议输出 | （无 docstring） |
| `tests/test_diy_tooling.py:312 `test_import_package_failure_preserves_existing_version` | v0.8.0 | v0.8.0 | fix(DIY): 隔离校验协议输出 | （无 docstring） |
| `tests/test_diy_tooling.py:334 `test_import_package_does_not_execute_or_store_python` | v0.8.0 | v0.8.0 | fix(DIY): 隔离校验协议输出 | （无 docstring） |
| `tests/test_diy_tooling.py:354 `test_doctor_worker_command_matches_runtime` | v0.8.0 | v0.8.0 | fix(DIY): 完善冻结校验与跨包检查 | （无 docstring） |
| `tests/test_diy_tooling.py:375 `test_launcher_dispatches_diy_doctor_before_gui` | v0.8.0 | v0.8.0 | fix(DIY): 完善冻结校验与跨包检查 | （无 docstring） |
| `tests/test_diy_tooling.py:393 `test_import_package_rejects_conflict_with_own_content` | v0.8.0 | v0.8.0 | fix(DIY): 完善冻结校验与跨包检查 | （无 docstring） |
| `tests/test_diy_tooling.py:425 `test_import_package_rejects_conflict_with_existing_download` | v0.8.0 | v0.8.0 | fix(DIY): 完善冻结校验与跨包检查 | （无 docstring） |

## tests/test_engine.py（63 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_engine.py:12 `test_game_start_setup` | v0.3.0 |  | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_engine.py:25 `test_opening_upgrade_emits_visual_for_both_players` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 双方最左式神开局自动升级均产生升级视觉事件。 |
| `tests/test_engine.py:33 `test_first_turn_economy` | v0.3.0 |  | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_engine.py:44 `test_upgrade_phase_gating` | v0.3.0 | v0.3.0 | feat: 将升级阶段从主要阶段分离；修正形态牌离场手牌逻辑 | 升级阶段：只能执行 upgrade；升级耗尽或无目标后进入主要阶段。 |
| `tests/test_engine.py:60 `test_mulligan_flow` | v0.3.0 | v0.5.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 游戏开始阶段：调度 → 双方确认 → 入场升级 → 先手抽 1；换入牌继承换出牌的 hand_seq。 |
| `tests/test_engine.py:84 `test_hand_seq_compacts_on_leave` | v0.3.0 | v0.3.0 | fix: 战斗牌护甲保留、hand_seq 连续压缩、CLI 手牌对齐 | 手牌顺序编号始终 1..N；卡牌离开手牌后大于它的编号均 -1。 |
| `tests/test_engine.py:100 `test_assault_costs_orb_and_action` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_engine.py:110 `test_assault_error_query_is_read_only` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_engine.py:122 `test_upgrade_lowest_rule` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_engine.py:137 `test_extra_upgrade_turns` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 先手第 7 / 后手第 3 个己方回合各 +1 升级机会。 |
| `tests/test_engine.py:153 `test_draw_after_turn_start_effects` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 回合开始抽牌在回合开始触发的效果结算完之后。 |
| `tests/test_engine.py:168 `test_shield_clears_at_turn_start` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 己方护甲（式神及牌手）在回合开始阶段清除。 |
| `tests/test_engine.py:180 `test_combat_zone_retreats_at_turn_start` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 回合开始阶段：己方战斗区式神退回准备区（不视为出击/移动指令）。 |
| `tests/test_engine.py:193 `test_zero_level_ability_flag` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | trigger_when_not_in_play：书翁/三尾狐类能力在 0 级（未升级）也可触发；未标记则不触发。 |
| `tests/test_engine.py:208 `test_defeated_and_revive` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_engine.py:224 `test_zero_level_cannot_revive` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 0 级（未在场）式神不能复活（倒计时不递减）。 |
| `tests/test_engine.py:235 `test_deck_out_loss` | v0.3.0 |  | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_engine.py:243 `test_mulligan_diagnostic_log_records_both_directions` |  |  | fix(版本): 完成 0.8.4 幻境归属与热坐诊断 | 调度诊断日志记录换出与换入卡牌的 UID、id 和移动方向。 |
| `tests/test_engine.py:259 `test_opening_mulligan_shuffles_only_after_actual_swap` |  |  | fix(调度): 禁止同实例回抽并修正收尾洗牌 | 开局调度未换牌不洗；实际换牌后直到本次调度收尾才洗牌一次。 |
| `tests/test_engine.py:283 `test_mulligan_empty_hand_or_deck_is_noop` |  |  | fix(调度): 禁止同实例回抽并修正收尾洗牌 | 手牌或牌库为空时调度不执行，不扣次数、不洗牌，直接视为本次完成。 |
| `tests/test_engine.py:301 `test_battle_mulligan_without_swap_does_not_shuffle` |  |  | fix(调度): 禁止同实例回抽并修正收尾洗牌 | 战中调度直接结束或未换牌时不洗牌；至少交换一次才在收尾洗牌。 |
| `tests/test_engine.py:317 `test_move_swap_and_combat_trade` | v0.3.0 |  | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_engine.py:339 `test_passive_only_in_play_and_own_turn` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 被动只在式神情在场时触发，且只打在场目标（0 级不可被指定）。 |
| `tests/test_engine.py:354 `test_player_defeat_pending_end` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 牌手气绝 → 待结束：已入队的触发能力不再执行；后续伤害/治疗对气绝牌手不再生效。 |
| `tests/test_engine.py:373 `test_pending_end_blocks_insert_abilities` | v0.3.0 | v0.8.2 | fix: 穿刺/待结束/瞬发名额边界 + 组织结构小修（审查批） | 待结束：牌手气绝后，同一结算链内后续事件不再触发 insert 时机能力。 |
| `tests/test_engine.py:396 `test_player_defeat_skips_same_event_and_card_wrapup` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 致死当拍不再发受伤事件、执行插入能力或进行使用/弹回收尾。 |
| `tests/test_engine.py:415 `test_player_defeat_skips_luck_continuation` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 运势成功后的致死步骤同样终止后续步骤与使用事件。 |
| `tests/test_engine.py:432 `test_player_defeat_stops_assault_wrapup` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 普通交战致死后不再补发攻击后/战斗结束，也不播放后续气绝事件。 |
| `tests/test_engine.py:448 `test_player_defeat_stops_combat_and_extra_attacks` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 战斗牌效果或首段额外攻击致死后，不再发起任何后续战斗。 |
| `tests/test_engine.py:480 `test_player_defeat_stops_multi_wave_damage` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 多波伤害先命中牌手后，后续波次与延后气绝均停止。 |
| `tests/test_engine.py:501 `test_player_defeat_stops_repeat_substeps` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | repeat(interleaved) 首轮致死后不再执行后续子步骤或重复轮次。 |
| `tests/test_engine.py:517 `test_draw_until_lethal_self_damage_skips_haste` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 逐张自伤抽牌致死后，不再授予抽牌对应的迅捷。 |
| `tests/test_engine.py:532 `test_battle_end_lethal_skips_reuse` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 战斗结束事件致死时，即使攻击者已气绝也不再调用复用。 |
| `tests/test_engine.py:561 `test_defeat_event_has_source_and_reason` | v0.3.0 | v0.8.2 | Phase 1: core rules engine, card DB, CLI hot-seat | 气绝事件要素：来源、气绝者、原因（载荷供能力条件匹配）。 |
| `tests/test_engine.py:587 `test_hand_cap_burns_excess` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 爆牌（hand_cap=12）：移入手牌超上限的牌转而置入墓地——抽牌与 |
| `tests/test_engine.py:612 `test_empty_deck_burn_replaces_loss` | v0.3.0 |  | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 觉醒·书翁型空库替换（全卡盘点(16) 裁决：牌手级永久能力，觉醒落点写 |
| `tests/test_engine.py:663 `test_battle_mulligan_flow` | v0.3.0 |  | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 战中调度（云游，mulligan_hand）：出牌挂起 pending mulligan_pick——choose 带 |
| `tests/test_engine.py:691 `test_draw_to_pick_replaces_turn_draw` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 明心型通常抽牌终止（全卡盘点(13)：回合开始触发型）——在场形态能力：己方回合 |
| `tests/test_engine.py:737 `test_termination_sources_terminate_multi_draw` | v0.3.0 | v0.8.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 多张抽牌事件的终止语义（答复(4)）：三类终止源——明心一次性能力（盘点(13)， |
| `tests/test_engine.py:803 `test_draw_pipeline_per_card_events` | v0.3.0 | v0.8.0 | feat(引擎): 抽牌/牌移动事件管线重构+灵咒机制框架（结附事件/唯一式神唯一/抽到触发三口径）——沧海刀鸣准备 | 多抽采用尾递归：每张的移动与抽到触发结算完后，才递归抽取下一张； |
| `tests/test_engine.py:814 `test_multi_draw_tail_recursion_resumes_after_choice` | v0.8.0 | v0.8.0 | feat(吉运缘结): 完善卡图与觉醒及牌库顶结算 | 首张抽到触发产生交互时，后续牌留在牌库；作答后按原顺序续抽并结算灵咒。 |
| `tests/test_engine.py:842 `test_before_draw_count_is_remaining` | v0.3.0 | v0.8.2 | feat(引擎): 抽牌/牌移动事件管线重构+灵咒机制框架（结附事件/唯一式神唯一/抽到触发三口径）——沧海刀鸣准备 | on_before_draw 的 count = 剩余抽取数（"抽X张"= 抽牌前插入结算"抽X-1张"的递归语义）。 |
| `tests/test_engine.py:858 `test_card_move_log_visibility_and_shuffle_wording` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 移动日志：所属方见卡名，对方仅公开实例见卡名；置库与洗库文案分流。 |
| `tests/test_engine.py:905 `test_random_search_log_does_not_reveal_unique_candidate` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 随机定向检索即使仅一个候选，也只给所属方显示卡名且无重复旧日志。 |
| `tests/test_engine.py:926 `test_mulligan_move_logs_use_same_visibility` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 调度换牌也按移动双方口径记录，通用调度行不重复泄露实例。 |
| `tests/test_engine.py:948 `test_hand_cap_log_merges_burn_without_public_leak` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 爆牌合并为一次上限入墓记录，匿名方不读取牌名。 |
| `tests/test_engine.py:966 `test_graveyard_move_logs_distinguish_lifecycle_and_effects` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 用牌及形态/幻境离场不重复记录入墓，效果弃牌仍按双方口径记录。 |
| `tests/test_engine.py:1005 `test_usage_options_reject_empty_target_pool` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 使用预检与正式出牌一致：没有合法目标时不可用，出现目标后恢复。 |
| `tests/test_engine.py:1021 `test_card_move_event_payload` | v0.3.0 | v0.8.2 | feat(引擎): 抽牌/牌移动事件管线重构+灵咒机制框架（结附事件/唯一式神唯一/抽到触发三口径）——沧海刀鸣准备 | 牌移动事件载荷贯通：抽牌 = deck→hand/reason="draw"（条件匹配触发）； |
| `tests/test_engine.py:1042 `test_invocation_draw_trigger_on_draw` | v0.3.0 | v0.3.0 | feat(引擎): 抽牌/牌移动事件管线重构+灵咒机制框架（结附事件/唯一式神唯一/抽到触发三口径）——沧海刀鸣准备 | 卡牌灵咒"抽到触发"：触发位于牌移动事件内部的延时时机——抽牌事件完成时 |
| `tests/test_engine.py:1060 `test_invocation_removed_silently_on_non_draw_to_hand` | v0.3.0 | v0.3.0 | feat(引擎): 抽牌/牌移动事件管线重构+灵咒机制框架（结附事件/唯一式神唯一/抽到触发三口径）——沧海刀鸣准备 | 卡牌灵咒：检索等非抽牌入手静默移除（不触发"抽到触发"块）。 |
| `tests/test_engine.py:1076 `test_invocation_draw_trigger_on_hand_cap_burst` | v0.3.0 | v0.6.1 | feat(引擎): 抽牌/牌移动事件管线重构+灵咒机制框架（结附事件/唯一式神唯一/抽到触发三口径）——沧海刀鸣准备 | 卡牌灵咒：爆牌仍触发并移除——先发 deck→hand（reason="draw"）移动事件， |
| `tests/test_engine.py:1097 `test_end_turn_choice_pauses_turn_transition` | v0.6.1 | v0.6.1 | fix(对局): 修正交互时序、多抽顺序与灵咒卡面 | 回合结束中的占卜作答前，不得提前切换行动方或执行下一回合。 |
| `tests/test_engine.py:1117 `test_invocation_draw_trigger_order_multi_draw` | v0.3.0 | v0.6.1 | refactor(引擎): 抽牌事件改严格递归结构——延时挂起移动+插入结算抽X-1，空库判定与灵咒顺序口径归档 | 多张抽牌按牌库顶向下依次入手，各牌的移动与灵咒也保持该顺序。 |
| `tests/test_engine.py:1139 `test_invocation_shikigami_buff_ability_and_defeat` | v0.3.0 | v0.3.0 | feat(引擎): 抽牌/牌移动事件管线重构+灵咒机制框架（结附事件/唯一式神唯一/抽到触发三口径）——沧海刀鸣准备 | 式神灵咒：效果类增减益结附期间生效（类光环层——读取时求值，非临时修正）； |
| `tests/test_engine.py:1163 `test_invocation_unique_removes_same_source_only` | v0.3.0 | v0.3.0 | feat(引擎): 抽牌/牌移动事件管线重构+灵咒机制框架（结附事件/唯一式神唯一/抽到触发三口径）——沧海刀鸣准备 | [唯一]：结附后移除双方全场同源同名灵咒（移除在结附之后；新结附自身保留； |
| `tests/test_engine.py:1187 `test_invocation_shikigami_unique_per_shikigami` | v0.3.0 | v0.3.0 | feat(引擎): 抽牌/牌移动事件管线重构+灵咒机制框架（结附事件/唯一式神唯一/抽到触发三口径）——沧海刀鸣准备 | [式神唯一]：仅移除该式神上同源同名灵咒；其他式神上的同名保留。 |
| `tests/test_engine.py:1202 `test_attach_invocation_op_and_event` | v0.3.0 | v0.3.0 | feat(引擎): 抽牌/牌移动事件管线重构+灵咒机制框架（结附事件/唯一式神唯一/抽到触发三口径）——沧海刀鸣准备 | attach_invocation op：式神结附走 targets、卡牌结附走 uid；结附后 |
| `tests/test_engine.py:1228 `test_ext_registry_consistency` | v0.3.0 | v0.3.0 | feat(引擎): 规则评审批次②③⑤⑨⑩——ext集中登记/loader键白名单/kind=replace/响应窗口名额/击杀账本 | ext 登记表一致性：登记键的宿主与清除时机均为合法常量值。 |
| `tests/test_engine.py:1243 `test_ext_registry_boundary_clearing` | v0.3.0 | v0.3.0 | feat(引擎): 规则评审批次②③⑤⑨⑩——ext集中登记/loader键白名单/kind=replace/响应窗口名额/击杀账本 | 登记表驱动的边界自动清除：半回合键任一回合开始清、己方回合键己方开始清、 |
| `tests/test_engine.py:1270 `test_replace_engine_guard` | v0.3.0 | v0.3.0 | feat(引擎): 规则评审批次②③⑤⑨⑩——ext集中登记/loader键白名单/kind=replace/响应窗口名额/击杀账本 | replace 引擎守卫（loader 校验之外的兜底）：into 非 kind=replace 定义 |
| `tests/test_engine.py:1279 `test_invocation_stats_aura_survives_reset` | v0.3.0 | v0.3.0 | feat(引擎): 评审第二轮④⑪——灵咒身材增减益改读取时求值光环层/伤害流程起点统一枚举_DamageEvent.start | 灵咒身材增减益为类光环层（维护者定案）：reset_stats（日出有曜类）清除 |
| `tests/test_engine.py:1305 `test_card_trigger_display_suppressed_when_holder_not_in_play` | v0.3.0 | v0.3.0 | feat(校验): db.validate 加 text 逐字=raw 与 README 无卡名两项硬门禁；引擎非法操作报错点名规则与目标池；fix(显示): 不在场卡牌触发器不打印结算行、非公开信息结算行联机仅所属方可见；fix(cli): 热坐中途退出结果打印崩溃；docs 同步 | 结算明细显示过滤（维护者改进①）：卡牌触发器（CardDef.triggers 游离触发块） |

## tests/test_enhance.py（23 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_enhance.py:112 `test_kill_ledger_and_play_snapshot` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 击杀账本（原型：禁锢之刀 kill_count 动态数值）：按来源式神分桶累计——消灭己方 |
| `tests/test_enhance.py:150 `test_combat_kill_temp_grant_draw` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 战斗绑定一次性触发（原型：不祥之刃 temp_grants）：此战斗中消灭敌方式神 → |
| `tests/test_enhance.py:179 `test_hand_instance_enhance_accumulate` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 冲撞：兵俑在战斗区的己方回合开始 +1/+1（按手牌实例）；打出战力/护甲各含 enhance。 |
| `tests/test_enhance.py:210 `test_card_aura_grants_fast_keyword` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 妖刀姬能力：对牌手战斗伤害后，她的战斗牌获得[瞬发]（0 费），法术牌不受影响。 |
| `tests/test_enhance.py:231 `test_card_aura_turn_scope_expiry` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 妖刀姬能力的光环（scope="turn"）：所属回合结束清除，战斗牌恢复原价。 |
| `tests/test_enhance.py:251 `test_awaken_grants_haste_and_cost_zero_aura` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 觉醒·妖刀姬：打出授一次性迅捷；伤害牌手后战斗牌不耗鬼火（连续多张、不占瞬发名额）。 |
| `tests/test_enhance.py:277 `test_fast_card_under_cost_zero_aura_keeps_slot` | v0.3.0 | v0.3.0 | fix: 穿刺/待结束/瞬发名额边界 + 组织结构小修（审查批） | 瞬发卡命中 cost_zero 光环：免费由光环提供，不占用瞬发名额。 |
| `tests/test_enhance.py:296 `test_awaken_ability_reenters_on_revive` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 觉醒·妖刀姬：复活时觉醒能力再次进场 → 重新获得一次性迅捷。 |
| `tests/test_enhance.py:332 `test_card_aura_power_shield` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | card_aura 数值通道：战斗牌战力/一次性护甲读取时叠加光环数值。 |
| `tests/test_enhance.py:349 `test_card_aura_power_stacks` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 数值通道可叠加：两次授予 power 累加（与 keywords 的集合语义不同）。 |
| `tests/test_enhance.py:363 `test_card_aura_turn_filter` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | turn 限定：turn="opponent" 的光环仅敌方回合生效（伺机"敌方回合时+2力量"）。 |
| `tests/test_enhance.py:398 `test_hand_instance_random_enhance_tiers` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 随机强化分层（原型：罗生门之鬼）：茨木童子击杀式神时手牌中同名卡各随机强化一次——仅手牌实例 |
| `tests/test_enhance.py:427 `test_hand_trigger_fast_aura` | v0.3.0 | v0.8.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 伞剑（10010601）：其他友方式神攻击后本回合获得[瞬发]（手牌触发式光环， |
| `tests/test_enhance.py:451 `test_assault_on_player_counter_enhance` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 攻击计数增强（轮回）：对手对你的牌手发起的攻击每次 +1（on_before_assault |
| `tests/test_enhance.py:498 `test_form_power_delta_persistent_snapshot` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 断罪型形态增强：本局击杀计数经 persistent form_power_delta 写入， |
| `tests/test_enhance.py:522 `test_generate_snapshots_persistent_mods` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 生成点快照：generate 置入手牌即装配持久修饰；之后计数再涨， |
| `tests/test_enhance.py:549 `test_conditional_keywords_combat_nonempty` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 闪烁型条件瞬发（conditional_keywords combat_nonempty）：己方战斗区有人时 |
| `tests/test_enhance.py:569 `test_hand_count_half_amount` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 墨染型数值键 hand_count_half：按控制者当前手牌数一半（向上取整——全卡盘点(14) |
| `tests/test_enhance.py:591 `test_shikigami_has_form_condition` | v0.3.0 | v0.4.1 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 萤火点点型形态条件算子（shikigami_has_form）：己方回合开始时，若来源式神 |
| `tests/test_enhance.py:618 `test_dynamic_description_suffix_uses_existing_ledgers` | v0.4.0 |  | fix(对战): 修正结算动画与卡牌实例回手 | 角标外的增强/条件计数进入卡面括号；大合奏按固定能力顺序逐项列出。 |
| `tests/test_enhance.py:662 `test_zone_specific_enhancement_suffixes` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 手牌/牌库与场上详情分别展示关键词、永久迅捷和伤害阶层追加文本。 |
| `tests/test_enhance.py:696 `test_keyword_suffix_uses_chinese_labels_and_highlight` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | （无 docstring） |
| `tests/test_enhance.py:705 `test_hand_trigger_aura_is_per_instance` | v0.8.0 |  | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |

## tests/test_field.py（5 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_field.py:13 `test_field_original_card_enters_graveyard_on_destroy` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_field.py:37 `test_field_effect_summon_generates_original_card` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_field.py:65 `test_field_play_preserves_revealed_event_payload` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_field.py:88 `test_field_deck_play_clears_invocation_without_move_events` | v0.5.2 | v0.6.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_field.py:112 `test_field_level_aura_covers_other_shikigami` | v0.6.0 | v0.6.0 | fix(对局): 修正调度交互与牌库动画结算 | 火照之路授予所有己方式神的 1 级牌瞬发，而非仅来源式神的牌。 |

## tests/test_gui.py（11 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui.py:25 `test_menu_navigation_and_theme` | v0.3.0 | v0.6.1 | feat(gui): PySide6桌面客户端骨架——主菜单/视图栈/浅深主题切换 | （无 docstring） |
| `tests/test_gui.py:72 `test_menu_footer_disclaimer_removed` | v0.3.0 | v0.6.1 | feat(gui): 完善阶段信息与迅捷操作框 | （无 docstring） |
| `tests/test_gui.py:80 `test_main_menu_buttons_stay_centered_and_readable` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui.py:93 `test_theme_palettes_follow_bwpdiy_colors` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui.py:112 `test_settings_show_shared_version_and_manual_update_entry` | v0.3.0 | v0.6.1 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui.py:122 `test_window_close_only_confirms_live_battle` | v0.6.0 | v0.6.0 | fix(对局): 修复目标选择、占卜与手牌动画 | 窗口关闭不复用返回主菜单；非对局直接关闭，对局中可取消或确认关闭。 |
| `tests/test_gui.py:179 `test_closed_window_ignores_stale_update_callback` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui.py:196 `test_frozen_update_zip_is_staged_outside_onedir` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_gui.py:214 `test_update_requires_download_and_restart_confirmations_even_in_battle` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui.py:265 `test_background_update_errors_do_not_block_or_prompt` | v0.3.0 | v0.3.5 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui.py:283 `test_diy_refresh_updates_all_local_views` | v0.3.5 | v0.8.0 | feat(客户端): 完善阵容编辑与 DIY 内容导入 | （无 docstring） |

## tests/test_gui_appearance.py（15 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_appearance.py:26 `test_library_config_ids_match_engine_names` | v0.3.1 | v0.3.1 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_appearance.py:39 `test_appearance_store_is_sparse_and_validated` | v0.3.0 | v0.5.2 | feat(界面): 支持卡牌牌框切换与本机外观偏好 | （无 docstring） |
| `tests/test_gui_appearance.py:54 `test_shikigami_appearance_shares_store_without_overwriting_cards` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_appearance.py:65 `test_appearance_store_ignores_corrupt_and_invalid_entries` | v0.3.0 | v0.5.2 | feat(界面): 支持卡牌牌框切换与本机外观偏好 | （无 docstring） |
| `tests/test_gui_appearance.py:81 `test_cardart_uses_current_appearance_for_payload_and_layout` | v0.3.0 | v0.8.0 | feat(界面): 支持卡牌牌框切换与本机外观偏好 | （无 docstring） |
| `tests/test_gui_appearance.py:126 `test_prewarm_tracks_only_selected_appearance` | v0.3.0 | v0.8.0 | feat(界面): 支持卡牌牌框切换与本机外观偏好 | （无 docstring） |
| `tests/test_gui_appearance.py:163 `test_card_widget_passes_frame_variant_override` | v0.3.0 | v0.4.1 | feat(界面): 支持卡牌牌框切换与本机外观偏好 | （无 docstring） |
| `tests/test_gui_appearance.py:174 `test_appearance_dialog_menu_frame_order_back_and_confirm` | v0.4.1 | v0.5.2 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | （无 docstring） |
| `tests/test_gui_appearance.py:222 `test_codex_left_click_detail_and_right_click_appearance` | v0.4.1 | v0.6.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | （无 docstring） |
| `tests/test_gui_appearance.py:255 `test_codex_overview_has_no_right_click_appearance` | v0.6.1 | v0.8.0 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui_appearance.py:278 `test_choice_selection_preserves_size_without_yellow_glow` | v0.6.0 | v0.8.0 | fix(对局): 统一选择状态并完善占卜拖拽 | （无 docstring） |
| `tests/test_gui_appearance.py:302 `test_field_portrait_uses_runtime_durability` | v0.8.0 | v0.8.0 | feat(界面): 增加双方幻境队列显示 | （无 docstring） |
| `tests/test_gui_appearance.py:330 `test_field_portrait_component_options` | v0.8.0 | v0.8.1 | feat(客户端): 完善幻境队列并发布 0.8.0 | （无 docstring） |
| `tests/test_gui_appearance.py:354 `test_scrollbar_hover_uses_both_theme_palettes` | v0.8.1 | v0.8.1 | feat(版本): 完成 0.8.1 界面与结算修正 | 全局滚动条在两种主题、两个方向都使用统一金色悬停反馈。 |
| `tests/test_gui_appearance.py:378 `test_saved_appearance_reaches_entity_renderers` | v0.8.1 | v0.8.1 | fix(版本): 完成 0.8.1 结算与牌框修正 | 衍生物回退基础式神框色，也可被自身及生成来源设置覆盖。 |

## tests/test_gui_assets.py（18 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_assets.py:31 `test_dice_faces_preserve_six_face_template_frame` | v0.3.0 | v0.3.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_assets.py:46 `test_named_cardbacks_and_persistent_defaults` | v0.3.0 |  | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_assets.py:69 `test_cardbacks_use_same_body_size_despite_decorative_alpha` | v0.3.1 |  | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_assets.py:76 `test_empty_deck_pixmap_crops_sidebar_and_uses_cardback_orientation` | v0.3.0 |  | fix(对局): 修正牌库数量空库与扇形朝向 | （无 docstring） |
| `tests/test_gui_assets.py:90 `test_end_turn_background_is_optional_and_persistent` | v0.3.0 | v0.3.1 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_assets.py:114 `test_end_turn_word_art_is_60_percent_of_button` | v0.3.1 | v0.3.1 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_assets.py:144 `test_turn_word_art_follows_theme` | v0.3.0 | v0.4.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_assets.py:155 `test_card_status_badges_render` | v0.4.0 | v0.4.0 | feat(界面): 完善后台重建与手牌状态标记 | （无 docstring） |
| `tests/test_gui_assets.py:165 `test_engine_emits_structured_defeat_and_luck_events` | v0.3.0 | v0.4.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_assets.py:191 `test_engine_emits_actual_heal_visuals_only` | v0.3.0 | v0.3.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_assets.py:206 `test_engine_emits_immune_and_upgrade_visuals` | v0.3.0 |  | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_assets.py:228 `test_engine_emits_damage_visuals_for_shikigami_and_player` | v0.3.0 | v0.6.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_assets.py:243 `test_hand_visual_events_cover_draw_generate_return_and_burst` | v0.6.0 | v0.6.0 | feat(对局): 重做抽牌与生成入手动画 | 入手事件携带卡面/公开性；爆牌以 burst 标记进入渐隐动画。 |
| `tests/test_gui_assets.py:279 `test_generate_public_metadata_and_online_sanitization` | v0.6.0 | v0.6.0 | feat(对局): 重做抽牌与生成入手动画 | 明确 id 的生成默认公开，随机池默认非公开；联机仅隐藏非公开卡面 id。 |
| `tests/test_gui_assets.py:304 `test_deck_visual_events_distinguish_source_privacy` | v0.6.0 | v0.8.2 | feat(对局): 补充置库动画与公开性标记 | （无 docstring） |
| `tests/test_gui_assets.py:331 `test_online_private_card_move_sanitizes_invocation_snapshot` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 非公开敌方入手/置库同时脱敏卡面 id 与灵咒快照，己方及公开正面保留。 |
| `tests/test_gui_assets.py:355 `test_combat_movement_and_card_animation_precede_effects` | v0.3.0 | v0.8.2 | fix(对局): 修正动画时序与设置预览 | （无 docstring） |
| `tests/test_gui_assets.py:383 `test_remote_cardback_override_rejects_unknown_names_and_paths` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |

## tests/test_gui_battle.py（289 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_battle.py:126 `test_hand_art_preserves_runtime_and_detail` | v0.3.0 |  | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_battle.py:167 `test_illegal_action_after_partial_effect_starts_pending_visuals` |  |  | fix(对局): 修正结算队列与界面表现 | 部分效果已产生视觉事件后再报错，也必须启动队列而非等下次操作才播放。 |
| `tests/test_gui_battle.py:185 `test_deck_out_result_waits_for_turn_start_visuals` |  |  | fix(对局): 修正结算队列与界面表现 | 空牌库通常抽牌判负：回合开始横幅与效果动画全部收尾后才显示终局。 |
| `tests/test_gui_battle.py:209 `test_battle_labels_use_card_description_font` |  |  | fix(对局): 修正结算队列与界面表现 | 主界面按钮、阶段、数量、提示及结果文本统一使用卡面描述字体。 |
| `tests/test_gui_battle.py:225 `test_fixed_seed_setting_controls_hotseat_rng` |  |  | fix(版本): 完成 0.8.4 幻境归属与热坐诊断 | 固定 seed 设置持久化，启用输入后热坐初始手牌可重复。 |
| `tests/test_gui_battle.py:249 `test_ui_click_and_dialog_events_are_logged` |  |  | fix(版本): 完成 0.8.4 幻境归属与热坐诊断 | GUI 按钮与弹窗事件写入独立 UI 诊断日志，不进局内对局记录。 |
| `tests/test_gui_battle.py:260 `test_summon_entity_uses_card_artwork_config` | v0.8.0 |  | fix(界面): 修复开局素材、调度与幻境显示 | 石钵等召唤物的卡图配置位于 cards 目录，小卡不得退成灰底占位。 |
| `tests/test_gui_battle.py:286 `test_startup_only_lists_standard_and_enters_game` | v0.3.0 |  | feat(gui): 本地热坐对战视图——场况/手牌/目标选择/结算播放/战斗记录 | （无 docstring） |
| `tests/test_gui_battle.py:307 `test_hotseat_setup_rules_and_player_name_input` |  |  | fix(热坐): 修复调度卡死并增加开局确认 | （无 docstring） |
| `tests/test_gui_battle.py:325 `test_hotseat_setup_environment_controls_game_database` | v0.3.3 |  | feat(客户端): 完善 DIY 配置与联机自动重连 | （无 docstring） |
| `tests/test_gui_battle.py:343 `test_hotseat_standard_rules_follow_data_environment` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui_battle.py:355 `test_hotseat_diy_toggle_refreshes_available_decks` | v0.3.3 | v0.6.1 | feat(客户端): 完善 DIY 配置与联机自动重连 | （无 docstring） |
| `tests/test_gui_battle.py:378 `test_hotseat_free_rules_include_nonstandard_diy_deck` | v0.3.4 | v0.3.4 | feat(客户端): 拆分数据环境与卡组规则 | （无 docstring） |
| `tests/test_gui_battle.py:402 `test_perspective_reuses_slots_and_continuous_ellipse` | v0.3.0 | v0.8.0 | fix(gui): 优化卡组与对局视觉布局 | （无 docstring） |
| `tests/test_gui_battle.py:431 `test_field_queue_direction_and_overflow` | v0.8.0 |  | feat(界面): 增加双方幻境队列显示 | （无 docstring） |
| `tests/test_gui_battle.py:506 `test_field_durability_uses_right_center_layout` |  |  | fix(界面): 优化幻境队列邻接布局 | 耐久组件沿用全局横坐标，垂直中心与幻境中心对齐。 |
| `tests/test_gui_battle.py:528 `test_field_queue_dynamic_glow_and_ability_overflow` | v0.8.0 |  | feat(客户端): 完善幻境队列并发布 0.8.0 | 队首泛光随补位更新；省略号计入牌手能力，能力组件按叠加性绘制。 |
| `tests/test_gui_battle.py:577 `test_field_and_ability_right_click_detail_shortcuts` | v0.8.0 |  | feat(客户端): 完善幻境队列并发布 0.8.0 | 幻境/能力小图分别打开当前原牌；省略号打开所属牌手完整队列。 |
| `tests/test_gui_battle.py:620 `test_field_queue_sync_reuses_items_and_refreshes_durability` | v0.8.0 | v0.8.0 | feat(界面): 增加双方幻境队列显示 | （无 docstring） |
| `tests/test_gui_battle.py:680 `test_hand_status_badges` | v0.4.0 | v0.8.0 | feat(界面): 完善后台重建与手牌状态标记 | （无 docstring） |
| `tests/test_gui_battle.py:701 `test_status_card_art_keeps_unmarked_frame_height` | v0.6.0 | v0.6.1 | fix(对局): 修正调度交互与牌库动画结算 | （无 docstring） |
| `tests/test_gui_battle.py:718 `test_hand_hit_shape_uses_alpha_instead_of_rectangle` | v0.6.0 | v0.6.1 | fix(对局): 修正爆能与回合开始动画交互 | （无 docstring） |
| `tests/test_gui_battle.py:744 `test_placeholder_hand_art_is_transparent_and_keeps_top_hit` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | 占位插画不加底衬，且其透明外延不把点击让给下层手牌。 |
| `tests/test_gui_battle.py:758 `test_scene_hand_order_reveal_and_overlay` | v0.3.0 | v0.6.1 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:780 `test_nightmare_snapshot_cleared_after_damage` | v0.4.0 | v0.6.1 | feat(界面): 完善后台重建与手牌状态标记 | （无 docstring） |
| `tests/test_gui_battle.py:805 `test_invocation_clear_event_refreshes_hand_art` | v0.6.0 | v0.8.0 | fix(对局): 修正调度交互与牌库动画结算 | （无 docstring） |
| `tests/test_gui_battle.py:831 `test_hand_invocation_snapshot_survives_effect_sync` | v0.8.0 | v0.8.0 | fix(结算): 修正伤害转移并修复抽牌动画与 portrait 适配 | 灵咒效果引发后续状态同步时，入手快照保留到 invocation_clear。 |
| `tests/test_gui_battle.py:852 `test_own_hand_display_sort_preserves_acquisition_sequence` | v0.3.0 | v0.8.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:880 `test_hand_layout_spacing_and_vertical_anchor` | v0.6.0 | v0.6.0 | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_gui_battle.py:909 `test_hand_layout_shifts_shikigami_slots_left` | v0.3.0 | v0.6.0 | feat(gui): 优化手牌半高与密集布局 | （无 docstring） |
| `tests/test_gui_battle.py:920 `test_hand_spacing_twelve_cards_avoid_shikigami_and_keep_placeholder` | v0.3.0 | v0.3.0 | feat(gui): 优化手牌半高与密集布局 | （无 docstring） |
| `tests/test_gui_battle.py:944 `test_hand_spacing_highlighted_fallback_cards_avoid_shikigami` | v0.3.0 | v0.3.0 | fix(gui): 预留手牌高亮外扩间距 | （无 docstring） |
| `tests/test_gui_battle.py:978 `test_scene_missing_hand_and_form_art_renders_full_card` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1003 `test_scene_render_failure_has_visible_text_fallback` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1021 `test_scene_render_checks_resources_once_per_changed_sync` | v0.3.0 | v0.3.0 | perf(对局): 复用未变化图元并同步修复文档 | （无 docstring） |
| `tests/test_gui_battle.py:1042 `test_card_owner_seat_handles_dual_owner_and_replacement` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1055 `test_battle_page_has_zero_outer_margins` | v0.3.0 | v0.3.0 | fix(gui): 调整对局布局与出牌动画 | （无 docstring） |
| `tests/test_gui_battle.py:1093 `test_shiki_card_has_no_extra_stat_text_badge` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1099 `test_hand_playable_border_colors` | v0.3.0 | v0.8.2 | feat(gui): 修正卡图比例与操作阶段反馈 | （无 docstring） |
| `tests/test_gui_battle.py:1128 `test_single_non_base_usage_has_green_outline` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 唯一合法项不是基础使用时显示绿色；无合法目标则完全不可操作。 |
| `tests/test_gui_battle.py:1151 `test_usage_reasons_are_concise_and_prioritized` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 多择提示使用单行短类别，同时限制按鬼火/能量/等级/眩晕/目标/条件排序。 |
| `tests/test_gui_battle.py:1193 `test_playable_card_uses_alpha_contour_glow_not_tight_box` | v0.3.0 | v0.8.2 | feat(gui): 完善机制说明与多择用牌交互 | （无 docstring） |
| `tests/test_gui_battle.py:1227 `test_operation_glow_bounds_cover_scene_update_region` | v0.3.0 | v0.3.0 | fix(gui): 清理联机多择状态并补全光效边界 | （无 docstring） |
| `tests/test_gui_battle.py:1245 `test_phase_label_shows_two_lines_and_remaining_upgrades` | v0.3.0 | v0.3.0 | feat(gui): 完善阶段信息与迅捷操作框 | （无 docstring） |
| `tests/test_gui_battle.py:1261 `test_handoff_preserves_phase_until_confirmed` | v0.3.0 |  | fix(项目): 同步资源并完善安全与交互 | （无 docstring） |
| `tests/test_gui_battle.py:1275 `test_haste_assault_border_is_blue_for_all_keyword_sources` | v0.3.0 |  | feat(gui): 完善阶段信息与迅捷操作框 | （无 docstring） |
| `tests/test_gui_battle.py:1288 `test_haste_upgrade_border_remains_yellow` | v0.3.0 |  | fix(gui): 限制迅捷蓝框至战斗阶段 | （无 docstring） |
| `tests/test_gui_battle.py:1299 `test_one_shot_haste_border_returns_yellow_after_assault` | v0.3.0 |  | feat(gui): 完善阶段信息与迅捷操作框 | （无 docstring） |
| `tests/test_gui_battle.py:1312 `test_opening_mulligan_start_requires_confirmation_before_scene` |  |  | fix(热坐): 修复调度卡死并增加开局确认 | 阵容与先后手结束后先确认调度方，确认前不显示场况和起手。 |
| `tests/test_gui_battle.py:1345 `test_initial_mulligan_waits_for_opening_and_reviews_final_hand` | v0.6.0 |  | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_gui_battle.py:1384 `test_initial_mulligan_dialog_closes_before_each_handoff` | v0.6.1 | v0.6.1 | fix(对局): 修正交互时序、多抽顺序与灵咒卡面 | （无 docstring） |
| `tests/test_gui_battle.py:1430 `test_initial_mulligan_has_no_hand_or_deck_visual_events` | v0.6.0 | v0.6.0 | fix(对局): 修正调度交互与动画帧顺序 | （无 docstring） |
| `tests/test_gui_battle.py:1441 `test_initial_mulligan_completion_has_no_hand_motion` | v0.6.0 | v0.6.0 | fix(对局): 修正调度交互与牌库动画结算 | （无 docstring） |
| `tests/test_gui_battle.py:1480 `test_initial_mulligan_keeps_background_scene_stable` | v0.6.0 | v0.8.0 | fix(对局): 修复调度闪烁与选项布局 | （无 docstring） |
| `tests/test_gui_battle.py:1502 `test_mulligan_rebuild_keeps_dialog_geometry_stable` | v0.8.0 | v0.8.0 | fix(界面): 修复开局素材、调度与幻境显示 | 同数候选换牌时不得短暂收起选项区，否则主窗口右侧会随弹窗缩放矢闪。 |
| `tests/test_gui_battle.py:1525 `test_mulligan_log_counts_follow_hotseat_viewer` | v0.5.0 | v0.8.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_gui_battle.py:1546 `test_playable_hand_has_no_blue_frame` | v0.3.0 | v0.5.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1559 `test_hand_deck_text_contrast_and_visible_outer_margins` | v0.3.0 | v0.5.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_battle.py:1589 `test_summoned_fifth_shikigami_keeps_refresh_and_next_upgrade_available` | v0.3.0 | v0.8.1 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | 召唤物只占战斗区、不改变准备区座次，离场后不保留气绝小卡。 |
| `tests/test_gui_battle.py:1643 `test_player_item_has_original_avatar_orbs_and_badges` | v0.3.0 | v0.6.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1656 `test_player_item_paints_combined_assault_component` | v0.6.0 | v0.6.0 | feat(对局): 完善状态详情与调度交互 | 出击组件：力量/护甲分居两侧，特殊关键字替换中央图标并同步剩余次数。 |
| `tests/test_gui_battle.py:1697 `test_player_item_paints_health_and_signed_shield_icons` | v0.3.0 | v0.6.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_battle.py:1732 `test_player_health_icon_preserves_native_aspect` | v0.3.1 | v0.3.3 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_battle.py:1767 `test_card_detail_hides_deck_builder_copy_count` | v0.3.0 | v0.3.1 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1781 `test_scene_card_art_preserves_ratio_and_visible_outer_margins` | v0.3.0 | v0.6.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_battle.py:1799 `test_hand_drag_ghost_uses_quarter_native_height` | v0.6.0 | v0.6.0 | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_gui_battle.py:1813 `test_scene_card_art_geometry_change_is_notified` | v0.3.0 | v0.6.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1822 `test_shiki_detail_uses_diy_card_art` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1839 `test_hand_detail_uses_owner_seat_level_color` | v0.3.0 | v0.5.2 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1858 `test_public_instance_detail_uses_actual_owner_seat` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_battle.py:1885 `test_shiki_detail_uses_seat_level_color` | v0.3.0 | v0.5.2 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1898 `test_upgrade_focus_only_highlights_legal_shikigami` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1922 `test_upgrade_focus_requires_current_legal_action` | v0.3.0 | v0.4.1 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:1933 `test_untargeted_assault_drag_highlights_only_source_and_arrow` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | （无 docstring） |
| `tests/test_gui_battle.py:1952 `test_direct_assault_focus_does_not_highlight_default_player` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | （无 docstring） |
| `tests/test_gui_battle.py:1966 `test_player_orb_and_turn_button_stay_bounded` | v0.3.0 | v0.3.1 | fix(对局): 修正运势交互与全卡版本数据 | （无 docstring） |
| `tests/test_gui_battle.py:1988 `test_battle_window_minimum_height_fits_common_900px_window` | v0.3.0 | v0.3.1 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:2000 `test_battle_view_keeps_aspect_ratio_with_letterboxing` | v0.3.0 | v0.3.0 | fix(gui): 修复视图等比适配与拖拽动画竞态 | （无 docstring） |
| `tests/test_gui_battle.py:2016 `test_scene_hand_and_controls_fit_horizontally_with_fixed_turn_center` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_battle.py:2056 `test_scene_labels_do_not_occlude_shikigami` | v0.3.0 | v0.3.1 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2072 `test_shiki_placeholder_contains_name_level_and_stats` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2085 `test_combat_zone_reuses_items_and_returns_them_to_preparation` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2102 `test_assault_timer_finishes_and_refreshes_public_state` | v0.3.0 | v0.8.0 | feat(gui): 优化对局布局与卡牌详情显示 | （无 docstring） |
| `tests/test_gui_battle.py:2129 `test_assault_consumption_refreshes_player_before_battle` | v0.8.0 | v0.8.0 | feat(客户端): 完善幻境队列并发布 0.8.0 | 确认出击并消耗加成后，牌手快照先于出击动画刷新次数与加成。 |
| `tests/test_gui_battle.py:2159 `test_combat_card_boost_consumption_emits_player_snapshot` | v0.8.0 | v0.8.0 | feat(客户端): 完善幻境队列并发布 0.8.0 | 允许战斗牌消耗出击加成时，也在战斗结算前生成牌手刷新快照。 |
| `tests/test_gui_battle.py:2178 `test_scene_both_combatants_do_not_overlap_preparation` | v0.3.0 | v0.8.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2199 `test_battle_entities_use_diy_small_card_renderer` | v0.3.0 | v0.5.2 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:2218 `test_loading_indicator_uses_real_tenths` | v0.3.0 | v0.3.0 | feat(gui): 使用原生尺寸合成并纳入卡图配置 | （无 docstring） |
| `tests/test_gui_battle.py:2244 `test_scene_loading_lifecycle` | v0.3.0 | v0.6.0 | feat(gui): 使用原生尺寸合成并纳入卡图配置 | （无 docstring） |
| `tests/test_gui_battle.py:2257 `test_opening_and_turn_start_banners` | v0.3.0 | v0.6.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:2280 `test_scene_sources_have_independent_legal_targets` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2314 `test_non_hunt_drag_outside_source_assaults` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2328 `test_drag_click_and_return_to_source_cancel` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2348 `test_hunt_and_targeted_card_require_legal_drop` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2387 `test_untargeted_card_drag_plays_without_target` | v0.3.0 | v0.4.1 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2408 `test_drag_sources_require_current_legal_action` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2438 `test_scene_assault_playable_allows_energy_payment` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:2456 `test_scene_assault_playable_follows_enraged_attacker` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:2467 `test_scene_assault_playable_follows_combat_zone_lock` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:2488 `test_scene_native_render_heights` | v0.3.0 | v0.6.0 | feat(gui): 使用原生尺寸合成并纳入卡图配置 | （无 docstring） |
| `tests/test_gui_battle.py:2503 `test_scene_card_art_receives_runtime_display` | v0.3.0 | v0.6.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_battle.py:2564 `test_scene_unchanged_render_signature_reuses_only_stable_art` | v0.3.0 | v0.8.0 | perf(对局): 复用未变化图元并同步修复文档 | （无 docstring） |
| `tests/test_gui_battle.py:2613 `test_scene_unchanged_render_signature_invalidates_snapshot_view_and_reset` | v0.3.0 | v0.8.0 | perf(对局): 复用未变化图元并同步修复文档 | （无 docstring） |
| `tests/test_gui_battle.py:2643 `test_scene_unchanged_render_signature_invalidates_visual_settings` | v0.3.0 | v0.5.0 | perf(对局): 复用未变化图元并同步修复文档 | （无 docstring） |
| `tests/test_gui_battle.py:2698 `test_scene_reset_then_resize_without_game` | v0.3.0 | v0.3.0 | fix(对局): 修正空状态布局与失败渲染重试 | （无 docstring） |
| `tests/test_gui_battle.py:2708 `test_scene_failed_render_is_retried_without_redrawing_successes` | v0.3.0 | v0.4.1 | fix(对局): 修正空状态布局与失败渲染重试 | （无 docstring） |
| `tests/test_gui_battle.py:2753 `test_scene_direct_sync_state_viewer_change_invalidates_signatures` | v0.3.0 | v0.4.1 | fix(对局): 修正空状态布局与失败渲染重试 | （无 docstring） |
| `tests/test_gui_battle.py:2765 `test_drag_visuals_cancel_and_hand_left_click_has_no_detail` | v0.3.0 | v0.5.0 | fix(gui): 修正对局交互与描述渲染 | （无 docstring） |
| `tests/test_gui_battle.py:2789 `test_mulligan_dialog_width_grows_to_five_cards_then_scrolls` | v0.5.0 |  | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_gui_battle.py:2823 `test_initial_mulligan_click_selection_keeps_dialog_operable` |  |  | fix(热坐): 修复调度卡死并增加开局确认 | 首次选择只置灰其他卡，确认后仍能继续调度并完成，不出现全窗禁用。 |
| `tests/test_gui_battle.py:2855 `test_initial_mulligan_uses_dialog_without_activating_scene_hand` | v0.5.0 |  | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_gui_battle.py:2870 `test_mulligan_answer_recovers_from_stale_context` |  |  | fix(热坐): 修复调度卡死并增加开局确认 | 作答时上下文已变化也重新同步弹窗，不能永久停留在全窗禁用状态。 |
| `tests/test_gui_battle.py:2883 `test_mulligan_same_uid_never_reenters_and_dialog_stays_enabled` |  |  | fix(调度): 禁止同实例回抽并修正收尾洗牌 | 先选换出牌再交换位置，同 UID 不得立即回抽；弹窗在换牌后保持可用。 |
| `tests/test_gui_battle.py:2898 `test_choice_immediate_feedback_restores_invalid_answer` | v0.3.0 |  | fix(交互): 修正调度回顾与选择弹窗布局反馈 | （无 docstring） |
| `tests/test_gui_battle.py:2931 `test_choice_session_boundary_return_to_menu_cancels_answer` | v0.3.0 | v0.3.0 | fix(交互): 防止延迟作答越过会话边界 | （无 docstring） |
| `tests/test_gui_battle.py:2957 `test_scene_commands_apply_through_existing_engine` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:2992 `test_play_card_error_is_visible_until_message_is_cleared` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3003 `test_play_card_drop_target_validates_selected_usage` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3023 `test_drag_method_targets_and_blank_drop_follow_selected_usage` | v0.3.0 | v0.5.2 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3089 `test_subcard_method_target_override_gui` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_battle.py:3116 `test_drag_reinforce_targets_use_selected_subcard` | v0.3.0 | v0.5.2 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3165 `test_target2_only_card_does_not_become_drag_primary_target` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3187 `test_scene_controls_show_public_counts_and_round_end_turn` | v0.3.0 | v0.5.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3205 `test_preparation_spread_aligns_combat_and_own_hand_label_positions` | v0.3.1 | v0.3.1 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_battle.py:3237 `test_deck_back_reference_geometry_mirrors_about_end_turn_button` | v0.3.1 | v0.3.1 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_battle.py:3265 `test_deck_count_labels_clear_rotated_deck_backs` | v0.3.0 | v0.3.1 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_battle.py:3293 `test_hotseat_new_games_use_random_seeds` | v0.3.0 |  | feat(gui): 优化界面交互并同步卡牌数据与卡图 | （无 docstring） |
| `tests/test_gui_battle.py:3318 `test_new_mulligan_replaces_previous_game_scene` |  |  | fix(版本): 优化构筑加载并修正 0.8.3 回归 | 新对局首次调度即绑定新游戏与新场况，不保留上一场终局数值。 |
| `tests/test_gui_battle.py:3338 `test_deck_top_overlay_drag_plays_level_one_without_orb` | v0.6.0 |  | feat(对局): 修复交互与动画并完善牌库顶出牌 | （无 docstring） |
| `tests/test_gui_battle.py:3375 `test_deck_top_overlay_refreshes_during_deck_changes` | v0.6.0 | v0.6.0 | fix(对局): 修正调度交互与牌库动画结算 | （无 docstring） |
| `tests/test_gui_battle.py:3450 `test_deck_count_empty_deck_settings_and_resize_share_layout` | v0.3.0 | v0.3.0 | fix(对局): 修正牌库数量空库与扇形朝向 | （无 docstring） |
| `tests/test_gui_battle.py:3471 `test_shiki_normal_status_only_shows_core_fields` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:3491 `test_card_detail_hides_runtime_summary` | v0.3.0 | v0.3.0 | fix(对局): 修正运势交互与全卡版本数据 | （无 docstring） |
| `tests/test_gui_battle.py:3511 `test_card_detail_uses_only_matching_hand_info` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:3533 `test_card_detail_passes_structured_render_stats` | v0.3.0 |  | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3551 `test_battle_card_detail_hides_environment_switch` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 对局详情只显示当前版本，构筑详情仍可切换数据环境。 |
| `tests/test_gui_battle.py:3566 `test_card_detail_appends_only_enhance_missing_from_badges` | v0.3.3 |  | fix(对局): 修复爆能时序与详情动画显示 | （无 docstring） |
| `tests/test_gui_battle.py:3593 `test_awaken_detail_separates_permanent_and_form_base` | v0.3.0 | v0.4.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3636 `test_revealed_enemy_hand_detail_is_static` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3655 `test_hidden_enemy_hand_has_no_detail_signal` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3672 `test_shiki_runtime_details_cover_registered_state` | v0.3.0 | v0.6.0 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:3760 `test_shiki_detail_omits_empty_optional_columns` | v0.3.0 | v0.4.0 | feat(gui): 重排式神额外状态与机制详情 | （无 docstring） |
| `tests/test_gui_battle.py:3773 `test_shikigami_mechanisms_include_extra_status_keywords_in_order` | v0.3.0 | v0.3.0 | feat(gui): 重排式神额外状态与机制详情 | （无 docstring） |
| `tests/test_gui_battle.py:3786 `test_secret_delayed_target_follows_holder_perspective` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:3815 `test_log_button_is_a_scene_control_on_the_left` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:3841 `test_log_dialog_is_nonmodal_reused_and_preserves_timeline` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:3866 `test_player_detail_uses_silent_standard_dialog` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:3895 `test_player_detail_requires_content_and_single_field_is_compact` | v0.3.0 | v0.5.2 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_battle.py:3918 `test_player_detail_fields_abilities_scroll_and_card_click` | v0.3.0 | v0.8.0 | feat(gui): 展示牌手幻境与牌手能力详情 | （无 docstring） |
| `tests/test_gui_battle.py:3993 `test_player_detail_empty_fields_and_legacy_ability_have_no_placeholder` | v0.3.0 | v0.8.0 | feat(gui): 展示牌手幻境与牌手能力详情 | （无 docstring） |
| `tests/test_gui_battle.py:4008 `test_player_left_click_only_selects_legal_target` | v0.3.0 |  | fix(gui): 修正对局交互与描述渲染 | （无 docstring） |
| `tests/test_gui_battle.py:4040 `test_turn_start_log_lines_use_viewer_side_colors` |  |  | fix(版本): 修正代伤与人面树并整理测试清单 | 回合开始记录按当前查看方显示己方蓝、敌方红。 |
| `tests/test_gui_battle.py:4057 `test_log_dialog_closes_on_new_game_and_return` | v0.3.0 |  | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:4067 `test_upgrade_assault_and_end_turn` | v0.3.0 | v0.3.0 | feat(gui): 本地热坐对战视图——场况/手牌/目标选择/结算播放/战斗记录 | （无 docstring） |
| `tests/test_gui_battle.py:4087 `test_newly_upgraded_action_legality` | v0.3.0 | v0.3.0 | fix(日志): 统一文件命名并清理重复噪声 | （无 docstring） |
| `tests/test_gui_battle.py:4110 `test_extra_upgrade_blocks_actions_until_complete` | v0.3.0 | v0.3.0 | fix(日志): 统一文件命名并清理重复噪声 | （无 docstring） |
| `tests/test_gui_battle.py:4127 `test_upgrade_with_defeated_shikigami_keeps_hand_usable` | v0.3.0 | v0.3.0 | fix(日志): 统一文件命名并清理重复噪声 | （无 docstring） |
| `tests/test_gui_battle.py:4139 `test_battle_timeline_not_duplicated_in_application_log` | v0.3.0 | v0.4.0 | test(GUI): 重命名时间线去重用例 | （无 docstring） |
| `tests/test_gui_battle.py:4150 `test_hunt_click_target_completes_optional_assault` | v0.4.0 | v0.4.0 | fix(热坐): 修复追猎点选目标结算 | （无 docstring） |
| `tests/test_gui_battle.py:4167 `test_play_card_with_target_mode` | v0.3.0 | v0.4.0 | feat(gui): 本地热坐对战视图——场况/手牌/目标选择/结算播放/战斗记录 | （无 docstring） |
| `tests/test_gui_battle.py:4188 `test_pending_choice_answer` | v0.3.0 | v0.8.2 | feat(gui): 本地热坐对战视图——场况/手牌/目标选择/结算播放/战斗记录 | （无 docstring） |
| `tests/test_gui_battle.py:4211 `test_pending_choice_minimize_suspends_and_restores_same_dialog` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 关闭动作禁用；最小化挂起必答选择，恢复同一实例前禁止其他对局操作。 |
| `tests/test_gui_battle.py:4264 `test_mulligan_update_does_not_leave_visible_dialog_suspended` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 同类调度候选更新并重新显示时，必须同步解除旧的挂起锁。 |
| `tests/test_gui_battle.py:4286 `test_start_game_discards_suspended_choice_before_opening` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 直接重开时旧弹窗不得跨开局动画残留或被恢复按钮重新打开。 |
| `tests/test_gui_battle.py:4306 `test_battle_mulligan_choice_dialog_lists_and_replaces_hand` | v0.4.1 | v0.8.2 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | 云游与初始调度一致：列出当前手牌，选牌替换后刷新候选，可主动结束。 |
| `tests/test_gui_battle.py:4344 `test_search_deck_choice_dialog_single_option` | v0.3.0 |  | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | 牌库选择检索仅一个候选也显示共用选择窗，作答后原实例入手。 |
| `tests/test_gui_battle.py:4374 `test_despawned_shiki_item_survives_until_defeat_animation_finishes` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 召唤物离场后仍保留图元到气绝/回位动画结束，再按终态清理。 |
| `tests/test_gui_battle.py:4402 `test_despawned_move_event_uses_combat_fallback_position` |  |  | fix(热坐): 修复召唤物回位卡死与幻境间距 | 召唤物已离场时不再按布局字典取座次，回位动画不得抛 KeyError 卡死。 |
| `tests/test_gui_battle.py:4424 `test_summon_item_removed_immediately_after_defeat_visual` |  |  | fix(热坐): 修复召唤物回位卡死与幻境间距 | 召唤物在气绝动画结束即移除，不依赖后续全量同步，也不显示无限气绝。 |
| `tests/test_gui_battle.py:4449 `test_field_summon_choice_dialog_horizontal_cards_click_closes` | v0.3.0 |  | feat(gui): 统一卡图式选择交互 | 残阳无影候选使用共用卡图横滚视图；真实点击后作答并销毁旧窗。 |
| `tests/test_gui_battle.py:4540 `test_real_yaml_discard_pick_click_draws_three_and_closes` | v0.3.0 | v0.3.0 | test(机制): 规范真实抽牌用例命名 | 真实余辉完成弃牌与抽三后，pending 与旧选择窗均关闭。 |
| `tests/test_gui_battle.py:4585 `test_discard_pick_choice_dialog_click_maps_uid_and_renews_dialog` | v0.3.0 | v0.8.2 | feat(gui): 统一卡图式选择交互 | 余辉型连续弃牌保留 uid 映射，下一 pending 使用新窗而不复用旧选项。 |
| `tests/test_gui_battle.py:4637 `test_hotseat_exit_requires_confirmation` | v0.3.0 | v0.8.2 | perf(gui): 优化卡图增量加载与对局交互 | （无 docstring） |
| `tests/test_gui_battle.py:4652 `test_effect_revive_refreshes_awaken_haste_and_card_art` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 效果复活重新授予觉醒迅捷，并同步刷新式神小卡蓝框。 |
| `tests/test_gui_battle.py:4689 `test_hotseat_result_waits_only_for_lethal_player_damage` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 终局止于牌手受伤动画，随后直接显示胜负且不再播放气绝。 |
| `tests/test_gui_battle.py:4721 `test_game_over_is_immediate_and_right_click_details_remain_available` | v0.3.0 | v0.8.2 | fix(gui): 修正对局交互与描述渲染 | （无 docstring） |
| `tests/test_gui_battle.py:4784 `test_game_over_banner_returns_to_menu` | v0.3.0 | v0.3.0 | feat(gui): 本地热坐对战视图——场况/手牌/目标选择/结算播放/战斗记录 | （无 docstring） |
| `tests/test_gui_battle.py:4798 `test_main_window_hotseat_page_and_theme` | v0.3.0 | v0.3.0 | feat(gui): 本地热坐对战视图——场况/手牌/目标选择/结算播放/战斗记录 | （无 docstring） |
| `tests/test_gui_battle.py:4824 `test_play_method_and_second_target` | v0.3.0 | v0.5.2 | feat(gui): 本地热坐对战视图——场况/手牌/目标选择/结算播放/战斗记录 | （无 docstring） |
| `tests/test_gui_battle.py:4867 `test_card_option_preserves_hand_identity_and_runtime_art` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_battle.py:4887 `test_card_option_resolves_field_form_and_virtual_render_overrides` | v0.5.2 | v0.8.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_battle.py:4915 `test_field_pick_labels_owner_and_intensity` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_gui_battle.py:4939 `test_subcard_single_option_skips_choice_dialog` | v0.5.2 | v0.8.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_battle.py:4954 `test_subcard_choices_use_derived_cards_and_actual_burst` | v0.5.2 | v0.6.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_battle.py:4978 `test_burst_choice_aligns_card_axes_and_cancel_has_no_animation` | v0.6.0 | v0.8.0 | fix(对局): 修正爆能与回合开始动画交互 | （无 docstring） |
| `tests/test_gui_battle.py:5018 `test_faction_usage_options_render_inline_icons` | v0.8.0 | v0.8.0 | docs(四相琉璃): 同步全卡机制与版本进度 | （无 docstring） |
| `tests/test_gui_battle.py:5041 `test_usage_option_keeps_main_instance_and_live_burst` | v0.5.2 | v0.8.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_battle.py:5063 `test_usage_option_burst_x_uses_replacement_owner_energy` | v0.5.2 | v0.6.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_battle.py:5088 `test_card_widget_text_fallback_applies_art_description_suffix` | v0.5.2 | v0.6.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_battle.py:5096 `test_card_choice_view_text_options_wrap_without_layout_jump` | v0.6.0 | v0.6.0 | fix(对局): 修复调度闪烁与选项布局 | （无 docstring） |
| `tests/test_gui_battle.py:5125 `test_usage_options_show_all_cards_reasons_and_cancel` | v0.5.2 | v0.8.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_battle.py:5158 `test_usage_dialog_minimize_suspends_without_cancelling_selection` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 多择牌最小化不等于取消；恢复后保留已选方式并可继续出牌。 |
| `tests/test_gui_battle.py:5192 `test_actions_remain_available_during_timeline` | v0.3.0 | v0.8.2 | feat(gui): 允许结算记录播放期间继续操作 | （无 docstring） |
| `tests/test_gui_battle.py:5202 `test_shiki_position_animation_reaches_layout_target` | v0.3.0 | v0.3.0 | feat(gui): 添加式神移动与双方用牌动画 | （无 docstring） |
| `tests/test_gui_battle.py:5237 `test_drag_stops_shiki_position_animation` | v0.3.0 | v0.3.0 | fix(gui): 修复视图等比适配与拖拽动画竞态 | （无 docstring） |
| `tests/test_gui_battle.py:5252 `test_drag_defers_following_animation_settlement_until_release` | v0.3.0 | v0.3.0 | fix(对局): 修正拖拽刷新与觉醒素材回退 | （无 docstring） |
| `tests/test_gui_battle.py:5285 `test_card_use_animation_for_both_players_is_nonblocking_and_cleans_up` | v0.3.0 | v0.6.0 | feat(gui): 添加式神移动与双方用牌动画 | （无 docstring） |
| `tests/test_gui_battle.py:5317 `test_card_use_animation_without_cache_uses_hand_layout_anchor` | v0.3.0 | v0.6.0 | feat(gui): 优化手牌半高与密集布局 | （无 docstring） |
| `tests/test_gui_battle.py:5336 `test_enemy_card_use_animation_paints_card_back_before_flip` | v0.3.0 | v0.6.0 | fix(gui): 修复动画重置与暗手牌绘制 | （无 docstring） |
| `tests/test_gui_battle.py:5360 `test_card_use_animation_uses_integer_height_and_keeps_fallback_art` | v0.3.0 | v0.6.0 | fix(gui): 调整对局布局与出牌动画 | （无 docstring） |
| `tests/test_gui_battle.py:5383 `test_hand_animation_draw_moves_deck_to_center_then_hand` | v0.6.0 | v0.8.2 | feat(对局): 重做抽牌与生成入手动画 | （无 docstring） |
| `tests/test_gui_battle.py:5432 `test_hand_animation_resync_does_not_hide_active_item` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 抽牌动画中收到同一原始事件的状态同步，不得隐藏活动图元。 |
| `tests/test_gui_battle.py:5459 `test_deck_animation_retains_invocation_snapshot` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 结附灵咒的手牌公开置库时，中央原牌与入手动画使用同一状态快照。 |
| `tests/test_gui_battle.py:5485 `test_hand_animation_front_uses_invocation_snapshot` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 敌方公开入手与己方爆牌的中央正面同样绘制入手时灵咒快照。 |
| `tests/test_gui_battle.py:5519 `test_hand_animation_generate_uses_center_and_enemy_cardback` | v0.6.0 | v0.8.2 | feat(对局): 重做抽牌与生成入手动画 | （无 docstring） |
| `tests/test_gui_battle.py:5551 `test_hand_animation_public_generate_holds_front_then_returns_to_back` | v0.6.0 | v0.6.0 | feat(对局): 重做抽牌与生成入手动画 | （无 docstring） |
| `tests/test_gui_battle.py:5589 `test_hand_animation_burst_fades_without_joining_hand` | v0.6.0 | v0.6.0 | feat(对局): 重做抽牌与生成入手动画 | （无 docstring） |
| `tests/test_gui_battle.py:5619 `test_deck_animation_private_move_uses_back_without_hold` | v0.6.0 | v0.6.0 | feat(对局): 补充置库动画与公开性标记 | （无 docstring） |
| `tests/test_gui_battle.py:5644 `test_deck_animation_public_generate_holds_front` | v0.6.0 | v0.8.2 | feat(对局): 补充置库动画与公开性标记 | （无 docstring） |
| `tests/test_gui_battle.py:5672 `test_pending_choice_waits_for_prior_combat_visuals` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 般若出击致伤触发占卜：移动与牌手伤害动画完成后才显示弹窗。 |
| `tests/test_gui_battle.py:5698 `test_turn_start_divine_bottom_confirm_closes_and_allows_actions` | v0.6.0 | v0.8.2 | fix(对局): 修正调度交互与牌库动画结算 | （无 docstring） |
| `tests/test_gui_battle.py:5747 `test_nested_draw_animations_keep_center_and_spacing` | v0.6.0 | v0.8.0 | fix(对局): 修正爆能与回合开始动画交互 | （无 docstring） |
| `tests/test_gui_battle.py:5787 `test_hand_animation_hides_existing_item_on_return` | v0.3.0 | v0.6.0 | fix(热坐): 修正跨玩家选择后的动画归属 | （无 docstring） |
| `tests/test_gui_battle.py:5808 `test_hand_animation_multiple_draws_are_fifo_and_leave_single_items` | v0.3.0 | v0.8.0 | feat(对局): 增加抽牌与生成入手动画 | （无 docstring） |
| `tests/test_gui_battle.py:5852 `test_hand_reflow_starts_with_each_draw` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | 每张抽牌开始时，已有手牌立即重排到包含该牌、但不含后续牌的位置。 |
| `tests/test_gui_battle.py:5899 `test_hand_move_animation_defers_next_draw_layout` | v0.6.0 | v0.8.0 | fix(对局): 修复目标选择、占卜与手牌动画 | 第一张仍在移动时抽到第二张：第一张目标不变，第二张稍后才占用手牌位置。 |
| `tests/test_gui_battle.py:5929 `test_hand_animation_reset_and_handoff_leave_no_hidden_items` | v0.3.0 | v0.3.3 | feat(对局): 增加抽牌与生成入手动画 | （无 docstring） |
| `tests/test_gui_battle.py:5954 `test_hand_animation_skips_card_that_already_left` | v0.3.0 | v0.3.0 | feat(对局): 增加抽牌与生成入手动画 | （无 docstring） |
| `tests/test_gui_battle.py:5973 `test_viewer_handoff_and_restart_clear_animations` | v0.3.0 | v0.3.0 | feat(gui): 添加式神移动与双方用牌动画 | （无 docstring） |
| `tests/test_gui_battle.py:6001 `test_private_timeline_entries_follow_current_viewer` | v0.3.0 | v0.3.0 | feat(gui): 本地热坐对战视图——场况/手牌/目标选择/结算播放/战斗记录 | （无 docstring） |
| `tests/test_gui_battle.py:6015 `test_viewer_handoff_freezes_commands_hands_choices_and_timeline` | v0.3.0 | v0.3.1 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:6053 `test_handoff_clears_drag_and_reveals_only_new_viewer_hand` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:6078 `test_scene_visual_review` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_battle.py:6138 `test_cross_player_pending_choice_hands_off_on_entry_and_return` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:6166 `test_handoff_skips_game_over_and_cleans_up_on_restart_and_return` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_battle.py:6191 `test_right_click_opens_public_details_without_actions` | v0.3.0 | v0.6.0 | feat(gui): 统一右键只读详情入口 | （无 docstring） |
| `tests/test_gui_battle.py:6224 `test_battle_controls_keep_hand_padding_and_turn_position` | v0.3.0 | v0.6.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_battle.py:6238 `test_battle_view_uses_extra_width_instead_of_side_letterbox` | v0.3.0 | v0.6.0 | fix(gui): 修正对局交互与描述渲染 | （无 docstring） |
| `tests/test_gui_battle.py:6256 `test_battle_uses_configured_cardbacks_and_word_art_controls` | v0.3.0 | v0.3.1 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_battle.py:6274 `test_hotseat_game_settings_refresh_cardbacks_immediately` | v0.3.0 | v0.8.2 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_battle.py:6331 `test_result_and_turn_banners_use_word_art` | v0.3.0 | v0.3.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_battle.py:6350 `test_timeline_refresh_interval_is_200ms` | v0.3.0 | v0.3.0 | feat(对局): 完善出击动画与启动预热 | （无 docstring） |
| `tests/test_gui_battle.py:6356 `test_visual_events_are_nonblocking_and_not_added_to_text_log` | v0.3.0 | v0.4.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_battle.py:6382 `test_visual_trace_links_timeline_queue_and_finish` | v0.4.0 | v0.4.0 | feat(界面): 增加动画时间线追踪 | （无 docstring） |
| `tests/test_gui_battle.py:6419 `test_luck_visuals_play_sequentially` | v0.3.0 | v0.4.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_battle.py:6440 `test_granular_luck_visuals_play_directly` | v0.3.0 | v0.3.0 | fix(对局): 修正运势重投与动态光环动画时点 | （无 docstring） |
| `tests/test_gui_battle.py:6455 `test_luck_result_visual_only_for_effect_branch` | v0.3.0 | v0.3.0 | fix(对局): 修正运势交互与全卡版本数据 | （无 docstring） |
| `tests/test_gui_battle.py:6469 `test_visuals_on_different_targets_play_in_parallel` | v0.3.0 | v0.3.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_battle.py:6492 `test_heal_visual_uses_signed_number_at_target_center` | v0.3.0 | v0.3.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_battle.py:6505 `test_damage_visual_centers_scaled_ink_and_signed_number` | v0.3.0 | v0.3.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_battle.py:6522 `test_defeat_visual_is_centered_slightly_above_shiki` | v0.3.0 | v0.3.0 | fix(对局): 修正运势交互与全卡版本数据 | （无 docstring） |
| `tests/test_gui_battle.py:6534 `test_immune_response_and_upgrade_visual_layouts` | v0.3.0 | v0.3.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_battle.py:6566 `test_turn_start_visuals_survive_hotseat_handoff` | v0.3.0 | v0.3.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_battle.py:6580 `test_handoff_visual_queue_preserves_old_player_turn_end` | v0.3.0 | v0.8.0 | fix(热坐): 保留交接动画并门控升级阶段 | （无 docstring） |
| `tests/test_gui_battle.py:6613 `test_handoff_old_turn_animation_does_not_preview_enemy_countdown` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | 旧方动画收尾不得用对方回合开始后的倒计时状态刷新小卡。 |
| `tests/test_gui_battle.py:6649 `test_turn_start_enemy_generation_finishes_before_normal_draw` | v0.6.0 | v0.8.0 | fix(对局): 修正调度交互与牌库动画结算 | （无 docstring） |
| `tests/test_gui_battle.py:6697 `test_handoff_old_viewer_builds_and_plays_turn_end_draw` | v0.3.0 | v0.6.0 | fix(热坐): 修正跨玩家选择后的动画归属 | （无 docstring） |
| `tests/test_gui_battle.py:6728 `test_handoff_visual_confirmation_replays_retreat_and_turn_banner` | v0.3.0 | v0.8.0 | fix(热坐): 保留交接动画并门控升级阶段 | （无 docstring） |
| `tests/test_gui_battle.py:6757 `test_handoff_visual_turn_banner_waits_for_old_player_choice` | v0.3.0 | v0.3.0 | fix(热坐): 保留交接动画并门控升级阶段 | （无 docstring） |
| `tests/test_gui_battle.py:6775 `test_handoff_visual_queue_defers_events_during_old_player_choice` | v0.3.0 | v0.8.2 | fix(热坐): 修正跨玩家选择后的动画归属 | （无 docstring） |
| `tests/test_gui_battle.py:6825 `test_handoff_choice_result_skips_handoff_and_shows_result` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 回合交接等待中作答致死：不再进入下一次切换玩家，直接终止并显示胜负。 |
| `tests/test_gui_battle.py:6854 `test_upgrade_visual_busy_locks_inputs_and_focus` | v0.3.0 | v0.8.2 | fix(热坐): 保留交接动画并门控升级阶段 | （无 docstring） |
| `tests/test_gui_battle.py:6877 `test_upgrade_visual_busy_does_not_wait_for_text_log` | v0.3.0 | v0.3.0 | fix(热坐): 保留交接动画并门控升级阶段 | （无 docstring） |
| `tests/test_gui_battle.py:6886 `test_consecutive_upgrade_focus_refreshes_after_visual` | v0.3.0 | v0.3.0 | fix(热坐): 保留交接动画并门控升级阶段 | （无 docstring） |
| `tests/test_gui_battle.py:6911 `test_defeat_word_art_precedes_revive_countdown` | v0.3.0 | v0.3.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_battle.py:6922 `test_animation_groups_only_parallelize_same_effect` | v0.3.0 | v0.8.0 | feat(对局): 统一动画队列并完善调度交互 | （无 docstring） |
| `tests/test_gui_battle.py:6936 `test_movement_damage_defeat_and_return_share_linear_queue` | v0.3.0 | v0.8.0 | feat(对局): 统一动画队列并完善调度交互 | （无 docstring） |
| `tests/test_gui_battle.py:6961 `test_deck_reveal_displays_public_card_at_center` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_gui_battle.py:6984 `test_field_destroyed_item_waits_for_pending_visual` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 幻境归零事件未播放时保留旧图元，避免终态同步提前移除。 |
| `tests/test_gui_battle.py:7018 `test_enemy_field_destroy_is_hidden_until_hotseat_handoff` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 荒的敌方自毁幻境在交接前保持可见，确认后才播放归零和移除。 |
| `tests/test_gui_battle.py:7048 `test_field_art_waits_for_combat_damage_animation` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_gui_battle.py:7091 `test_entity_art_waits_for_damage_animation` | v0.3.0 | v0.8.0 | fix(对局): 修正动画时序与设置预览 | （无 docstring） |
| `tests/test_gui_battle.py:7105 `test_player_health_color_tracks_missing_and_bonus_cap` | v0.3.0 | v0.3.0 | fix(对局): 修正动画时序与设置预览 | （无 docstring） |
| `tests/test_gui_battle.py:7121 `test_assault_and_response_animations_use_viewer_sides_and_order` | v0.3.0 | v0.3.3 | feat(对局): 完善出击动画与启动预热 | （无 docstring） |
| `tests/test_gui_battle.py:7141 `test_awaken_stats_refresh_together_before_card_effect` | v0.3.3 | v0.3.3 | fix(对局): 修复爆能时序与详情动画显示 | （无 docstring） |
| `tests/test_gui_battle.py:7171 `test_combat_card_stats_refresh_between_card_and_move` | v0.3.0 | v0.6.0 | fix(对局): 修正属性刷新与选择窗牌库布局 | 战斗牌力量是本次战斗的临时力量，不用战力小图标；用牌→加成→卡面 |
| `tests/test_gui_battle.py:7205 `test_form_art_refreshes_after_card_use` | v0.3.0 | v0.3.0 | fix(对局): 修正属性刷新与选择窗牌库布局 | （无 docstring） |
| `tests/test_gui_battle.py:7219 `test_snapshot_missing_form_uses_live_form_but_explicit_none_does_not` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | 旧快照缺 form 键时兼容实时形态；显式 None 必须固定为无形态。 |
| `tests/test_gui_battle.py:7252 `test_form_art_waits_for_card_use_and_preserves_pre_form_stat` | v0.3.0 | v0.8.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | 出击动画未完即使用形态时，旧数值帧仍显示原式神，进场帧才换形态。 |
| `tests/test_gui_battle.py:7323 `test_form_attach_refresh_precedes_on_play_effect` | v0.6.0 | v0.6.0 | feat(对局): 修复交互与动画并完善牌库顶出牌 | （无 docstring） |
| `tests/test_gui_battle.py:7341 `test_form_effect_keyword_refresh_uses_later_snapshot` | v0.6.0 | v0.6.0 | fix(对局): 修正调度交互与动画帧顺序 | （无 docstring） |
| `tests/test_gui_battle.py:7365 `test_form_summon_waits_for_retreat_before_appearing` | v0.6.0 | v0.8.0 | fix(对局): 修正爆能与回合开始动画交互 | （无 docstring） |
| `tests/test_gui_battle.py:7410 `test_choice_view_transparent_background_and_compact_layout` | v0.6.0 | v0.8.2 | feat(对局): 完善状态详情与调度交互 | （无 docstring） |
| `tests/test_gui_battle.py:7424 `test_deck_back_layout_and_pixmap_orientation` | v0.3.0 | v0.8.2 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_battle.py:7468 `test_move_visual_uses_event_zone_instead_of_final_state` | v0.3.0 |  | fix(对局): 修正幻境代受并完善并行数值动画 | （无 docstring） |
| `tests/test_gui_battle.py:7488 `test_move_events_preserve_ready_between_repeated_attacks` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 连续攻击的换位不得丢弃中间的准备区回位。 |
| `tests/test_gui_battle.py:7510 `test_faction_change_visual_uses_current_shiki_center` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 派系变更图标在小卡中心按 0.5/1/0.5 秒渐现、保持、渐隐。 |
| `tests/test_gui_battle.py:7532 `test_opening_upgrade_waits_for_opening_sequence` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 开局升级动画必须等 opening 遮罩结束后再播放。 |
| `tests/test_gui_battle.py:7543 `test_combat_damage_defeat_and_return_are_parallel_phases` | v0.3.0 |  | fix(对局): 修正幻境代受并完善并行数值动画 | （无 docstring） |
| `tests/test_gui_battle.py:7572 `test_combat_visual_defeat_snapshot` | v0.3.0 | v0.8.0 | fix(对局): 对齐战斗伤害气绝与回位动画 | （无 docstring） |
| `tests/test_gui_battle.py:7684 `test_revive_zero_render_animation_chain` | v0.3.0 | v0.8.0 | fix(渲染): 同步觉醒圆盘并保护濒死小卡 | 真实回合队列的倒计时归零到复活始终使用 200ms 小卡过渡帧。 |
| `tests/test_gui_battle.py:7733 `test_parallel_heal_has_following_parallel_refresh_phase` | v0.3.0 | v0.6.0 | fix(对局): 修正幻境代受并完善并行数值动画 | （无 docstring） |
| `tests/test_gui_battle.py:7758 `test_parallel_damage_shield_refresh_is_a_preceding_phase` | v0.3.0 | v0.6.0 | fix(对局): 修正幻境代受并完善并行数值动画 | （无 docstring） |
| `tests/test_gui_battle.py:7778 `test_piercing_overflow_damage_and_stat_waves_play_in_parallel` | v0.3.0 | v0.8.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_battle.py:7808 `test_zero_damage_visual_has_centered_signed_zero` | v0.3.0 | v0.3.1 | fix(对局): 合并同源数值刷新并补充零伤害动画 | damage(amount=0) 直接播放为居中的 -0 数字与墨色背景。 |
| `tests/test_gui_battle.py:7824 `test_runtime_enemy_cardback_covers_backs_hands_and_use_animation` | v0.3.0 | v0.8.2 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_battle.py:7853 `test_assault_any_target_offers_other_characters` | v0.4.0 |  | fix(对战): 修正结算动画与卡牌实例回手 | 任意目标出击的 GUI 与引擎同池：排除自身、含双方牌手，敌方帷幕过滤。 |
| `tests/test_gui_battle.py:7873 `test_early_attack_replaces_combat_zone_in_visual_order` | v0.4.0 | v0.5.2 | fix(对战): 修正结算动画与卡牌实例回手 | 回合开始等早期攻击：先播原战斗区退回，再播攻击者进入战斗区。 |
| `tests/test_gui_battle.py:7907 `test_deck_invocation_summary_dialog_for_both_players` | v0.5.2 | v0.6.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |

## tests/test_gui_builder.py（121 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_builder.py:33 `test_fast_contour_matches_upstream_on_real_frames` | v0.8.0 | v0.8.0 | perf(卡图): 加速外轮廓连通域填充 | （无 docstring） |
| `tests/test_gui_builder.py:64 `test_store_round_trip_and_standard_style` | v0.3.0 |  | feat(gui): 卡组构筑视图——列表管理/编辑器每页5卡/卡组码/主题联动 | （无 docstring） |
| `tests/test_gui_builder.py:78 `test_editor_menu_controls_align_to_their_labels` | v0.8.1 |  | fix(界面): 统一环境标签与筛选布局 | 编辑菜单左对齐，规则显示为标准/无限，保存按钮位于最右。 |
| `tests/test_gui_builder.py:101 `test_new_edit_save_rename_delete_flow` | v0.3.0 |  | feat(gui): 卡组构筑视图——列表管理/编辑器每页5卡/卡组码/主题联动 | （无 docstring） |
| `tests/test_gui_builder.py:160 `test_editor_preloads_shikigami_cards_for_page_turns` | v0.6.0 | v0.6.1 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_gui_builder.py:172 `test_replaced_editor_cards_hide_before_deferred_deletion` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui_builder.py:181 `test_deck_code_import_export` | v0.3.0 | v0.6.1 | feat(gui): 卡组构筑视图——列表管理/编辑器每页5卡/卡组码/主题联动 | （无 docstring） |
| `tests/test_gui_builder.py:191 `test_deck_frame_full_actions_and_portraits` | v0.3.0 | v0.3.0 | feat(gui): 优化桌面界面并移除旧网页端 | （无 docstring） |
| `tests/test_gui_builder.py:218 `test_deck_short_name_reserves_second_line` | v0.3.0 | v0.3.5 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:231 `test_editor_remove_and_replace_buttons` | v0.3.5 |  | feat(客户端): 完善阵容编辑与 DIY 内容导入 | （无 docstring） |
| `tests/test_gui_builder.py:248 `test_editor_remove_buttons_use_their_own_shikigami_index` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | （无 docstring） |
| `tests/test_gui_builder.py:266 `test_environment_options_are_unique` | v0.3.0 |  | feat(gui): 优化桌面界面并移除旧网页端 | （无 docstring） |
| `tests/test_gui_builder.py:274 `test_deck_rules_are_independent_of_data_environment` | v0.3.4 | v0.6.1 | feat(客户端): 拆分数据环境与卡组规则 | （无 docstring） |
| `tests/test_gui_builder.py:283 `test_editor_standard_rules_follow_data_environment` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui_builder.py:295 `test_invalid_environment_restores_last_valid_value` | v0.3.0 | v0.6.1 | fix(gui): 修复交互重入与联机状态异常 | （无 docstring） |
| `tests/test_gui_builder.py:309 `test_editor_detail_uses_current_environment_database` | v0.3.0 | v0.8.1 | fix(gui): 修复交互重入与联机状态异常 | （无 docstring） |
| `tests/test_gui_builder.py:328 `test_card_detail_switches_version_in_place` | v0.8.1 | v0.8.1 | feat(版本): 完成 0.8.1 界面与结算修正 | 多版本卡在详情底部左侧切换快照；单版本卡不占位。 |
| `tests/test_gui_builder.py:357 `test_shikigami_dialog_filters_stack_with_descriptions` | v0.8.1 | v0.8.1 | feat(版本): 完成 0.8.1 界面与结算修正 | 构筑选择器与式神录共用包/派系/全名/描述（可正则）叠加筛选。 |
| `tests/test_gui_builder.py:381 `test_shikigami_selection_matches_codex_theme` | v0.3.0 | v0.8.1 | fix(gui): 统一选中样式并精简卡牌详情 | （无 docstring） |
| `tests/test_gui_builder.py:393 `test_cancel_add_restores_shikigami_selection` | v0.3.0 | v0.3.0 | feat(gui): 优化桌面界面并移除旧网页端 | （无 docstring） |
| `tests/test_gui_builder.py:402 `test_editor_loading_feedback_runs_during_card_render` | v0.3.0 | v0.3.0 | feat(gui): 使用原生尺寸合成并纳入卡图配置 | （无 docstring） |
| `tests/test_gui_builder.py:419 `test_open_deck_goes_straight_to_editor` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:430 `test_shikigami_picker_name_column_is_wide` | v0.3.0 | v0.4.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:438 `test_shikigami_picker_lists_builtin_diy_pack` | v0.3.3 | v0.4.0 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_gui_builder.py:451 `test_editor_card_has_no_outer_frame_and_aligned_stepper` | v0.3.0 | v0.3.3 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:468 `test_editor_five_cards_fit_1200px_window_with_aligned_counts` | v0.3.0 | v0.4.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:505 `test_editor_card_batch_checks_art_resources_once` | v0.3.0 |  | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:534 `test_deck_list_five_per_page_and_leave_preserves_page` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | （无 docstring） |
| `tests/test_gui_builder.py:547 `test_deck_list_shares_portrait_config_fingerprint_per_render` |  |  | fix(版本): 优化构筑加载并修正 0.8.3 回归 | 翻页与离开编辑器时，整页头像共享一次配置指纹，不逐头重读整库。 |
| `tests/test_gui_builder.py:570 `test_builder_leave_discard_and_reenter_returns_list` | v0.3.0 |  | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:587 `test_builder_close_event_also_protects_unsaved_changes` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:602 `test_dialog_standard_buttons_are_chinese_and_compact` | v0.3.0 | v0.3.0 | feat(gui): 优化桌面界面并移除旧网页端 | （无 docstring） |
| `tests/test_gui_builder.py:645 `test_rename_dialog_buttons_are_chinese` | v0.3.0 | v0.3.0 | feat(gui): 优化桌面界面并移除旧网页端 | （无 docstring） |
| `tests/test_gui_builder.py:670 `test_entity_pixmap_uses_shikigami_art_config` | v0.3.0 | v0.3.1 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:688 `test_unyielding_entity_overlay_changes_art_and_cache_identity` | v0.3.1 | v0.8.0 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_builder.py:709 `test_shikigami_pixmap_runtime_faction_changes_rendered_badge` | v0.8.0 | v0.8.0 | docs(四相琉璃): 同步全卡机制与版本进度 | 大卡派系标实际消费 card.faction；运行时改派系必须改变最终图像。 |
| `tests/test_gui_builder.py:727 `test_shikigami_card_art_uses_shikigami_config` | v0.3.0 | v0.8.0 | feat(gui): 完善详情机制说明与界面渲染 | （无 docstring） |
| `tests/test_gui_builder.py:743 `test_entity_art_scales_up_to_cover_window` | v0.3.0 | v0.3.0 | feat(gui): 完善详情机制说明与界面渲染 | （无 docstring） |
| `tests/test_gui_builder.py:762 `test_entity_power_zero_does_not_subtract_combat_power` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:780 `test_card_runtime_stat_colors_follow_original_values` | v0.3.0 | v0.8.0 | fix(gui): 修正动态数值颜色基准 | （无 docstring） |
| `tests/test_gui_builder.py:802 `test_entity_stat_colors_follow_base_permanent_reference` | v0.3.0 | v0.3.0 | feat(gui): 完善小卡角标颜色与应用日志 | （无 docstring） |
| `tests/test_gui_builder.py:852 `test_entity_counters_follow_charge_countdown_and_defeat` | v0.3.0 | v0.8.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | 小卡状态组件：仅充能者显示能量（含 0），仅非气绝倒计时者显示普通倒计时； |
| `tests/test_gui_builder.py:911 `test_countdown_and_revive_visuals_refresh_snapshot` | v0.3.0 | v0.3.0 | feat(对局): 补齐倒计时与复活视觉事件 | 三类倒计时/复活事件与 stat 一样以 200ms 快照刷新小卡。 |
| `tests/test_gui_builder.py:936 `test_defeated_entity_uses_base_permanent_stats_and_grayscale_art` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局与卡牌详情显示 | （无 docstring） |
| `tests/test_gui_builder.py:962 `test_entity_pixmap_renders_combat_power_and_shield` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局与卡牌详情显示 | （无 docstring） |
| `tests/test_gui_builder.py:978 `test_entity_negative_health_render` | v0.3.0 | v0.4.1 | fix(渲染): 同步觉醒圆盘并保护濒死小卡 | 动画快照的负数值只钳制显示，不回写事件快照。 |
| `tests/test_gui_builder.py:997 `test_entity_negative_power_render_clamped_to_zero` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | 式神小卡的负力量只钳制渲染值，不回写运行时状态。 |
| `tests/test_gui_builder.py:1016 `test_entity_revive_zero_render` | v0.3.0 | v0.4.1 | fix(渲染): 同步觉醒圆盘并保护濒死小卡 | （无 docstring） |
| `tests/test_gui_builder.py:1031 `test_shikigami_evolve_circle_render` | v0.3.0 | v0.3.0 | fix(渲染): 同步觉醒圆盘并保护濒死小卡 | （无 docstring） |
| `tests/test_gui_builder.py:1068 `test_portrait_library_success_uses_renderer` | v0.3.0 | v0.3.0 | fix(gui): 加固头像资源加载并完善返回清理 | （无 docstring） |
| `tests/test_gui_builder.py:1098 `test_portrait_external_data_resource_limits` | v0.3.0 | v0.3.0 | fix(gui): 加固头像资源加载并完善返回清理 | （无 docstring） |
| `tests/test_gui_builder.py:1172 `test_card_config_requires_matching_id_and_name` | v0.3.0 | v0.6.0 | fix(数据): 校正山兔卡牌身份映射 | （无 docstring） |
| `tests/test_gui_builder.py:1183 `test_card_config_reuses_other_version_artwork` | v0.6.0 | v0.6.0 | feat(对局): 修复交互与动画并完善牌库顶出牌 | （无 docstring） |
| `tests/test_gui_builder.py:1195 `test_luck_form_hand_border_stays_paid` | v0.3.0 | v0.6.0 | fix(数据): 校正山兔卡牌身份映射 | （无 docstring） |
| `tests/test_gui_builder.py:1214 `test_builder_shared_card_art_and_frame_fallback` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:1269 `test_cardart_library_root_and_default_project_portrait` | v0.3.0 | v0.3.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:1281 `test_cardart_pixmap_selects_version_and_falls_back` | v0.3.0 | v0.3.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:1316 `test_cardart_description_removes_paired_braces` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:1323 `test_description_highlights_complete_named_quotes` | v0.3.0 | v0.3.0 | feat(gui): 高亮描述中的具名引号内容 | （无 docstring） |
| `tests/test_gui_builder.py:1344 `test_cardart_native_height_supports_stat_layout` | v0.3.0 | v0.3.1 | feat(gui): 完成式神录并修复对局显示 | （无 docstring） |
| `tests/test_gui_builder.py:1353 `test_cardart_image_only_render_avoids_gui_pixmap` | v0.3.1 | v0.8.0 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_builder.py:1366 `test_cardart_scaled_size_reuses_native_render` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 静态卡图改变显示高度时缩放 native 缓存，不重新执行完整渲染。 |
| `tests/test_gui_builder.py:1390 `test_cardart_unchanged_display_stats_use_static_cache` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 运行时数值等于定义原值时仍是静态卡面，可复用预热缓存。 |
| `tests/test_gui_builder.py:1421 `test_cardart_native_height_and_size_cache` | v0.3.0 | v0.8.0 | feat(gui): 使用原生尺寸合成并纳入卡图配置 | （无 docstring） |
| `tests/test_gui_builder.py:1451 `test_entity_native_height` | v0.3.0 | v0.3.0 | feat(gui): 使用原生尺寸合成并纳入卡图配置 | （无 docstring） |
| `tests/test_gui_builder.py:1473 `test_entity_disk_cache_survives_memory_cache_clear` | v0.3.0 | v0.8.0 | perf(gui): 优化启动缓存并同步卡图资源 | （无 docstring） |
| `tests/test_gui_builder.py:1512 `test_portrait_native_size` | v0.3.0 | v0.3.0 | feat(gui): 使用原生尺寸合成并纳入卡图配置 | （无 docstring） |
| `tests/test_gui_builder.py:1541 `test_cardart_engine_payload_mapping` | v0.3.0 |  | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:1594 `test_cardart_combat_power_color_compares_unconditional_baseline` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 猫爪未增强 +1 为白字，满足条件后的 +3 才显示绿色。 |
| `tests/test_gui_builder.py:1619 `test_shikigami_awaken_payload_has_level_star_and_permanent_stats` | v0.3.0 |  | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:1643 `test_shikigami_base_payload_has_seat_level_and_color` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:1663 `test_cardart_transparent_fallback_never_writes_disk` | v0.3.0 | v0.3.1 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:1679 `test_cardart_fallback_draws_name_with_theme_color` | v0.3.1 | v0.6.1 | fix(项目): 完善缓存管理并清理超前数据 | （无 docstring） |
| `tests/test_gui_builder.py:1691 `test_card_placeholder_name_centers_on_bottom_frame` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | 占位卡名对齐底部牌框的非透明宽度，不对齐含角标的整张卡。 |
| `tests/test_gui_builder.py:1711 `test_placeholder_name_is_artwork_below_components_without_background` | v0.6.1 | v0.8.0 | feat(界面): 完善详情机制、环境规则与资源打包 | 占位卡名属于最底层插画，后绘制的派系等组件不得被其覆盖。 |
| `tests/test_gui_builder.py:1744 `test_static_card_render_writes_verified_png_directly` | v0.8.0 | v0.8.0 | perf(卡图): 静态缓存直接原子写入 PNG | （无 docstring） |
| `tests/test_gui_builder.py:1774 `test_card_widget_passes_level_color_and_requests_native_art` | v0.3.0 | v0.8.0 | fix(gui): 保留原生卡图并同步卡图资源 | （无 docstring） |
| `tests/test_gui_builder.py:1788 `test_card_widget_detail_art_height_override_preserves_default` | v0.3.0 | v0.3.0 | feat(gui): 统一卡牌详情卡图与机制尺寸 | （无 docstring） |
| `tests/test_gui_builder.py:1801 `test_card_art_preserves_source_aspect_ratio` | v0.3.0 | v0.3.0 | feat(gui): 修正卡图比例与操作阶段反馈 | （无 docstring） |
| `tests/test_gui_builder.py:1816 `test_card_widget_resize_scales_from_native_source_without_rerender` | v0.3.0 | v0.3.0 | fix(gui): 保留原生卡图并同步卡图资源 | （无 docstring） |
| `tests/test_gui_builder.py:1831 `test_cardart_combat_amount_uses_static_base` | v0.3.0 | v0.3.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:1850 `test_cardart_frame_variant_enters_payload_and_layout` | v0.3.0 | v0.3.0 | fix(gui): 补齐DIY渲染字段与失败重试 | （无 docstring） |
| `tests/test_gui_builder.py:1884 `test_entity_frame_variant_enters_payload` | v0.3.0 | v0.8.1 | fix(gui): 补齐DIY渲染字段与失败重试 | （无 docstring） |
| `tests/test_gui_builder.py:1921 `test_cardart_runtime_failure_retry_card` | v0.3.0 | v0.6.0 | fix(gui): 补齐DIY渲染字段与失败重试 | （无 docstring） |
| `tests/test_gui_builder.py:1936 `test_cardart_runtime_failure_retry_entity` | v0.3.0 | v0.3.0 | fix(gui): 补齐DIY渲染字段与失败重试 | （无 docstring） |
| `tests/test_gui_builder.py:1951 `test_cardart_layouts_load_once_across_cache_reads` | v0.3.0 | v0.3.0 | perf(gui): 优化启动缓存并同步卡图资源 | （无 docstring） |
| `tests/test_gui_builder.py:1974 `test_cardart_real_library_renders` | v0.3.0 | v0.3.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:1991 `test_cardart_render_pixel_limit` | v0.3.0 | v0.3.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2018 `test_cardart_disk_cache_hit_and_memory_clear` | v0.3.0 | v0.3.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2044 `test_cardart_config_snapshot_reuse_and_invalidation` | v0.3.0 | v0.8.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2075 `test_cardart_library_description_overrides_engine_text_in_cache` | v0.3.0 | v0.3.0 | fix(gui): 修正对局交互与描述渲染 | （无 docstring） |
| `tests/test_gui_builder.py:2087 `test_cardart_display_values_use_memory_not_disk_cache` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:2109 `test_cardart_artwork_and_layout_change_cache_key` | v0.3.0 | v0.5.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2143 `test_cardart_explicit_native_height_reuses_disk_cache` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_gui_builder.py:2158 `test_cardart_semantic_cache_name_replaces_stale_image` | v0.3.1 | v0.5.0 | fix(项目): 完善缓存管理并清理超前数据 | （无 docstring） |
| `tests/test_gui_builder.py:2180 `test_entity_cache_name_omits_balance_version` | v0.3.1 | v0.3.1 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_builder.py:2192 `test_cardart_same_mtime_image_change_does_not_reuse_artwork` | v0.3.0 | v0.4.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2219 `test_cardart_concurrent_render_isolates_thread_libraries` | v0.4.0 | v0.4.0 | perf(卡图): 并行合成批量预热缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2285 `test_cardart_cache_key_ignores_temporary_unpack_paths` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_builder.py:2305 `test_renderer_digests_ignore_root_and_mtime` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_builder.py:2330 `test_cardart_cache_key_ignores_renderer_version` | v0.3.0 | v0.3.0 | perf(gui): 按渲染内容复用卡图缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2347 `test_cardart_card_renderer_resources_change_cache_key` | v0.3.0 | v0.3.0 | perf(gui): 按渲染内容复用卡图缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2362 `test_cardart_source_digest_tracks_render_python_only` | v0.3.0 | v0.3.0 | perf(gui): 按渲染内容复用卡图缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2380 `test_cardart_global_layout_content_changes_cache_key` | v0.3.0 | v0.3.1 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_builder.py:2422 `test_cardart_truncated_disk_png_is_regenerated` | v0.3.0 | v0.3.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2442 `test_entity_source_only_invalidates_entity_cache` | v0.3.0 | v0.3.0 | fix(gui): 完善小卡缓存与气绝出击校验 | （无 docstring） |
| `tests/test_gui_builder.py:2456 `test_renderer_resources_track_bitmap_numbers_and_badges` | v0.3.0 | v0.3.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_builder.py:2470 `test_card_pixmap_passes_burst_to_render_payload` | v0.3.0 | v0.3.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_builder.py:2485 `test_unleveled_entity_art_ignores_all_stat_badges` | v0.3.0 | v0.3.0 | fix(gui): 完善小卡缓存与气绝出击校验 | （无 docstring） |
| `tests/test_gui_builder.py:2508 `test_cardart_renderer_resources_change_cache_key` | v0.3.0 | v0.3.1 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2557 `test_cardart_layout_has_render_resource_budget` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_builder.py:2572 `test_cardart_rejects_unsafe_layout` | v0.3.0 | v0.3.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2599 `test_portrait_snapshot_changes_and_failure_are_not_cached` | v0.3.0 | v0.6.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_builder.py:2657 `test_frozen_onedir_resources_use_meipass_internal_root` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_gui_builder.py:2670 `test_bwpdiy_project_assets_precede_sibling_checkout` | v0.3.0 | v0.5.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_builder.py:2683 `test_bwpdiy_worktree_root_and_environment_priority` | v0.3.0 | v0.3.0 | fix(gui): 完善DIY资源定位与渲染诊断 | （无 docstring） |
| `tests/test_gui_builder.py:2698 `test_cardart_render_failure_log_skips_transparent_placeholder` | v0.3.0 | v0.3.0 | fix(gui): 完善DIY资源定位与渲染诊断 | （无 docstring） |
| `tests/test_gui_builder.py:2714 `test_cardart_render_failure_log_malformed_yaml_has_config_path` | v0.3.0 | v0.8.0 | fix(gui): 完善DIY资源定位与渲染诊断 | （无 docstring） |
| `tests/test_gui_builder.py:2735 `test_cardart_cache_io_failure_log_has_direction_and_context` | v0.3.0 | v0.8.0 | fix(gui): 完善缓存诊断与空图重试 | （无 docstring） |
| `tests/test_gui_builder.py:2821 `test_cardart_null_pixmap_retry_with_same_cache_arguments` | v0.3.0 | v0.3.0 | fix(gui): 完善缓存诊断与空图重试 | （无 docstring） |
| `tests/test_gui_builder.py:2844 `test_card_widget_right_click_has_independent_detail_signal` | v0.3.0 | v0.3.0 | feat(gui): 统一右键只读详情入口 | （无 docstring） |

## tests/test_gui_codex.py（22 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_codex.py:55 `test_codex_defers_first_art_until_first_show` | v0.8.0 | v0.8.0 | perf(启动): 复用数据库并延后式神录首图 | （无 docstring） |
| `tests/test_gui_codex.py:66 `test_overview_filters_and_shikigami_home` | v0.3.0 | v0.8.1 | feat(gui): 完成式神录并修复对局显示 | （无 docstring） |
| `tests/test_gui_codex.py:90 `test_codex_filters_stack_and_description_includes_derived_mechanics` | v0.8.1 | v0.8.1 | feat(版本): 完成 0.8.1 界面与结算修正 | 环境/包/派系/全名/描述取交集；机制文本命中后总览仍只显示式神。 |
| `tests/test_gui_codex.py:117 `test_codex_environment_moves_with_home_and_filters_release_date` | v0.8.1 |  | feat(版本): 完成 0.8.1 界面与结算修正 | （无 docstring） |
| `tests/test_gui_codex.py:145 `test_codex_home_environment_limits_to_shikigami_balance_dates` |  |  | fix(版本): 优化构筑加载并修正 0.8.3 回归 | 详情默认仅列该式神实际版本日期；勾选后恢复全部平衡性环境。 |
| `tests/test_gui_codex.py:162 `test_codex_home_environment_matches_overview_geometry` | v0.8.1 |  | fix(界面): 统一环境标签与筛选布局 | 详情页的数据环境控件不拉伸，水平位置与宽度同总览一致。 |
| `tests/test_gui_codex.py:175 `test_description_filter_excludes_unreleased_cards` | v0.8.1 | v0.8.1 | feat(版本): 完成 0.8.1 界面与结算修正 | 未加入卡牌不进入最新或历史环境的描述筛选语料。 |
| `tests/test_gui_codex.py:184 `test_codex_loading_covers_only_card_area` | v0.3.0 | v0.8.1 | perf(gui): 优化卡图增量加载与对局交互 | （无 docstring） |
| `tests/test_gui_codex.py:198 `test_replaced_codex_cards_hide_before_deferred_deletion` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui_codex.py:210 `test_environment_dates_include_all_snapshots_in_order` | v0.3.0 | v0.6.1 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_codex.py:221 `test_environment_change_reloads_shikigami_and_cards` | v0.3.0 | v0.3.0 | feat(gui): 完成式神录并修复对局显示 | （无 docstring） |
| `tests/test_gui_codex.py:236 `test_five_card_pages_detail_and_loading` | v0.3.0 | v0.8.0 | feat(gui): 完成式神录并修复对局显示 | （无 docstring） |
| `tests/test_gui_codex.py:294 `test_codex_card_height_is_shared_across_pages` | v0.8.0 | v0.8.0 | feat(吉运缘结): 完善卡图与觉醒及牌库顶结算 | 同一式神的主要卡牌与独占后续页的衍生卡牌保持相同显示高度。 |
| `tests/test_gui_codex.py:321 `test_codex_cards_share_height_and_frame_axis_spacing` | v0.5.2 | v0.8.0 | feat(式神录): 优化卡图排列并更新0.5.1版本信息 | （无 docstring） |
| `tests/test_gui_codex.py:363 `test_card_frame_axis_spans_transparent_center` | v0.6.0 | v0.6.0 | fix(式神录): 修正透明卡图的中线与排版 | （无 docstring） |
| `tests/test_gui_codex.py:385 `test_derived_card_pages_and_group_navigation` | v0.5.2 | v0.6.0 | feat(式神录): 增加衍生内容分页与区域跳转 | （无 docstring） |
| `tests/test_gui_codex.py:433 `test_card_page_placeholders_do_not_cover_returning_page` | v0.5.2 | v0.5.2 | feat(式神录): 增加衍生内容分页与区域跳转 | （无 docstring） |
| `tests/test_gui_codex.py:457 `test_theme_and_empty_filter` | v0.3.0 | v0.5.2 | feat(gui): 完成式神录并修复对局显示 | （无 docstring） |
| `tests/test_gui_codex.py:470 `test_mainwindow_applies_codex_selection_theme` | v0.3.0 | v0.4.0 | fix(gui): 修复交互重入与联机状态异常 | （无 docstring） |
| `tests/test_gui_codex.py:481 `test_codex_leave_and_reenter_resets_browsing_state` | v0.4.0 | v0.4.0 | fix(界面): 修正构建清理与浏览状态重置 | （无 docstring） |
| `tests/test_gui_codex.py:506 `test_raw_unreleased_reinforce_cards_are_hidden` | v0.3.1 | v0.4.0 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_codex.py:516 `test_first_diy_mouse_click_keeps_selection` | v0.3.4 | v0.4.0 | feat(客户端): 拆分数据环境与卡组规则 | （无 docstring） |

## tests/test_gui_deck_info.py（6 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_deck_info.py:31 `test_deck_info_dialog_shows_positions_card_art_backs_and_invocations` | v0.6.0 | v0.6.0 | feat(占卜): 增加牌库知识与详情弹窗 | （无 docstring） |
| `tests/test_gui_deck_info.py:59 `test_deck_info_dialog_shows_single_unknown_position_without_range` | v0.6.0 | v0.6.0 | feat(占卜): 增加牌库知识与详情弹窗 | （无 docstring） |
| `tests/test_gui_deck_info.py:65 `test_deck_info_status_badges_and_card_click` | v0.6.0 | v0.6.0 | feat(对局): 完善状态详情与调度交互 | 状态标交给 BWPDIY 原生合成；已知卡可点击，未知卡不产生详情。 |
| `tests/test_gui_deck_info.py:100 `test_card_detail_current_status_column_is_conditional` | v0.6.0 | v0.6.0 | feat(对局): 完善状态详情与调度交互 | 单卡详情的当前状态列位于卡图与原机制列之间，无状态时不留空列。 |
| `tests/test_gui_deck_info.py:119 `test_hotseat_deck_dialog_uses_real_groups_and_shared_implementation` | v0.6.0 | v0.6.0 | feat(占卜): 增加牌库知识与详情弹窗 | （无 docstring） |
| `tests/test_gui_deck_info.py:154 `test_online_deck_dialog_uses_server_groups_instead_of_sanitized_cards` | v0.6.0 | v0.6.0 | feat(占卜): 增加牌库知识与详情弹窗 | （无 docstring） |

## tests/test_gui_divination.py（11 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_divination.py:28 `test_divine_answer_sends_zone_and_uses_pending_preview` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_gui_divination.py:79 `test_hotseat_divine_dialog_confirm_preserves_order_and_allows_actions` | v0.6.0 |  | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_gui_divination.py:114 `test_hotseat_divine_minimize_restores_same_arrangement` | v0.8.2 |  | fix(版本): 完成 0.8.2 对局交互与日志修正 | 占卜最小化不确认；恢复后保留上下区排列并继续完成。 |
| `tests/test_gui_divination.py:169 `test_hotseat_divine_confirm_closes_during_handoff_animation` | v0.6.0 |  | fix(对局): 修复目标选择、占卜与手牌动画 | 热坐交接等待中完成占卜：即使后续动画未播完，也必须关闭已禁用的旧弹窗。 |
| `tests/test_gui_divination.py:198 `test_online_divine_mirrors_without_blocking_then_confirms_once` | v0.6.0 | v0.6.0 | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_gui_divination.py:237 `test_divine_dialog_drag_and_bottom_submission_order` | v0.6.0 | v0.6.0 | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_gui_divination.py:297 `test_divine_dialog_empty_zone_line_center_and_bottom_card_redrag` | v0.6.0 | v0.6.0 | feat(对局): 修复交互与动画并完善牌库顶出牌 | （无 docstring） |
| `tests/test_gui_divination.py:327 `test_divine_dialog_bottom_card_mouse_redrag` | v0.6.0 | v0.6.0 | fix(对局): 修正爆能与回合开始动画交互 | （无 docstring） |
| `tests/test_gui_divination.py:358 `test_divine_dialog_cancel_during_drag_releases_mouse` | v0.6.0 | v0.6.0 | fix(对局): 统一选择状态并完善占卜拖拽 | （无 docstring） |
| `tests/test_gui_divination.py:379 `test_pan_scroll_area_uses_blank_drag_instead_of_horizontal_bar` | v0.6.0 | v0.6.0 | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_gui_divination.py:409 `test_pan_scroll_area_transparent_art_and_padding_are_draggable` | v0.6.0 | v0.6.0 | fix(对局): 修复目标选择、占卜与手牌动画 | 卡图透明像素及上下留白都属于平移热区，只有非透明卡面保留原交互。 |

## tests/test_gui_mechanisms.py（26 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_mechanisms.py:27 `test_shikigami_form_detail_uses_current_faction_text` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 轮回之面在派系变化后显示对应派系的完整形态文本。 |
| `tests/test_gui_mechanisms.py:49 `test_other_form_detail_does_not_use_mask_faction_text` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 其他形态不得被面灵气的派系文本误覆写。 |
| `tests/test_gui_mechanisms.py:69 `test_card_detail_renders_keyword_mechanisms` | v0.3.0 |  | feat(gui): 完善详情机制说明与界面渲染 | （无 docstring） |
| `tests/test_gui_mechanisms.py:83 `test_card_detail_renders_quoted_references_in_source_order` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui_mechanisms.py:105 `test_card_references_expand_only_token_families_without_recursion` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui_mechanisms.py:119 `test_shikigami_mechanisms_include_main_and_form_quoted_invocations` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui_mechanisms.py:140 `test_card_mechanisms_use_yaml_text_and_first_occurrence_order` | v0.3.0 | v0.6.1 | feat(gui): 完善机制说明与多择用牌交互 | （无 docstring） |
| `tests/test_gui_mechanisms.py:168 `test_card_detail_uses_native_art_and_aligned_scrollable_mechanisms` | v0.3.0 | v0.5.2 | feat(gui): 统一卡牌详情卡图与机制尺寸 | （无 docstring） |
| `tests/test_gui_mechanisms.py:211 `test_card_detail_without_mechanisms_has_no_forced_blank_space` | v0.5.2 | v0.6.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_mechanisms.py:226 `test_shikigami_detail_separates_current_keywords_from_embedded_mechanisms` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_gui_mechanisms.py:247 `test_shikigami_mechanism_columns_stay_top_aligned_and_scroll` | v0.3.3 | v0.6.0 | fix(对局): 修复爆能时序与详情动画显示 | （无 docstring） |
| `tests/test_gui_mechanisms.py:272 `test_shiki_detail_counter_suffixes` | v0.3.0 | v0.4.0 | fix(项目): 同步资源并完善安全与交互 | （无 docstring） |
| `tests/test_gui_mechanisms.py:296 `test_shiki_detail_counter_suffix_passed_to_base_and_awakened_art` | v0.3.0 | v0.4.0 | fix(项目): 同步资源并完善安全与交互 | （无 docstring） |
| `tests/test_gui_mechanisms.py:326 `test_shikigami_counter_suffix_enters_payload_and_cache_key` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | （无 docstring） |
| `tests/test_gui_mechanisms.py:349 `test_render_failure_log_dedup_clear_and_context` | v0.3.0 | v0.3.0 | fix(gui): 完善DIY资源定位与渲染诊断 | （无 docstring） |
| `tests/test_gui_mechanisms.py:380 `test_render_failure_log_dedup_is_bounded` | v0.3.0 | v0.3.0 | fix(gui): 完善DIY资源定位与渲染诊断 | （无 docstring） |
| `tests/test_gui_mechanisms.py:397 `test_mechanisms_render_failure_log_returns_none` | v0.3.0 | v0.3.0 | fix(gui): 完善DIY资源定位与渲染诊断 | （无 docstring） |
| `tests/test_gui_mechanisms.py:416 `test_mechanisms_badge_enters_render_and_lru` | v0.3.0 | v0.4.0 | fix(gui): 补齐DIY渲染字段与失败重试 | （无 docstring） |
| `tests/test_gui_mechanisms.py:441 `test_shikigami_detail_form_uses_main_art_height` | v0.4.0 | v0.4.0 | fix(对战): 修正结算动画与卡牌实例回手 | （无 docstring） |
| `tests/test_gui_mechanisms.py:454 `test_player_detail_lists_permanent_card_aura` | v0.4.0 | v0.4.0 | fix(对战): 修正结算动画与卡牌实例回手 | （无 docstring） |
| `tests/test_gui_mechanisms.py:467 `test_form_detail_shows_dynamic_combat_aura` | v0.4.0 | v0.4.0 | fix(对战): 修正结算动画与卡牌实例回手 | （无 docstring） |
| `tests/test_gui_mechanisms.py:479 `test_shikigami_detail_compact_layout_and_full_columns` | v0.4.0 | v0.4.0 | fix(对战): 修正结算动画与卡牌实例回手 | 主卡/形态同尺寸；长机制栏不被滚动条裁切；弹窗不强制留出底部空白。 |
| `tests/test_gui_mechanisms.py:510 `test_shikigami_detail_groups_stat_changes_by_source` | v0.4.0 | v0.8.0 | fix(对战): 修正结算动画与卡牌实例回手 | 普通力量/生命增减在状态栏按来源合并显示，包含原文和永久/临时口径。 |
| `tests/test_gui_mechanisms.py:528 `test_card_text_embeds_faction_icons` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_gui_mechanisms.py:534 `test_pack06_mechanism_text_uses_raw_definitions` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_gui_mechanisms.py:552 `test_mechanism_text_uses_library_definitions` | v0.5.2 | v0.8.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 机制说明优先读取 library 配置，而非客户端内置兜底文本。 |

## tests/test_gui_notices.py（2 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_notices.py:25 `test_settings_operation_help_button` | v0.3.1 | v0.3.1 | feat(界面): 添加操作说明与版本首启更新提示 | （无 docstring） |
| `tests/test_gui_notices.py:39 `test_release_notes_show_only_for_first_launch_of_new_version` | v0.3.1 |  | feat(界面): 添加操作说明与版本首启更新提示 | （无 docstring） |

## tests/test_gui_online.py（75 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_online.py:98 `test_net_bridge_forwards_messages_and_sends_without_wait` | v0.3.0 | v0.3.0 | feat(gui): 联机模式——连接预检/大厅房间/NetBridge/断线重连 | （无 docstring） |
| `tests/test_gui_online.py:116 `test_connection_runs_in_background_and_enters_lobby` | v0.3.0 | v0.3.1 | fix(gui): 修复交互重入与联机状态异常 | （无 docstring） |
| `tests/test_gui_online.py:155 `test_lobby_buttons_are_compact` | v0.3.0 | v0.3.1 | fix(联机): 修复大厅断连与界面导航 | （无 docstring） |
| `tests/test_gui_online.py:165 `test_room_leave_and_navigation_preserve_connection_hierarchy` | v0.3.0 | v0.3.0 | fix(联机): 修复大厅断连与界面导航 | （无 docstring） |
| `tests/test_gui_online.py:190 `test_joined_owner_can_leave_before_opponent_arrives` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_online.py:200 `test_leave_clears_token_so_fresh_join_sends_new_identity` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_online.py:217 `test_environment_edit_tracks_mode_and_room_membership` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_online.py:247 `test_free_room_requires_explicit_environment_but_standard_does_not` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_online.py:263 `test_lobby_messages_render_ready_environment_and_notices` | v0.3.0 | v0.3.0 | feat(gui): 联机模式——连接预检/大厅房间/NetBridge/断线重连 | （无 docstring） |
| `tests/test_gui_online.py:285 `test_online_token_is_copyable_and_read_only` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_online.py:292 `test_online_battle_notice_is_visible_until_message_is_cleared` | v0.3.0 | v0.3.1 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_online.py:302 `test_online_own_hand_label_and_deck_label_use_shared_layout` | v0.3.1 | v0.3.1 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_online.py:315 `test_online_battle_state_push_and_command_send` | v0.3.0 | v0.5.0 | feat(gui): 联机模式——连接预检/大厅房间/NetBridge/断线重连 | （无 docstring） |
| `tests/test_gui_online.py:367 `test_online_phase_countdown_preserves_two_lines` | v0.3.0 | v0.3.0 | feat(gui): 完善阶段信息与迅捷操作框 | （无 docstring） |
| `tests/test_gui_online.py:386 `test_online_actions_remain_available_during_timeline` | v0.3.0 | v0.3.0 | feat(gui): 允许结算记录播放期间继续操作 | （无 docstring） |
| `tests/test_gui_online.py:398 `test_online_card_use_animation_for_both_players_is_nonblocking_and_cleans_up` | v0.3.0 | v0.3.0 | feat(gui): 添加式神移动与双方用牌动画 | （无 docstring） |
| `tests/test_gui_online.py:443 `test_online_reset_session_clears_animations_and_reconnect_history` | v0.3.0 | v0.3.0 | fix(gui): 修复动画重置与暗手牌绘制 | （无 docstring） |
| `tests/test_gui_online.py:486 `test_online_second_start_resize_before_state` | v0.3.0 | v0.3.0 | fix(对局): 修正空状态布局与失败渲染重试 | （无 docstring） |
| `tests/test_gui_online.py:503 `test_online_state_push_clears_pending_usage` | v0.3.0 | v0.5.2 | fix(gui): 清理联机多择状态并补全光效边界 | （无 docstring） |
| `tests/test_gui_online.py:528 `test_online_usage_options_consume_server_hand_info` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_online.py:558 `test_online_missing_usage_never_falls_back_to_local_rules` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_gui_online.py:575 `test_online_state_push_only_loads_initial_or_reconnect_state` | v0.3.0 | v0.5.2 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_online.py:597 `test_online_reset_session_clears_pending_usage_before_reconnect` | v0.3.0 | v0.5.2 | fix(gui): 清理联机多择状态并补全光效边界 | （无 docstring） |
| `tests/test_gui_online.py:623 `test_online_enemy_turn_blocks_all_active_inputs` | v0.3.0 | v0.3.0 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_online.py:648 `test_online_sanitized_enemy_hand_keeps_distinct_private_slots` | v0.3.0 | v0.3.0 | feat(gui): 重建对局场景与拖拽交互 | （无 docstring） |
| `tests/test_gui_online.py:684 `test_reconnect_restores_pending_choice` | v0.3.0 | v0.3.0 | feat(gui): 联机模式——连接预检/大厅房间/NetBridge/断线重连 | （无 docstring） |
| `tests/test_gui_online.py:701 `test_online_choice_immediate_feedback_sends_once_waits_and_reconnects` | v0.3.0 | v0.8.2 | fix(交互): 修正调度回顾与选择弹窗布局反馈 | （无 docstring） |
| `tests/test_gui_online.py:758 `test_online_suspended_choice_reset_clears_restore_entry` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 联机会话重置不得让上一局的挂起弹窗或恢复按钮泄漏到新局。 |
| `tests/test_gui_online.py:788 `test_online_suspended_choice_rebinds_same_pending_state` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 相同 pending 推送复用挂起弹窗时也更新游戏上下文，恢复后可作答。 |
| `tests/test_gui_online.py:816 `test_online_pending_resolution_while_suspended_refreshes_inputs` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 挂起中收到 pending 消失的新 state 后，场景与回合按钮必须立即解锁。 |
| `tests/test_gui_online.py:843 `test_online_suspended_mulligan_blocks_public_commands` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 初始调度挂起后，公开 ready/mulligan 方法也不得发送指令。 |
| `tests/test_gui_online.py:861 `test_online_suspended_usage_blocks_end_turn` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 多择使用方式挂起后，联机结束回合不得绕过界面输入锁。 |
| `tests/test_gui_online.py:905 `test_online_choice_session_boundary_reset_cancels_answer` | v0.3.0 | v0.3.0 | fix(交互): 防止延迟作答越过会话边界 | （无 docstring） |
| `tests/test_gui_online.py:925 `test_online_choice_session_boundary_game_over_does_not_reopen` | v0.3.0 | v0.3.0 | fix(交互): 防止延迟作答越过会话边界 | （无 docstring） |
| `tests/test_gui_online.py:936 `test_online_choice_session_boundary_equal_new_state_is_not_answered` | v0.3.0 | v0.3.0 | fix(交互): 防止延迟作答越过会话边界 | （无 docstring） |
| `tests/test_gui_online.py:956 `test_online_choice_session_boundary_destroy_cancels_answer` | v0.3.0 | v0.3.0 | fix(交互): 防止延迟作答越过会话边界 | （无 docstring） |
| `tests/test_gui_online.py:974 `test_online_choice_dialog_receive_error_restores_retry` | v0.3.0 | v0.3.0 | fix(gui): 修复联机选择窗恢复 | （无 docstring） |
| `tests/test_gui_online.py:1005 `test_online_failed_send_does_not_lock_inputs` | v0.3.0 | v0.3.0 | fix(gui): 修复交互重入与联机状态异常 | （无 docstring） |
| `tests/test_gui_online.py:1017 `test_online_nested_state_push_keeps_latest_scene` | v0.3.0 | v0.3.0 | fix(gui): 修复交互重入与联机状态异常 | （无 docstring） |
| `tests/test_gui_online.py:1033 `test_online_page_show_restarts_clock_and_environment_updates_scene` | v0.3.0 | v0.3.0 | fix(gui): 修复交互重入与联机状态异常 | （无 docstring） |
| `tests/test_gui_online.py:1044 `test_hidden_online_state_queues_without_restarting_timers` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_online.py:1071 `test_main_window_online_page_and_theme` | v0.3.0 | v0.3.0 | feat(gui): 联机模式——连接预检/大厅房间/NetBridge/断线重连 | （无 docstring） |
| `tests/test_gui_online.py:1133 `test_disconnected_join_reopens_socket_and_sends_token` | v0.3.0 | v0.4.1 | feat(gui): 联机模式——连接预检/大厅房间/NetBridge/断线重连 | （无 docstring） |
| `tests/test_gui_online.py:1153 `test_online_message_game_over_is_read_only_and_resettable` | v0.3.0 | v0.3.0 | fix(gui): 封锁联机消息终局操作 | （无 docstring） |
| `tests/test_gui_online.py:1197 `test_online_winner_state_blocks_direct_commands` | v0.3.0 | v0.3.0 | fix(gui): 封锁联机消息终局操作 | （无 docstring） |
| `tests/test_gui_online.py:1214 `test_online_game_over_clears_targeting_and_restores_details` | v0.3.0 | v0.3.0 | fix(gui): 清理联机终局交互状态 | （无 docstring） |
| `tests/test_gui_online.py:1255 `test_online_game_over_clears_usage_and_pending_choice` | v0.3.0 | v0.8.2 | fix(gui): 清理联机终局交互状态 | （无 docstring） |
| `tests/test_gui_online.py:1300 `test_online_result_waits_only_for_lethal_player_damage` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | （无 docstring） |
| `tests/test_gui_online.py:1340 `test_online_result_waits_visual_busy_winner_none_immediate` | v0.3.0 | v0.3.0 | fix(规则): 修正怪力不屈并延后胜负动画 | （无 docstring） |
| `tests/test_gui_online.py:1355 `test_game_over_is_immediate_during_timeline_playback` | v0.3.0 | v0.3.0 | fix(gui): 终局立即提示并保留只读详情 | （无 docstring） |
| `tests/test_gui_online.py:1381 `test_online_timeline_not_duplicated_in_application_log` | v0.3.0 | v0.3.0 | test(GUI): 重命名时间线去重用例 | （无 docstring） |
| `tests/test_gui_online.py:1397 `test_online_writes_only_server_trace` | v0.3.0 | v0.3.0 | feat(gui): 接收联机对战追踪并完善日志文档 | （无 docstring） |
| `tests/test_gui_online.py:1407 `test_online_state_message_forwards_server_trace` | v0.3.0 | v0.3.0 | test(gui): 补充联机追踪转发覆盖并修正文档 | （无 docstring） |
| `tests/test_gui_online.py:1424 `test_online_card_detail_uses_payload_runtime_without_recalculation` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_online.py:1449 `test_online_missing_hand_info_never_falls_back_to_local_calculation` | v0.3.0 | v0.3.0 | feat(gui): 优化对局布局、交接隐私与运行时详情 | （无 docstring） |
| `tests/test_gui_online.py:1475 `test_online_scene_card_art_uses_payload_render` | v0.3.0 | v0.5.2 | feat(gui): 完善对局交互与 DIY 小卡渲染 | （无 docstring） |
| `tests/test_gui_online.py:1500 `test_online_hand_art_keeps_payload_runtime_separate` | v0.3.0 | v0.3.0 | feat(gui): 接入本地卡图配置与内容寻址缓存 | （无 docstring） |
| `tests/test_gui_online.py:1544 `test_online_connection_refreshes_name_from_settings` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_online.py:1563 `test_online_hello_reports_cached_client_ip_without_route_probe` | v0.3.0 | v0.3.3 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_online.py:1590 `test_online_connection_caches_client_ip_in_background` | v0.3.0 | v0.3.3 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_online.py:1610 `test_online_state_applies_and_resets_opponent_cardback` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_online.py:1631 `test_online_direct_join_refreshes_new_identity_but_reconnect_preserves_it` | v0.3.0 | v0.4.1 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_online.py:1670 `test_repeated_join_during_connect_preserves_pending_and_auto_joins` | v0.3.0 | v0.3.3 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_online.py:1701 `test_pending_join_cleared_by_navigation_and_explicit_new_connection` | v0.3.0 | v0.3.3 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_online.py:1722 `test_pending_join_cleared_by_failure_and_cancelled_connection` | v0.3.0 | v0.3.3 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_online.py:1754 `test_online_diy_option_defaults_off_and_scopes_create_join` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_gui_online.py:1773 `test_online_diy_sync_upload_download_and_done_on_gui_thread` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_gui_online.py:1806 `test_online_diy_sync_failure_returns_to_lobby_with_reason` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_gui_online.py:1818 `test_online_reconnect_uses_room_snapshot_hash_without_sync_done` | v0.3.3 | v0.3.3 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_gui_online.py:1837 `test_connected_lobby_hides_room_controls_until_joined` | v0.3.3 | v0.3.3 | feat(客户端): 完善 DIY 配置与联机自动重连 | （无 docstring） |
| `tests/test_gui_online.py:1856 `test_main_window_online_back_disconnects_before_returning_to_menu` | v0.3.3 | v0.3.3 | feat(客户端): 完善 DIY 配置与联机自动重连 | （无 docstring） |
| `tests/test_gui_online.py:1878 `test_online_diy_toggle_reloads_matching_decks` | v0.3.3 | v0.3.4 | feat(客户端): 完善 DIY 配置与联机自动重连 | （无 docstring） |
| `tests/test_gui_online.py:1903 `test_online_free_rules_include_nonstandard_diy_deck` | v0.3.4 | v0.3.4 | feat(客户端): 拆分数据环境与卡组规则 | （无 docstring） |
| `tests/test_gui_online.py:1923 `test_online_disconnect_auto_reconnects_with_public_ip_and_start_code` | v0.3.3 | v0.4.1 | feat(客户端): 完善 DIY 配置与联机自动重连 | （无 docstring） |
| `tests/test_gui_online.py:1944 `test_online_lobby_disconnect_auto_reconnects_with_token_and_machine_id` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | （无 docstring） |

## tests/test_gui_opening.py（7 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_opening.py:31 `test_opening_preview_uses_shuffled_state_order` | v0.3.1 | v0.3.1 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_opening.py:49 `test_opening_order_uses_actual_first_player_and_viewer` | v0.3.1 | v0.3.1 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_opening.py:68 `test_opening_sequence_uses_timed_fade_and_hold_stages` | v0.3.1 | v0.3.1 | fix(界面): 完善开局节奏并裁剪对局越界图元 | （无 docstring） |
| `tests/test_gui_opening.py:103 `test_opening_going_cards_scale_to_70_percent` | v0.3.1 | v0.3.1 | feat(界面): 调整开局动画时长与先后手尺寸 | （无 docstring） |
| `tests/test_gui_opening.py:120 `test_opening_preview_and_badge_assets_are_not_rescaled` | v0.3.1 | v0.3.1 | feat(界面): 调整开局动画时长与先后手尺寸 | （无 docstring） |
| `tests/test_gui_opening.py:135 `test_battle_view_clips_items_to_scene_rect` | v0.3.1 | v0.8.0 | fix(界面): 完善开局节奏并裁剪对局越界图元 | （无 docstring） |
| `tests/test_gui_opening.py:153 `test_battle_preview_glow_has_transparent_margin` | v0.8.0 | v0.8.0 | fix(界面): 修复开局素材、调度与幻境显示 | （无 docstring） |

## tests/test_gui_prewarm.py（46 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_gui_prewarm.py:21 `test_main_window_uses_application_icon` | v0.3.0 | v0.3.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_gui_prewarm.py:37 `test_cardart_cache_injection_and_default_home` | v0.8.0 | v0.8.0 | perf(测试): 提高并发并加固缓存隔离 | （无 docstring） |
| `tests/test_gui_prewarm.py:51 `test_main_window_loads_official_database_once` | v0.8.0 | v0.8.0 | perf(启动): 复用数据库并延后式神录首图 | （无 docstring） |
| `tests/test_gui_prewarm.py:85 `test_cancel_active_prewarm_terminates_without_waiting` | v0.8.0 | v0.8.0 | perf(预热): 使用可取消的 spawn 进程池 | （无 docstring） |
| `tests/test_gui_prewarm.py:105 `test_prewarm_spawn_workers_write_real_pngs` | v0.8.0 | v0.8.0 | perf(预热): 使用可取消的 spawn 进程池 | （无 docstring） |
| `tests/test_gui_prewarm.py:126 `test_process_pool_failure_falls_back_to_threads` | v0.8.0 | v0.8.0 | perf(预热): 使用可取消的 spawn 进程池 | （无 docstring） |
| `tests/test_gui_prewarm.py:179 `test_explicit_cancel_stops_pool_without_fallback_or_manifest` | v0.8.0 | v0.8.0 | perf(预热): 使用可取消的 spawn 进程池 | （无 docstring） |
| `tests/test_gui_prewarm.py:232 `test_cancel_stops_single_worker_before_next_item` | v0.8.0 | v0.8.0 | perf(预热): 使用可取消的 spawn 进程池 | （无 docstring） |
| `tests/test_gui_prewarm.py:257 `test_cancel_stops_thread_fallback_before_next_item` | v0.8.0 | v0.8.0 | perf(预热): 使用可取消的 spawn 进程池 | （无 docstring） |
| `tests/test_gui_prewarm.py:307 `test_prewarm_writes_manifest_and_tracks_changes` | v0.3.0 | v0.8.0 | feat(gui): 加入启动预热与缓存设置 | （无 docstring） |
| `tests/test_gui_prewarm.py:359 `test_prewarm_stats_record_unchanged_manifest_skip` | v0.3.0 | v0.6.0 | docs(gui): 完善DIY预热统计与集成口径 | （无 docstring） |
| `tests/test_gui_prewarm.py:380 `test_prewarm_reuses_manifest_and_pngs_across_unpack_roots` | v0.3.0 | v0.8.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_gui_prewarm.py:436 `test_prewarm_manifest_replace_failure_preserves_old_and_cleans_temp` | v0.3.0 | v0.6.0 | fix(项目): 同步资源并完善安全与交互 | 重建与跳过渲染两分支：replace 失败保留旧 manifest，且不残留临时文件。 |
| `tests/test_gui_prewarm.py:474 `test_prewarm_version_bump_does_not_invalidate_manifest` | v0.3.0 | v0.6.0 | perf(gui): 按渲染内容复用卡图缓存 | （无 docstring） |
| `tests/test_gui_prewarm.py:496 `test_prewarm_failure_summary_is_not_a_success_manifest` | v0.3.0 | v0.8.0 | docs(gui): 完善DIY预热统计与集成口径 | （无 docstring） |
| `tests/test_gui_prewarm.py:535 `test_prewarm_retries_failed_real_cache_entries` | v0.3.0 | v0.8.0 | fix(gui): 避免缓存卡图渲染失败 | （无 docstring） |
| `tests/test_gui_prewarm.py:558 `test_prewarm_forwards_explicit_paths` | v0.3.0 | v0.6.0 | fix(gui): 记录卡图预热真实结果 | （无 docstring） |
| `tests/test_gui_prewarm.py:574 `test_prewarm_iter_yields_progress_and_returns_entries` | v0.3.0 | v0.6.0 | fix(gui): 记录卡图预热真实结果 | （无 docstring） |
| `tests/test_gui_prewarm.py:601 `test_prewarm_skips_unconfigured_placeholders` | v0.3.0 | v0.3.0 | feat(对局): 完善出击动画与启动预热 | （无 docstring） |
| `tests/test_gui_prewarm.py:611 `test_cardback_preview_dialog_pages_and_selection` | v0.3.0 | v0.3.0 | feat(界面): 完善动画、设置与热坐交互 | （无 docstring） |
| `tests/test_gui_prewarm.py:630 `test_settings_option_rows_are_compact` | v0.3.0 | v0.6.1 | feat(界面): 优化遮罩轮廓与设置页布局 | （无 docstring） |
| `tests/test_gui_prewarm.py:642 `test_settings_action_buttons_are_compact_and_left_aligned` | v0.6.1 |  | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui_prewarm.py:653 `test_settings_diy_guide_opens_bundled_document` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | （无 docstring） |
| `tests/test_gui_prewarm.py:668 `test_preview_page_change_hides_old_buttons_immediately` | v0.6.1 | v0.8.0 | feat(界面): 完善详情机制、环境规则与资源打包 | （无 docstring） |
| `tests/test_gui_prewarm.py:678 `test_settings_player_name_editor_normalizes_and_persists` | v0.3.0 | v0.6.1 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_gui_prewarm.py:696 `test_animation_style_previews_and_option_rows_left_alignment` | v0.3.0 |  | fix(对局): 修正动画时序与设置预览 | （无 docstring） |
| `tests/test_gui_prewarm.py:712 `test_upgrade_preview_uses_up_assets` | v0.3.0 | v0.3.0 | fix(对局): 修正运势交互与全卡版本数据 | （无 docstring） |
| `tests/test_gui_prewarm.py:733 `test_preview_dialog_recenters_after_page_shrink` | v0.3.0 | v0.3.0 | fix(对局): 修正动画时序与设置预览 | （无 docstring） |
| `tests/test_gui_prewarm.py:747 `test_settings_status_displays_failure_stats` | v0.3.0 | v0.3.0 | fix(gui): 记录卡图预热真实结果 | （无 docstring） |
| `tests/test_gui_prewarm.py:778 `test_builder_loading_covers_only_card_area` | v0.3.0 | v0.3.0 | perf(gui): 优化卡图增量加载与对局交互 | （无 docstring） |
| `tests/test_gui_prewarm.py:802 `test_loading_blocks_user_input_and_overlay_tracks_parent_resize` | v0.3.0 | v0.3.0 | fix(gui): 修复交互重入与联机状态异常 | （无 docstring） |
| `tests/test_gui_prewarm.py:827 `test_battle_loading_has_fullscreen_background` | v0.3.0 | v0.3.1 | feat(gui): 加入启动预热与缓存设置 | （无 docstring） |
| `tests/test_gui_prewarm.py:840 `test_startup_prewarm_runs_in_background_without_blocking` | v0.3.0 | v0.8.0 | perf(gui): 后台分片预热卡图资源 | （无 docstring） |
| `tests/test_gui_prewarm.py:893 `test_background_prewarm_blocks_manual_rebuild` | v0.3.0 | v0.8.0 | perf(gui): 后台分片预热卡图资源 | （无 docstring） |
| `tests/test_gui_prewarm.py:923 `test_background_prewarm_close_invalidates_worker` | v0.3.1 | v0.8.0 | feat(界面): 优化资源加载、牌库布局与开局动画 | （无 docstring） |
| `tests/test_gui_prewarm.py:948 `test_close_before_background_worker_entry_cancels_actual_prewarm` | v0.8.0 | v0.8.0 | perf(预热): 使用可取消的 spawn 进程池 | （无 docstring） |
| `tests/test_gui_prewarm.py:1004 `test_settings_rebuild_when_background_idle` | v0.3.0 | v0.8.0 | perf(gui): 后台分片预热卡图资源 | （无 docstring） |
| `tests/test_gui_prewarm.py:1022 `test_cardart_clear_removes_all_nested_cache_files` | v0.3.1 | v0.3.1 | fix(项目): 完善缓存管理并清理超前数据 | （无 docstring） |
| `tests/test_gui_prewarm.py:1033 `test_windows_application_id_is_set_for_taskbar_icon` | v0.3.1 | v0.3.1 | fix(项目): 完善缓存管理并清理超前数据 | （无 docstring） |
| `tests/test_gui_prewarm.py:1045 `test_frozen_exe_uses_window_icon_without_fixed_application_id` | v0.3.1 | v0.3.3 | fix(发布): 修复冻结版任务栏图标丢失 | （无 docstring） |
| `tests/test_gui_prewarm.py:1058 `test_settings_clear_only_downloaded_diy_with_count_and_size` | v0.3.3 | v0.3.5 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_gui_prewarm.py:1082 `test_settings_import_shared_diy_package_refreshes_views` | v0.3.5 | v0.3.5 | feat(客户端): 完善阵容编辑与 DIY 内容导入 | （无 docstring） |
| `tests/test_gui_prewarm.py:1100 `test_settings_download_cleanup_blocked_by_active_room` | v0.3.3 | v0.8.0 | feat(DIY): 落地分包扩展、焰尾内容包与联机同步 | （无 docstring） |
| `tests/test_gui_prewarm.py:1119 `test_prewarm_thread_fallback_uses_bounded_parallel_workers` | v0.8.0 | v0.8.0 | perf(预热): 使用可取消的 spawn 进程池 | （无 docstring） |
| `tests/test_gui_prewarm.py:1160 `test_placeholder_artwork_serializes_native_font_loading` | v0.8.0 | v0.8.0 | docs(四相琉璃): 同步全卡机制与版本进度 | 占位合成可并行排队，但原生字体加载必须串行；探针替代 FreeType 防止测试崩解释器。 |
| `tests/test_gui_prewarm.py:1200 `test_font_cache_does_not_share_freetype_objects_across_threads` | v0.8.0 | v0.8.0 | docs(四相琉璃): 同步全卡机制与版本进度 | 共享缓存不得让两个线程拿到同一原生字体对象；原生创建仍由专用锁串行化。 |

## tests/test_invocation_assault.py（3 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_invocation_assault.py:24 `test_invocation_assault_ignores_normal_count_and_orb` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_invocation_assault.py:41 `test_normal_assault_does_not_consume_invocation` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_invocation_assault.py:54 `test_battle_view_assault_sends_invocation_option` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |

## tests/test_log_admin.py（19 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_log_admin.py:35 `test_normalize_admin_url` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:40 `test_normalize_admin_url_rejects_invalid_addresses` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:70 `test_json_response_limit_uses_actual_bytes_not_content_length` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_log_admin.py:81 `test_download_limit_interrupts_and_removes_partial_file` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_log_admin.py:97 `test_download_name_rejects_windows_unsafe_characters` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_log_admin.py:166 `test_client_uses_actual_api_and_bearer_auth` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:182 `test_client_download_never_overwrites_existing_file` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:191 `test_client_rejects_non_log_download_name` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:199 `test_client_reports_auth_and_http_errors` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:252 `test_window_loads_previews_and_downloads_multiple_logs` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:283 `test_window_background_errors_are_visible_and_reenable_buttons` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:302 `test_closing_window_disconnects_pending_worker_callbacks` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:328 `test_window_rebuilds_client_from_current_credentials` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:362 `test_window_discards_out_of_order_preview_responses` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:396 `test_window_refresh_invalidates_pending_preview` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:427 `test_client_refuses_cross_origin_redirect_without_leaking_token` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:463 `test_client_download_permission_error_removes_new_partial_file` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:478 `test_client_download_incomplete_read_removes_only_new_partial_file` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_log_admin.py:498 `test_window_discards_out_of_order_preview_errors` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |

## tests/test_logging_config.py（10 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_logging_config.py:12 `test_terminal_secret_writes_to_terminal_not_standard_output` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_logging_config.py:36 `test_log_file_debug_output_and_cleanup` | v0.3.0 | v0.3.1 | feat(gui): 完善小卡角标颜色与应用日志 | （无 docstring） |
| `tests/test_logging_config.py:74 `test_log_cleanup_applies_age_and_count_per_log_category` | v0.3.1 | v0.3.1 | fix(日志): 优化保留策略并修正规整交接按钮 | （无 docstring） |
| `tests/test_logging_config.py:107 `test_default_log_dir_is_project_logs` | v0.3.0 | v0.3.0 | fix(日志): 统一文件命名并清理重复噪声 | （无 docstring） |
| `tests/test_logging_config.py:120 `test_frozen_default_log_dir_uses_user_home` | v0.3.0 | v0.3.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_logging_config.py:133 `test_windowed_output_capture_allows_none_streams` | v0.3.0 | v0.3.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | （无 docstring） |
| `tests/test_logging_config.py:147 `test_posix_log_directory_and_all_surviving_logs_are_private` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_logging_config.py:167 `test_windows_private_permissions_reset_then_use_current_user_acl` | v0.3.0 | v0.3.1 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_logging_config.py:192 `test_application_permission_failure_warns_and_logging_continues` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_logging_config.py:215 `test_update_mode_logs_exception_to_existing_frozen_log_dir` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |

## tests/test_luck.py（31 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_luck.py:79 `test_luck_doubling_awakened_frog` | v0.3.0 | v0.8.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 觉醒青蛙瓷器翻倍：判定成功的运势效果执行两次；on_luck_success 延时 |
| `tests/test_luck.py:110 `test_set_dice_modifier` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 骰子修饰：six=判定者级光环必 6（萌即正义式进场/离场开关）； |
| `tests/test_luck.py:146 `test_stun_gates_and_expiry` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 眩晕门控与解除时机：式神眩晕禁出牌/出击、牌手眩晕全体禁出击； |
| `tests/test_luck.py:178 `test_stun_blocks_response` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 眩晕式神不能响应使用其卡牌（响应收集与结算复查同路径）。 |
| `tests/test_luck.py:203 `test_transform_and_untransform` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 变形与还原：目标替换为变形物（新鲜身材、不继承增减益、继承等级）； |
| `tests/test_luck.py:232 `test_transformed_defeat_restores_origin` | v0.3.0 | v0.8.1 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 变形物气绝（气绝前2）：解除变形、原式神以已气绝状态进场。 |
| `tests/test_luck.py:251 `test_battle_transform_does_not_inherit_participants` | v0.8.1 | v0.8.1 | fix(版本): 完成 0.8.1 结算与牌框修正 | 战斗事件中任一交战方变形即中止，新实体不继承后续攻击或反击。 |
| `tests/test_luck.py:286 `test_awaken_before_transform_applies_to_original` | v0.8.1 | v0.8.1 | fix(版本): 完成 0.8.1 结算与牌框修正 | 觉醒前变形：觉醒能力、伪关键字与永久身材写入原式神快照，还原后生效。 |
| `tests/test_luck.py:323 `test_battle_immunity_rejects_player_target` | v0.8.1 | v0.8.1 | fix(版本): 完成 0.8.1 结算与牌框修正 | 当前战斗免疫仅支持式神，不得退化为牌手永久免疫。 |
| `tests/test_luck.py:332 `test_battle_immunity_does_not_cover_nested_battle` | v0.8.1 | v0.8.1 | fix(版本): 完成 0.8.1 结算与牌框修正 | 主动战斗牌前置授予只覆盖紧随的本次战斗，嵌套攻击照常造成伤害。 |
| `tests/test_luck.py:353 `test_retargeted_transform_does_not_inherit_final_target` | v0.8.1 | v0.8.1 | fix(版本): 完成 0.8.1 结算与牌框修正 | 显式改换的最终目标变形时同样中止，多段攻击不由变形物继承。 |
| `tests/test_luck.py:373 `test_awaken_before_transform_rebinds_countdown` | v0.8.1 | v0.8.1 | fix(版本): 完成 0.8.1 结算与牌框修正 | 还原时觉醒倒计时覆盖旧基础倒计时，不被变形前快照回滚。 |
| `tests/test_luck.py:398 `test_untransform_preserves_countdown_without_new_awaken` | v0.8.1 | v0.8.1 | fix(版本): 完成 0.8.1 结算与牌框修正 | 已觉醒但变形期间未再觉醒时，仍恢复快照中的剩余倒计时。 |
| `tests/test_luck.py:422 `test_awaken_rebound_survives_chained_transform` | v0.8.1 | v0.8.1 | fix(版本): 完成 0.8.1 结算与牌框修正 | 连续变形继承最早原式神，也保留变形期间觉醒换绑标记。 |
| `tests/test_luck.py:455 `test_amount_ext_sources` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 伤害数值扩展：amount_ext 默认读来源所属牌手 ext（谁还不听话 |
| `tests/test_luck.py:476 `test_repeat_random_damage_stop_on_defeat_synthetic` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | repeat_random_damage 合成卡（无羁风弹原型）：逐次插入结算（每次重新求值 |
| `tests/test_luck.py:498 `test_reuse_card_spell_twice` | v0.3.0 |  | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 再次使用本牌（法术）：凭空自动使用管线同目标重结算，恰好两次 |
| `tests/test_luck.py:520 `test_chosen_stunned_two_branch` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 崩雪型两段分支：{chosen_stunned} 按选择目标是否眩晕分流（已眩晕→伤害，否则→眩晕）。 |
| `tests/test_luck.py:540 `test_combat_opponent_stunned_battle_grants` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 雪走型战斗条件授予：{defender_stunned} 满足时获得[连击]与战斗免疫（战斗终止点 |
| `tests/test_luck.py:581 `test_on_stun_event_per_turn_gate` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 雪国之子型：on_stun 事件（眩晕实际施加后按即时时机发出）+ turn_mark 回合门—— |
| `tests/test_luck.py:609 `test_replace_keeps_seat_level_and_original_cards` | v0.3.0 | v0.3.0 | feat(引擎): 式神替换/派系分离/随机目标复用，惊鸿之舞分支定案修正 | 式神替换（觉醒·番茄型 replace op）：替换物继承座次与原式神当前等级、无快照 |
| `tests/test_luck.py:652 `test_replace_coexists_with_summon_and_awaken_stats` | v0.3.0 | v0.3.0 | feat(引擎): 式神替换/派系分离/随机目标复用，惊鸿之舞分支定案修正 | 觉醒·番茄型觉醒增益时序与同名共存：替换在效果块第①步发生，觉醒后结算的 |
| `tests/test_luck.py:681 `test_gen_replace_and_replace_cards` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 觉醒·番茄型生成替换与一次性换牌：generate 经钩子把该式神非战斗牌 |
| `tests/test_luck.py:712 `test_auto_use_inherit_target_and_snowball_count` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 流霰型：repeat {"ext": snowball_used_game, "base": 1} 重复自动使用—— |
| `tests/test_luck.py:739 `test_auto_use_from_hand_all_copies` | v0.3.0 | v0.3.0 | feat(数据): 雪女/雪童子/妖刀姬接入 20191212 公测开服数据；auto_use 扩展 from_hand（流霰连用所有手牌雪球） | 流霰 20191212 型（auto_use from_hand）：手牌全部同名牌逐张免费自动使用—— |
| `tests/test_luck.py:771 `test_auto_use_inherit_target_ignores_veil_recheck` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 流霰帷幕豁免（全卡盘点(8)）：inherit_target 的自动使用目标在使用后（结算中） |
| `tests/test_luck.py:796 `test_conditional_keyword_enemy_stunned_nonempty` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 霜舞型条件瞬发：场上有[眩晕]的敌方角色时此牌获得[瞬发]（活局面判定， |
| `tests/test_luck.py:828 `test_stat_aura_enemy_stunned_exists` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 雪国之子型条件身材光环：形态在场且场上有[眩晕]的敌方角色时 +2/+2 |
| `tests/test_luck.py:854 `test_step_amount_enemy_stunned_count` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 霜天之织型活局增强：战力 = base + 场上眩晕的敌方角色数 |
| `tests/test_luck.py:880 `test_combat_temp_grant_splash_stunned_exclude_victim` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 胧月雪华斩型溅射：造成战斗伤害时对所有其他[眩晕]的敌方角色造成等量伤害 |
| `tests/test_luck.py:918 `test_form_power_enemy_stun_game_counter` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 雪融之时型累计增强：敌方角色被[眩晕]引擎记账（ext enemy_stunned_game， |

## tests/test_luck_cards.py（41 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_luck_cards.py:76 `test_luck_roll_success_then_steps` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 出千（步骤级 luck_roll）：骰点 >= 4 判定成功——将一张'出千'置入手牌； |
| `tests/test_luck_cards.py:90 `test_luck_roll_failure_no_steps` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 出千：骰点 < 4 判定失败——无生成、无失败效果（失败无效果，规则要点）。 |
| `tests/test_luck_cards.py:99 `test_luck_success_aura_power_same_turn` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 青蛙瓷器光环（stat_aura luck_success_power）：判定成功过的回合 +2 力量， |
| `tests/test_luck_cards.py:132 `test_luck_success_trigger_buff` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 岭上开花（on_luck_success 延时挂点）：判定者=己方的判定成功后青蛙瓷器 +1 力量。 |
| `tests/test_luck_cards.py:142 `test_luck_distinct_form_stats` | v0.3.0 | v0.3.0 | fix(客户端): 输入上下文切换时作废陈旧提示符（tui.cancel_prompt）；fix(数据): 九莲宝灯 dice_distinct 数值解析落地与手牌身材显示 | 九莲宝灯（amount dice_distinct）：进场时按本局骰子历史去重数字种数 +N/+N |
| `tests/test_luck_cards.py:154 `test_force_x1_if_form_guarantees_success` | v0.3.0 | v0.8.1 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 立直（force_x1_if）：青蛙瓷器有形态时阈值视为 1——骰点 1（照投照计）也成功。 |
| `tests/test_luck_cards.py:165 `test_luck_block_gates_form_ability` | v0.3.0 | v0.8.1 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 门前清（EffectBlock.luck 触发式门控）：被攻击时运势4 成功获得 2 护甲，失败不得。 |
| `tests/test_luck_cards.py:185 `test_assault_trigger_excludes_battle_card` | v0.3.0 | v0.3.0 | feat(界面): 完善动画、设置与热坐交互 | 门前清 20200423 的“出击时”不含战斗牌发起战斗；被攻击时分支不受影响。 |
| `tests/test_luck_cards.py:202 `test_luck_dice_ctx_amount` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 骰子炸弹（amount_ctx: luck_dice）：运势1 必定成功，造成等同于骰子点数的伤害。 |
| `tests/test_luck_cards.py:212 `test_battle_end_reuse_chain_doubled` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点条目落实至书翁（青灯夜谈/吸魂灯先清火后执行、百闻一得hand_has条件、不灭之火仅气绝触发、转运延时复用栈、蛇行击弹回实例失去关键字、心技一体记账前移至预使用、纪行仅战斗伤害、明心一次性抽牌取消旗标、墨染向上取整、觉醒书翁牌手级空库燃烧旗标）；feat(gui): Web GUI基础框架（server/webgui.py+static/webgui单页应用，/gui主菜单/卡组构筑catalog API/联机对局渲染/拖拽出击，test_webgui 5例）；fix(测试): _open_deck_top_pick签名同步；docs同步 | 转运（全卡盘点(6) 裁决链）：挂点=该战斗的"战斗后"（on_battle_end + |
| `tests/test_luck_cards.py:234 `test_battle_end_reuse_chain_hand_gate` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点条目落实至书翁（青灯夜谈/吸魂灯先清火后执行、百闻一得hand_has条件、不灭之火仅气绝触发、转运延时复用栈、蛇行击弹回实例失去关键字、心技一体记账前移至预使用、纪行仅战斗伤害、明心一次性抽牌取消旗标、墨染向上取整、觉醒书翁牌手级空库燃烧旗标）；feat(gui): Web GUI基础框架（server/webgui.py+static/webgui单页应用，/gui主菜单/卡组构筑catalog API/联机对局渲染/拖拽出击，test_webgui 5例）；fix(测试): _open_deck_top_pick签名同步；docs同步 | 转运（未觉醒）：每次生效弃 2 + 延时复用，递归直至手牌不足；战斗后手牌<2 |
| `tests/test_luck_cards.py:280 `test_countdown_power_boost_atomic_revive_visual` | v0.3.0 | v0.3.0 | feat(对局): 补齐倒计时与复活视觉事件 | 山兔基础能力（countdown_power_boost 原子语义）：运势6 成功——其他己方式神 |
| `tests/test_luck_cards.py:310 `test_awaken_double_independent_luck` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 觉醒·山兔：己方回合开始两次独立 [运势6] 判定（两个独立 block）——各成各败。 |
| `tests/test_luck_cards.py:326 `test_luck_success_insert_effects_precede_next_independent_roll` | v0.3.0 | v0.6.0 | fix(对局): 修正运势交互与全卡版本数据 | 觉醒山兔两次独立判定之间：妖狐伤害插入结算，青蛙光环实时刷新。 |
| `tests/test_luck_cards.py:348 `test_dice_six_ge_enhance_merges_buff` | v0.3.0 | v0.6.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 送祝福 20210330 增强：一次性 +3/+3 并获[迅捷]；不足为 +1/+1，均不抽牌。 |
| `tests/test_luck_cards.py:366 `test_transform_enemy_combat_and_enhance` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 戏谑套索：敌方战斗区式神变形为'纸人'；增强（三次6）改为'小纸人' |
| `tests/test_luck_cards.py:384 `test_untransform_on_controller_turn_end` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 纸人（kind=transform 变形物）：控制者己方回合结束时变回原式神。 |
| `tests/test_luck_cards.py:395 `test_dice_force_six_aura` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 萌即正义（set_dice_modifier mode=six）：结附期间投骰子总是 6 |
| `tests/test_luck_cards.py:409 `test_forced_six_does_not_make_win_card_free` | v0.3.0 | v0.3.0 | fix(数据): 校正山兔卡牌身份映射 | 萌即正义只强制骰点，不把两张这把算我赢的常规费用变为 0。 |
| `tests/test_luck_cards.py:419 `test_alt_win_game_after_ten_six` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 这把算我赢增强（十次 6）：变为"获得本局游戏胜利" |
| `tests/test_luck_cards.py:433 `test_cost_delta_player_next_turn` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 幸运兔兔增强（三次6，cost_delta_player scope=next_turn）：敌方下回合从手牌 |
| `tests/test_luck_cards.py:470 `test_luck_reroll_on_dice_one` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 座敷童子基础能力（on_luck_judge 即时挂点 + luck_reroll）：判定者=己方投出 1 |
| `tests/test_luck_cards.py:490 `test_luck_reroll_same_value_emits_second_dice` | v0.3.0 | v0.3.0 | fix(对局): 修正运势重投与动态光环动画时点 | 重投后点数不变仍依次呈现重投标记、第二骰与最终结果。 |
| `tests/test_luck_cards.py:503 `test_awaken_reroll_on_would_fail` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 觉醒·座敷童子：判定将失败时重投一次（不限于骰点 1）。 |
| `tests/test_luck_cards.py:516 `test_judge_both_each_draw` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 金运大吉（luck_roll judge=both）：己方回合开始时双方牌手各做运势4 判定， |
| `tests/test_luck_cards.py:543 `test_luck_reroll_visual_precedes_next_original_roll` | v0.3.0 | v0.3.0 | fix(对局): 修正运势交互与全卡版本数据 | 同批双方判定中，一方的重投与第二骰连续呈现，再记录另一方的原始骰动画。 |
| `tests/test_luck_cards.py:559 `test_reroll_does_not_drain_unrelated_turn_start_triggers` | v0.3.0 | v0.8.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | 基础/觉醒座敷重投都不得提前结算另一批山兔回合开始能力。 |
| `tests/test_luck_cards.py:582 `test_stat_snapshot_records_form_id` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | 数值动画快照固定形态身份，不能由后续结算的实时形态改写。 |
| `tests/test_luck_cards.py:595 `test_luck_fail_branch_stuns_attacker` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 家内安全（luck {x:4, on:fail}）：式神攻击后判定失败则攻击者被[眩晕]（stun）。 |
| `tests/test_luck_cards.py:608 `test_luck_fail_branch_power_debuff` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点经典包收官批（以津真天/萤草/鸩/座敷童子/妖狐/跳跳妹妹(1)-(17)）——黄金羽方式替换常规使用、闪烁不覆光环层、鸩条件授予改确定目标后求值、毒蚀转化锚点护甲计算前1、碧羽散华破甲来源穿线、福寿双全形态进出鬼火、和气满满战斗内临时力量、无羁风弹停止条件链；fix(数据): 觉醒雪女雪球条件恢复'你造成眩晕'、今日委托·贰战斗改法术鼓舞（raw已修正为正式服版）；feat(gui): 对局可操作性补齐——协战子选项/使用方式/target2出牌全流程、state附hand_info手牌数值段、timeline结算展示、pending_choice全kind作答；docs同步 | 和气满满（luck on:fail + buff_power scope=battle 逐目标 {power_of: target}， |
| `tests/test_luck_cards.py:627 `test_form_enter_leave_orb_any_reason` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点经典包收官批（以津真天/萤草/鸩/座敷童子/妖狐/跳跳妹妹(1)-(17)）——黄金羽方式替换常规使用、闪烁不覆光环层、鸩条件授予改确定目标后求值、毒蚀转化锚点护甲计算前1、碧羽散华破甲来源穿线、福寿双全形态进出鬼火、和气满满战斗内临时力量、无羁风弹停止条件链；fix(数据): 觉醒雪女雪球条件恢复'你造成眩晕'、今日委托·贰战斗改法术鼓舞（raw已修正为正式服版）；feat(gui): 对局可操作性补齐——协战子选项/使用方式/target2出牌全流程、state附hand_info手牌数值段、timeline结算展示、pending_choice全kind作答；docs同步 | 福寿双全（全卡盘点(11)）：进场双方各 +1 鬼火；离场再各 +1——触发条件类似 |
| `tests/test_luck_cards.py:650 `test_play_condition_luck_total_gate` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 福满乾坤[增强]（20191212 版：等级 1、无 play_condition，各 step 以 |
| `tests/test_luck_cards.py:671 `test_bond_search_deck_by_card_id` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 鸿运当头[羁绊]：山兔在场未气绝时从牌库检索'这把算我赢'置手 |
| `tests/test_luck_cards.py:700 `test_spell_play_luck_random_damage` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 妖狐基础能力：妖狐使用法术牌时运势4——成功随机对一敌方角色打 2； |
| `tests/test_luck_cards.py:711 `test_bump_ext_perm_bonus_via_shikigami_ext` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 聚气（bump_ext yaohu_dmg_bonus，式神 ext 通道）：基础能力伤害永久 +1， |
| `tests/test_luck_cards.py:724 `test_repeat_random_damage_stop_on_defeat` | v0.3.0 | v0.3.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 无羁风弹（repeat_random_damage）：双方其他未气绝式神逐次随机打 2（插入结算）， |
| `tests/test_luck_cards.py:742 `test_repeat_random_damage_exempts_only_caster` | v0.3.0 | v0.3.0 | fix(规则): 碧羽散华破甲转化改形态tags源侧锚点（仅结附该形态的鸩为来源才转化，ext标记通道拆除）；无羁风弹目标池仅豁免施放者妖狐；docs同步 | 无羁风弹目标池仅豁免使用此牌的妖狐自身——敌方妖狐在池可被选中（维护者修正）。 |
| `tests/test_luck_cards.py:761 `test_reuse_card_counts_as_second_play` | v0.3.0 | v0.8.0 | feat(规则): thoughts全卡盘点经典包收官批（以津真天/萤草/鸩/座敷童子/妖狐/跳跳妹妹(1)-(17)）——黄金羽方式替换常规使用、闪烁不覆光环层、鸩条件授予改确定目标后求值、毒蚀转化锚点护甲计算前1、碧羽散华破甲来源穿线、福寿双全形态进出鬼火、和气满满战斗内临时力量、无羁风弹停止条件链；fix(数据): 觉醒雪女雪球条件恢复'你造成眩晕'、今日委托·贰战斗改法术鼓舞（raw已修正为正式服版）；feat(gui): 对局可操作性补齐——协战子选项/使用方式/target2出牌全流程、state附hand_info手牌数值段、timeline结算展示、pending_choice全kind作答；docs同步 | 叠风斩（reuse_card，全卡盘点(15)）：两段 2 伤是一段效果但视为两次使用—— |
| `tests/test_luck_cards.py:775 `test_random_damage_repeat_base_and_enhanced_groups` | v0.8.0 | v0.8.0 | docs(四相琉璃): 同步全卡机制与版本进度 | 狂风刃卷基础段 5 次；增强在整卡结算前满足条件时追加独立 5 次。 |
| `tests/test_luck_cards.py:796 `test_awaken_triggers_on_spell_and_luck_success` | v0.3.0 | v0.8.0 | feat(运势): 第十五阶段——青蛙瓷器/山兔/座敷童子/妖狐全卡与运势/眩晕/变形机制 | 觉醒·妖狐：你使用法术牌或运势判定成功时随机打一敌方角色 2 |
| `tests/test_luck_cards.py:810 `test_awakened_double_applies_to_form_luck_success` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 觉醒翻倍 + 岭上开花形态 + 出千成功：形态能力也翻倍，临时力量 +2。 |

## tests/test_mechanics.py（209 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_mechanics.py:21 `test_targeted_damage` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_mechanics.py:31 `test_level_gate` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_mechanics.py:44 `test_defeated_shikigami_cards_unusable` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | （无 docstring） |
| `tests/test_mechanics.py:56 `test_playable_when_defeated` | v0.3.0 | v0.6.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 气绝时可用：与是否响应牌无关，气绝式神的此类牌仍可使用。 |
| `tests/test_mechanics.py:69 `test_play_card_orb_refresh_precedes_card_use_and_effect` | v0.6.0 | v0.6.0 | fix(对局): 修正爆能与回合开始动画交互 | （无 docstring） |
| `tests/test_mechanics.py:89 `test_energy_gain_and_spend_emit_timely_stat_snapshots` | v0.6.0 | v0.6.0 | fix(对局): 修正爆能与回合开始动画交互 | （无 docstring） |
| `tests/test_mechanics.py:103 `test_burst_method_and_level_override` | v0.3.0 | v0.6.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 爆能{2}：加价换强化效果（核心方式 burst + 参数 2）；使用方式可覆盖等级要求。 |
| `tests/test_mechanics.py:123 `test_fast_keyword` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 瞬发：每（半）回合各自第一张免费，第二张起照常。 |
| `tests/test_mechanics.py:150 `test_trigger_fast_at_zero_orb` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 响应 + 瞬发：敌方回合 0 鬼火仍可免费触发（第一张瞬发）。 |
| `tests/test_mechanics.py:172 `test_trigger_requires_shikigami_level` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 响应其余要求照常：对应式神等级不足则不触发。 |
| `tests/test_mechanics.py:188 `test_response_different_timings_each_one` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 不同时机=不同空闲点（原版"每空闲点限一张"）：同一指令内的不同时机 |
| `tests/test_mechanics.py:218 `test_interleaved_vs_atomic` | v0.3.0 | v0.8.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 多段效果：interleaved 允许步骤之间插入其它结算，atomic 不允许。 |
| `tests/test_mechanics.py:261 `test_repeat_mode_controls_inter_round_queue_drain` | v0.8.0 | v0.8.0 | docs(四相琉璃): 同步全卡机制与版本进度 | repeat 默认整体重复；interleaved 则每轮子步骤组后排水，再进入下一轮。 |
| `tests/test_mechanics.py:290 `test_summon_enters_combat_zone` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 召唤物：生成即视为移动进入战斗区（原驻留者退回准备区），进场 1 级。 |
| `tests/test_mechanics.py:307 `test_combat_summon_stays_and_move_despawns` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 战斗区召唤物在己方回合开始不退回（仅非召唤物移回）；被移动则直接离场（非气绝）。 |
| `tests/test_mechanics.py:325 `test_summon_resummon_is_fresh_entity` | v0.3.0 | v0.3.0 | feat(引擎): 式神替换/派系分离/随机目标复用，惊鸿之舞分支定案修正 | 同名召唤物再召是新实体：不继承上次在场时获得的永久增减益（keep_buffs 说法 |
| `tests/test_mechanics.py:363 `test_zero_damage_aborts_resolution` | v0.3.0 | v0.3.3 | Phase 1: core rules engine, card DB, CLI hot-seat | 伤害值 ≤0：终止结算——不扣血、不触发受伤后时机；护甲正常抵扣消耗。 |
| `tests/test_mechanics.py:382 `test_neutral_card` | v0.3.0 | v0.3.3 | Phase 1: core rules engine, card DB, CLI hot-seat | 中立牌：无从属式神、无等级，可正常使用。 |
| `tests/test_mechanics.py:394 `test_cost_delta_mod` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 实例修饰：同名卡可因 mods 而不同（此例降费）。 |
| `tests/test_mechanics.py:406 `test_temp_buff_cleared_on_defeat_not_turn_end` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 临时/永久的区分 = 气绝后复活能否保留：临时修正回合结束不清除，气绝时清除。 |
| `tests/test_mechanics.py:427 `test_game_config_override` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 玩家级 config 可覆盖对局级 GameConfig：此处测试 orb_per_turn 覆盖。 |
| `tests/test_mechanics.py:437 `test_move_card_to_custom_zone` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | move_card 支持任意区域：把牌从放逐区 exiled 打回战场。 |
| `tests/test_mechanics.py:450 `test_form_changes_base_stats` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 形态牌结附后替换式神基础身材，当前生命重置为新的生命上限；该牌离开手牌/区域。 |
| `tests/test_mechanics.py:466 `test_form_replaces_old_form` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 重复结附形态：先消灭旧形态（进墓地），再结附新形态并更新身材。 |
| `tests/test_mechanics.py:485 `test_form_destroyed_on_defeat` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 式神气绝时，当前结附的形态牌被消灭并恢复基础身材。 |
| `tests/test_mechanics.py:504 `test_form_level_requirement` | v0.3.0 | v0.3.0 | Phase 1: core rules engine, card DB, CLI hot-seat | 形态牌同样受所属式神等级限制。 |
| `tests/test_mechanics.py:518 `test_zero_cost_card_playable_at_zero_orb` | v0.3.0 | v0.3.0 | Phase 1: load test card data and enable hot-seat play | 不消耗鬼火：cost=0 的卡牌可在 0 鬼火时使用。 |
| `tests/test_mechanics.py:530 `test_play_events_and_zones` | v0.3.0 | v0.3.0 | docs+test: 确认打出事件并更新 README | 各类型卡牌打出后均发出 on_card_played，并进入正确区域/状态。 |
| `tests/test_mechanics.py:566 `test_orb_ge_condition` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | {orb_ge: n}：控制者当前鬼火 ≥ n 才执行该步（step 级条件）。 |
| `tests/test_mechanics.py:596 `test_on_card_played_play_from_payload` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | on_card_played 携带 play_from/play_method/triggered（主动使用：hand/active）。 |
| `tests/test_mechanics.py:607 `test_on_card_played_play_method_payload` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 使用方式 id 随 on_card_played payload 发出。 |
| `tests/test_mechanics.py:621 `test_on_card_played_response_payload` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 响应使用：triggered=response（play_from 仍为 hand）。 |
| `tests/test_mechanics.py:638 `test_enemy_bench_pool` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | enemy_bench：敌方在场且不在战斗区的式神（战斗区驻留者被排除）。 |
| `tests/test_mechanics.py:650 `test_perm_power_snapshot` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | {perm_power: "self"}：按来源式神当前永久力量修正快照增伤（崩山两步各自加）。 |
| `tests/test_mechanics.py:675 `test_power_override_zeroes_attack` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | power_override：力量视为 0（覆盖基础+永久+临时+战力层）；攻击造成 0 伤害。 |
| `tests/test_mechanics.py:697 `test_power_override_clear_conditions` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | power_override 的清除条件：on=False 主动解除；气绝时自动清除； |
| `tests/test_mechanics.py:753 `test_max_power_peak_record` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 力量历史峰值 ext["max_power"]：临时/永久力量增减与攻击强化施加处更新（只增）， |
| `tests/test_mechanics.py:788 `test_player_aura_game_scope` | v0.3.0 | v0.3.0 | feat(引擎): 追猎/直击/帷幕/必杀与战斗目标化 | 牌手级"本局游戏"持久监听（player_aura）：事件触发即结算、不限次数、 |
| `tests/test_mechanics.py:813 `test_player_aura_and_delayed_source_metadata` | v0.3.0 | v0.8.0 | feat(gui): 展示牌手幻境与牌手能力详情 | 牌手能力携带来源卡 id、名称与原文，GUI 无需从效果 op 反推展示文本。 |
| `tests/test_mechanics.py:837 `test_player_ability_display_order_and_stack_count` | v0.8.0 | v0.8.0 | feat(客户端): 完善幻境队列并发布 0.8.0 | 永久卡牌光环按来源聚合层数，并保留首次进场顺序。 |
| `tests/test_mechanics.py:858 `test_player_ability_display_excludes_non_player_or_temporary` | v0.8.0 | v0.8.0 | feat(客户端): 完善幻境队列并发布 0.8.0 | 回合/形态/能力绑定及四领主派系光环不进入牌手永久能力队列。 |
| `tests/test_mechanics.py:875 `test_player_delayed_card_id_only_keeps_legacy_unique_origin` | v0.3.0 | v0.8.0 | fix(引擎): 分离延迟能力规则来源与展示来源 | card_id-only 上下文仅补展示来源，不把展示回退用于 unique 的规则 origin。 |
| `tests/test_mechanics.py:906 `test_turn_scoped_buff_expires` | v0.3.0 | v0.3.0 | feat(卡牌): 新手式神与茨木童子批次——纸人武士/天邪鬼军团/茨木童子入库，酒吞童子基础数据（wip） | 武士之笛：己方全体本回合 +1 力量（scope=turn），己方回合开始时清除； |
| `tests/test_mechanics.py:920 `test_inspire_aura_boosts_effect_damage_this_turn` | v0.3.0 | v0.3.0 | feat(卡牌): 新手式神与茨木童子批次——纸人武士/天邪鬼军团/茨木童子入库，酒吞童子基础数据（wip） | 鼓舞：牌手级监听（scope=turn 可叠加）使天邪鬼军团本回合非战斗伤害 +1。 |
| `tests/test_mechanics.py:934 `test_max_power_gap_restores_peak` | v0.3.0 | v0.3.0 | feat(卡牌): 新手式神与茨木童子批次——纸人武士/天邪鬼军团/茨木童子入库，酒吞童子基础数据（wip） | 断臂：力量变为本局游戏最大值 = 补峰值差值（max_power - eff_power）。 |
| `tests/test_mechanics.py:951 `test_on_kill_random_aura_fixed_once_key` | v0.3.0 | v0.4.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 地狱豪焰：本次战斗击杀式神后登记固定项（haoyan_base，不可叠加）与 |
| `tests/test_mechanics.py:973 `test_bond_self_damage_triggers_ally_ability` | v0.3.0 | v0.8.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 地狱豪焰[羁绊]：酒吞童子在场时对自己造成 1 伤（触发其受伤能力 +1 力量）， |
| `tests/test_mechanics.py:1004 `test_min_health_clamp_turn_scope` | v0.3.0 | v0.3.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 狂啸（10010908，裁决(5)）主动使用：本回合酒吞童子生命不会降到 1 以下—— |
| `tests/test_mechanics.py:1022 `test_min_health_clamp_response` | v0.3.0 | v0.3.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 狂啸[响应]：酒吞童子将受到伤害时自动使用——4 伤全额结算后生命置 1， |
| `tests/test_mechanics.py:1040 `test_fury_first_self_damage_aura` | v0.3.0 | v0.8.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 无尽愤怒（10010904）：本回合酒吞受过己方伤害后此牌 +2 力量 |
| `tests/test_mechanics.py:1059 `test_awaken_equal_power_per_point` | v0.3.0 | v0.3.0 | feat(数据): 觉/酒吞/判官/青坊主/青行灯/青蛙瓷器/清姬/犬神/山童接入 20191212 公测开服数据 | 觉醒·酒吞童子（10010906）：+1/+3；受伤改为每受 1 点伤害获得 1 力量 |
| `tests/test_mechanics.py:1073 `test_ext_damage_taken_turn_aoe` | v0.3.0 | v0.3.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 百鬼夜行（10010907）：X = 本回合酒吞所受伤害之和，对双方所有其他式神 |
| `tests/test_mechanics.py:1087 `test_bond_generate_exact_level` | v0.3.0 | v0.3.0 | feat(卡牌): 姑获鸟与酒吞童子全卡及协战主牌入库 | 醉酒当歌（10010951，协战主牌）：自伤 3 + 等量护甲 3；[羁绊]获得一张茨木 |
| `tests/test_mechanics.py:1102 `test_rebound_returns_to_hand` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 弹回（蛇行击型）：使用后回手而非入墓；全卡盘点(7) 裁决：弹回回手后该实例 |
| `tests/test_mechanics.py:1134 `test_conditional_bounce_and_fragile_bonus` | v0.3.0 | v0.3.0 | feat(引擎): 记仇复仇复制与蛇行击条件回手落地，两卡接入 20191212 | 条件回手 + 条件加伤（蛇行击 2019 型：bounce_self + chosen_has_fragile Step 级 |
| `tests/test_mechanics.py:1163 `test_power_override_turn_scope` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 闪烁型"本回合力量变为 0"：scope=turn 的力量覆写在任一回合开始时解除 |
| `tests/test_mechanics.py:1181 `test_choose_pool_power_le_filter` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 勾诀型目标过滤：choose 池 power_le —— 力量超标者不可被指定（合法性校验拒绝）， |
| `tests/test_mechanics.py:1200 `test_all_pool_has_fragile_filter` | v0.3.0 | v0.3.0 | feat(引擎): 第十四阶段机制——弹回/庇佑/伤害转化/动态身材光环/抽牌替换/战中调度/爆牌等 | 焚身之火型全体伤害：all 池 has_fragile 过滤 —— 仅命中持有破甲的角色 |
| `tests/test_mechanics.py:1226 `test_summon_no_attack` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 不能发动攻击（no_attack 召唤物）：出击指令拒绝；效果发起的攻击为空操作。 |
| `tests/test_mechanics.py:1250 `test_extra_orb_cost` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 跳跳妹妹型额外鬼火（extra_orb_cost 先天伪关键字）：出击 2 火、战斗牌 +1 火； |
| `tests/test_mechanics.py:1284 `test_defeated_playable_combat_revives_then_fights` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 不玩了啦型：气绝可用的战斗牌——先结算卡面效果；结算完已复活则补齐战力/护甲 |
| `tests/test_mechanics.py:1317 `test_generic_count_ge_falls_back_to_ext` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 通用 {字段_ge} 回退：事件无该数值字段时回退读控制者 PlayerState.ext |
| `tests/test_mechanics.py:1336 `test_stat_aura_ids_power` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 坐下/出击·番茄型 ids_power 光环：按数据 id 给在场实体 +力量（本局游戏、可叠加、 |
| `tests/test_mechanics.py:1374 `test_summon_orb_cost` | v0.3.0 | v0.3.0 | feat(数据): S3=20200227环境——跳跳弟弟回退20191212、跳跳妹妹正式加入、凤鸣/疯魔琴心/命运之人等平衡性快照 | 坐下 20200227 型 summon orb_cost：效果内嵌费用——剩余鬼火不足则召唤失败 |
| `tests/test_mechanics.py:1395 `test_player_aura_random_other_enemy_character` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 出击·番茄型牌手光环：番茄造成战斗伤害时对另一个随机敌方角色造成伤害 |
| `tests/test_mechanics.py:1432 `test_launch_attack_at_chosen` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 冰封[羁绊]型：效果发起有目标的攻击（at="chosen"，战斗目标取卡牌选择目标， |
| `tests/test_mechanics.py:1449 `test_target_spec_stunned_filter` | v0.3.0 | v0.3.0 | feat(卡牌): 第十六阶段——跳跳弟弟/雪女/雪童子/跳跳妹妹全卡落地 | 目标池 stunned 过滤键：全体目标只保留眩晕角色（式神与牌手均可判定）。 |
| `tests/test_mechanics.py:1492 `test_move_toggle_between_zones` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | [移动]：准备区↔战斗区切换；进/出各计一次移动（ext move_count_turn）并发 |
| `tests/test_mechanics.py:1514 `test_move_force_enemy_and_combat_lock` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 羽迹（move force=True）：将敌方式神拉入其战斗区（非强制对敌方目标静默跳过）； |
| `tests/test_mechanics.py:1547 `test_move_into_combat_one_way` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 羽迹（move into_combat=True，全卡盘点）：单向移入——目标已在战斗区则无操作 |
| `tests/test_mechanics.py:1583 `test_lasting_stun_blocks_and_releases_on_card_played` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 英雄无畏：持续眩晕不随回合解除（被眩晕者不能出击）；来源式神用牌时解除。 |
| `tests/test_mechanics.py:1597 `test_lasting_stun_releases_on_assault_and_defeat` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 英雄无畏：来源式神攻击（on_before_assault）或气绝（on_shikigami_defeated） |
| `tests/test_mechanics.py:1617 `test_reset_assaults_grants_extra_assault` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 真意之歌（reset_assaults）：出击次数恢复为 1，本回合可再次出击。 |
| `tests/test_mechanics.py:1631 `test_clear_boosts_empties_assault_boosts` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 日出有曜 B 选项（clear_boosts）：清除目标牌手全部出击加成；无牌手目标默认控制者。 |
| `tests/test_mechanics.py:1648 `test_reset_stats_restores_base_and_clears_shield` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 日出有曜 A 选项（reset_stats）：力量/生命变回基础值、护甲与破甲清除—— |
| `tests/test_mechanics.py:1665 `test_reset_stats_clears_power_override` | v0.3.0 | v0.3.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 日出有曜移除半光环覆写（裁决 2(5)，山童笨拙/萤草闪烁"力量变为0"类）： |
| `tests/test_mechanics.py:1688 `test_energy_assault_pays_energy_when_no_orb` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 觉醒·镰鼬（energy_assault）：鬼火与出击次数都为 0 时，旗标持有者可耗 3 能量 |
| `tests/test_mechanics.py:1729 `test_awaken_revive_playable_when_defeated` | v0.3.3 | v0.3.3 | fix(对局): 修复爆能时序与详情动画显示 | 觉醒·小鹿男含复活效果，所属式神气绝且有鬼火时可主动使用并复活。 |
| `tests/test_mechanics.py:1746 `test_form_death_play_revives_then_attaches` | v0.3.0 | v0.3.3 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 觉醒·小鹿男（form_death_play 旗标）：持有者气绝时其形态牌可用——消耗 3 能量 |
| `tests/test_mechanics.py:1777 `test_method_keywords_grant_fast_for_this_play` | v0.3.0 | v0.8.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 森之力（PlayMethod.keywords）：爆能方式本次使用临时授予[瞬发]——装配在 |
| `tests/test_mechanics.py:1805 `test_charge_form_timing` | v0.4.0 | v0.8.0 | fix(卡牌): 同步原始数据修订与结算 | 祈晴在己方回合结束抽牌；滋养在己方回合开始获得鬼火； |
| `tests/test_mechanics.py:1850 `test_target_spec_keyword_filter` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | TargetSpec 额外过滤键 keyword（日和坊"有[充能]的式神"类）：三列表 |
| `tests/test_mechanics.py:1868 `test_heal_full_restores_missing_health` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | heal full（沐浴阳光"恢复所有生命"）：逐目标按其缺失生命恢复（式神与牌手同理）， |
| `tests/test_mechanics.py:1885 `test_cancel_attack_response_cancels_battle` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | cancel_attack（鸦羽疾走"自动使用并取消本次攻击"）：响应 on_before_assault 置 |
| `tests/test_mechanics.py:1907 `test_attack_replace_two_random_enemy_characters` | v0.3.0 | v0.8.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | attack_replace（烬染不夜"攻击时改为对两个随机敌方角色造成等同于自身力量与战力 |
| `tests/test_mechanics.py:1932 `test_generate_deck_random_position` | v0.3.0 | v0.3.0 | feat(数据): 维护者定案落实+20200423平衡性数据（第二十阶段续） | generate zone=deck position=random（同心协力 20200423 定案："置入牌库"= 随机 |
| `tests/test_mechanics.py:1948 `test_clear_boosts_reset_stats_explicit_target_semantics` | v0.3.0 | v0.3.0 | feat(数据): 维护者定案落实+20200423平衡性数据（第二十阶段续） | 日出有曜单目标双效果定案：clear_boosts 显式选择牌手目标→对其生效；显式选择 |
| `tests/test_mechanics.py:1989 `test_fragile_source_immunity` | v0.3.0 | v0.3.0 | feat(铃鹿御前): 02包第7位式神全卡+20200520平衡数据；贯通连击重选目标改正 | 破甲来源免疫：伤害来源为当前持有破甲的敌方式神时免疫（伤害类别不限）； |
| `tests/test_mechanics.py:2009 `test_fragile_source_immunity_form_scope_cleanup` | v0.3.0 | v0.3.0 | feat(铃鹿御前): 02包第7位式神全卡+20200520平衡数据；贯通连击重选目标改正 | scope=form：形态离场经 _destroy_form 清除形态作用域免疫条目（霸主为形态牌）。 |
| `tests/test_mechanics.py:2022 `test_fragile_source_immune_vs_piercing_counter` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 霸主（全卡盘点）：贯通攻击有破甲的敌方式神——并行战斗伤害中反击先结算， |
| `tests/test_mechanics.py:2042 `test_enemy_fragile_ge2_keyword` | v0.3.0 | v0.3.0 | feat(铃鹿御前): 02包第7位式神全卡+20200520平衡数据；贯通连击重选目标改正 | conditional_keywords 算子 enemy_fragile_ge2：敌方场上存在破甲 ≧2 的角色 |
| `tests/test_mechanics.py:2062 `test_pool_enemy_fragile_or_combat` | v0.3.0 | v0.3.0 | feat(铃鹿御前): 02包第7位式神全卡+20200520平衡数据；贯通连击重选目标改正 | 无往型目标池 enemy_fragile_or_combat：敌方有破甲的在场式神或敌方战斗区式神 |
| `tests/test_mechanics.py:2081 `test_pool_enemy_fragile_or_combat_veiled` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 无往帷幕过滤（全卡盘点）：敌方战斗区式神持[帷幕]且无破甲目标时无合法目标、 |
| `tests/test_mechanics.py:2111 `test_event_amount_cap` | v0.3.0 | v0.3.0 | feat(铃鹿御前): 02包第7位式神全卡+20200520平衡数据；贯通连击重选目标改正 | _step_amount {"event": key, "cap": n}：事件引用值经上限截断（觉醒·铃鹿御前 |
| `tests/test_mechanics.py:2142 `test_random_branch_condition_filter` | v0.3.0 | v0.3.0 | feat(引擎/数据): 惊鸿之舞19分支随机形态落地，觉醒·铃鹿御前补投射2 | random_branch：只从条件通过的分支中均等随机（不满足的分支永不入选）； |
| `tests/test_mechanics.py:2173 `test_kanko_enemy_gate_keys` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 惊鸿之舞分支新条件键（全卡盘点）：enemy_alive_exists（敌方有未气绝式神）/ |
| `tests/test_mechanics.py:2190 `test_prefer_alive_random_backfill` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 惊鸿之舞"优先赋予未气绝的己方式神"（prefer_alive 取样键，全卡盘点）：随机选取 |
| `tests/test_mechanics.py:2216 `test_kanko_branch_condition_keys` | v0.3.0 | v0.3.0 | feat(引擎/数据): 惊鸿之舞19分支随机形态落地，觉醒·铃鹿御前补投射2 | 惊鸿分支条件键：friendly_defeated_exists / player_health_le / |
| `tests/test_mechanics.py:2237 `test_basic_boost_keyword_random_slot` | v0.3.0 | v0.3.0 | feat(引擎/数据): 惊鸿之舞19分支随机形态落地，觉醒·铃鹿御前补投射2 | 鼓舞随机关键字（basic_boost keyword_random）：玩家级槽至多一个、后授予替换 |
| `tests/test_mechanics.py:2267 `test_grant_keyword_scope_turn` | v0.3.0 | v0.3.0 | feat(引擎/数据): 惊鸿之舞19分支随机形态落地，觉醒·铃鹿御前补投射2 | grant_keyword scope="turn"：当回合结束移除——敌方回合授予的也在该敌方回合 |
| `tests/test_mechanics.py:2306 `test_highest_power_filter` | v0.3.0 | v0.3.0 | feat(引擎/数据): 惊鸿之舞19分支随机形态落地，觉醒·铃鹿御前补投射2 | TargetSpec highest_power：先按力量最高过滤（并列全保留），再经 random 键均等取 |
| `tests/test_mechanics.py:2326 `test_target_memo_random_reuse` | v0.3.0 | v0.3.0 | feat(引擎): 式神替换/派系分离/随机目标复用，惊鸿之舞分支定案修正 | TargetSpec memo 键（须与 random 同用）：首次取样结果存入 ctx.memo[key]，同块 |
| `tests/test_mechanics.py:2345 `test_include_defeated_random_perm_buff` | v0.3.0 | v0.3.0 | feat(引擎): 式神替换/派系分离/随机目标复用，惊鸿之舞分支定案修正 | TargetSpec include_defeated：friendly_shikigami 池纳入未离场的气绝式神（口径同 |
| `tests/test_mechanics.py:2370 `test_summon_inherits_source_perm_faction` | v0.3.0 | v0.3.0 | feat(引擎): 式神替换/派系分离/随机目标复用，惊鸿之舞分支定案修正 | 召唤物进场派系 = 召唤效果来源式神的 perm_faction；无来源式神（中立牌）时回退 |
| `tests/test_mechanics.py:2391 `test_transform_inherits_source_perm_faction` | v0.3.0 | v0.3.0 | feat(引擎): 式神替换/派系分离/随机目标复用，惊鸿之舞分支定案修正 | 变形物进场派系 = 变形效果来源式神的 perm_faction（无来源回退变形物 def faction）。 |
| `tests/test_mechanics.py:2406 `test_transform_replace_upgrade_and_level_carryback` | v0.3.0 | v0.3.0 | feat(联机+数据): 变形/替换式神可升级且解除变形继承等级；房间10分钟无人员变动自动解散；录入200723/200820/200928平衡数据与别名'沧海刀鸣' | 变形物/替换物可在回合开始阶段正常升级（2026-08 定案）：lowest 规则把变形/替换 |
| `tests/test_mechanics.py:2458 `test_echo_generate_enters_listener_hand` | v0.3.0 | v0.3.0 | feat(引擎): 式神替换/派系分离/随机目标复用，惊鸿之舞分支定案修正 | 记仇复制敌方吹雪（觉方队伍无雪女）："将一张'雪球'置入手牌"置入监听控制者 |
| `tests/test_mechanics.py:2478 `test_echo_auto_use_from_hand_targets_caster` | v0.3.0 | v0.3.0 | feat(引擎): 式神替换/派系分离/随机目标复用，惊鸿之舞分支定案修正 | 记仇复制敌方流霰：自动使用监听方（觉方）手牌中的所有'雪球'，目标强制为施法者 |
| `tests/test_mechanics.py:2496 `test_awakened_xuenv_stun_shikigami_only` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 觉醒·雪女（全卡盘点(7)）：[眩晕]受到雪女伤害的式神——受伤者是式神（无论敌我）； |
| `tests/test_mechanics.py:2514 `test_card_trigger_hand_only_damage_boost_stacks` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 血怒型"每当敌方牌手获得生命时，此牌伤害+1"：CardDef.triggers 游离触发块 + |
| `tests/test_mechanics.py:2547 `test_conditional_keyword_player_health_ge` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | conditional_keywords 算子 player_health_ge：己方牌手当前生命 ≥ n 时授予关键字 |
| `tests/test_mechanics.py:2565 `test_remove_deck` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 磨牌 op（孟婆类）：牌库底/顶 N 张移入 exiled——不进墓地；默认磨敌方， |
| `tests/test_mechanics.py:2586 `test_conditional_keyword_enemy_deck_le` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | conditional_keywords 算子 enemy_deck_le：敌方牌库张数 ≤ n 时授予关键字 |
| `tests/test_mechanics.py:2602 `test_conditional_mods_double_damage` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | conditional_mods 装配 + double_damage：满足[增强]条件（敌方牌库 ≤ 16）打出时 |
| `tests/test_mechanics.py:2622 `test_conditional_mods_form_stats` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | conditional_mods 形态身材：满足[增强]条件打出时 form_power_delta/form_health_delta |
| `tests/test_mechanics.py:2644 `test_purge_copies_on_card_played` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 奈何桥头：形态能力挂 on_card_played（双方用牌均触发），按事件 card_id 移除 |
| `tests/test_mechanics.py:2672 `test_discard_pick_choice` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 交互弃牌（意外之喜）：discard_pick 挂起 pending_choice（kind="discard_pick"）， |
| `tests/test_mechanics.py:2698 `test_card_name_two_stage_purge` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 忘忧的旋律两级选择（kind="card_name"）：stage="shikigami" 选敌方式神（含气绝， |
| `tests/test_mechanics.py:2727 `test_hand_lacks_generate_gate` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | hand_lacks 条件键（天井下基础能力型）：己方回合结束且手牌无指定 id 时生成该牌； |
| `tests/test_mechanics.py:2764 `test_shield_boost_charge_on_turn_start_clear` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 灵力[增强]计次（回合开始移除挂点）：每个被回合开始移除护甲的己方角色 / |
| `tests/test_mechanics.py:2786 `test_strip_shield_memo_and_filter` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 骚声：strip_shield 整值移除目标护甲/破甲（各发 on_shield_changed）并记 |
| `tests/test_mechanics.py:2810 `test_shield_gain_boost_form_aura` | v0.3.0 |  | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 欢愉之音（shield_gain_boost 形态标记）：其控制者方角色获得护甲 +1、敌方角色 |
| `tests/test_mechanics.py:2842 `test_max_shield_or_fragile_amount` | v0.3.0 |  | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 遮雨动态键 {"max_shield_or_fragile": true}：双方所有角色（在场式神 + 牌手） |
| `tests/test_mechanics.py:2859 `test_summon_stats_memo` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 妖怪屋的醒转：strip_shield 记 memo → summon stats_memo 覆写召唤物基础身材 |
| `tests/test_mechanics.py:2884 `test_consolidate_shields` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 汇聚：目标以外双方所有角色（在场式神 + 牌手）的护甲/破甲整值清零， |
| `tests/test_mechanics.py:2911 `test_transform_hand_card` | v0.3.0 | v0.6.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 觉醒·天井下转化：手牌 from_id 实例移入 exiled（暂定去向），生成 into_id |
| `tests/test_mechanics.py:2941 `test_before_defeat_fragile_kill` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | 破碎之音核查（纯数据）：形态能力挂 on_before_defeat + victim_has_fragile + |
| `tests/test_mechanics.py:2971 `test_friendly_armor_ge` | v0.3.0 | v0.3.0 | feat(引擎/数据): 月夜幻响首批4式神（吸血姬/山风/孟婆/天井下）35卡落地 | friendly_armor_ge 条件键（焕然之音型）：己方回合结束且有在场式神护甲 ≥ n |
| `tests/test_mechanics.py:3014 `test_field_play_summons_field` | v0.3.0 | v0.8.0 | refactor(引擎): 幻境英文键统一为field（phantom全链改名） | 规范第一条：幻境牌使用后原牌由场上幻境持有、不入墓地——缺省队尾、 |
| `tests/test_mechanics.py:3033 `test_field_enter_effects_after_summon` | v0.3.0 | v0.5.2 | feat(引擎): 幻境机制框架+进场顺序答复(1)-(6)定案对齐 | 规范第一条：进场效果在"召唤幻境"之后结算——对己方牌手的进场伤害 |
| `tests/test_mechanics.py:3045 `test_field_intensity_loss_on_player_damage` | v0.3.0 | v0.5.2 | refactor(引擎): 幻境英文键统一为field（phantom全链改名） | 规范第三条：牌手因受伤减少生命后立即（早于"受到伤害后"延时时机）队首幻境 |
| `tests/test_mechanics.py:3066 `test_field_destroy_flow` | v0.3.0 | v0.8.0 | refactor(引擎): 幻境英文键统一为field（phantom全链改名） | 规范第四条：耐久归零 → "幻境消灭前"（延时，触发/执行时幻境仍在队）→ |
| `tests/test_mechanics.py:3092 `test_field_queue_order_after_destroy` | v0.3.0 | v0.5.2 | refactor(引擎): 幻境英文键统一为field（phantom全链改名） | 幻境队列：队首幻境消灭后，后续牌手伤害由新队首承担。 |
| `tests/test_mechanics.py:3107 `test_field_damage_source_attribution` | v0.3.0 | v0.8.0 | refactor(引擎): 幻境英文键统一为field（phantom全链改名） | 规范"零"条：幻境伤害来源归属 = 所属式神在场→该式神（吸血生效）； |
| `tests/test_mechanics.py:3131 `test_on_summon_field_delayed` | v0.3.0 | v0.8.0 | refactor(引擎): 幻境英文键统一为field（phantom全链改名） | "召唤幻境后"（on_summon_field）为延时时机：监听器在幻境入队后结算。 |
| `tests/test_mechanics.py:3165 `test_field_merge_base_keeps_last` | v0.3.0 | v0.5.2 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 辉夜姬基础能力（定案(6)）：她的多个幻境在"召唤幻境后"延时时机合并——召唤 |
| `tests/test_mechanics.py:3190 `test_field_intensity_boost_on_summon` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 五道难题"使其获得5耐久"：召唤牌实例 mods.intensity_boost 在召唤时结算入耐久。 |
| `tests/test_mechanics.py:3203 `test_field_op_intensity_all_friendly` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 荒基础/残阳无影型：field_op(side=self, pick=all, action=intensity) |
| `tests/test_mechanics.py:3220 `test_field_op_destroy_max_intensity_and_random` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 月之奥义型（max_intensity 并列随机）与胧月无眠型（random）：消灭敌方耐久 |
| `tests/test_mechanics.py:3247 `test_field_op_self_destroy_triggers_destroy_flow` | v0.3.0 | v0.3.0 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 星轨/星陨/月坠"然后自毁"（pick=self_field）：经 ctx.field 定位触发来源 |
| `tests/test_mechanics.py:3270 `test_redirect_to_field` | v0.3.0 |  | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 泷夜叉姬新月之哀/日轮之城型（redirect_to_field 挂 on_after_shield）：受伤 |
| `tests/test_mechanics.py:3303 `test_field_redirect_clamps_to_five` |  |  | fix(辉夜姬): 修正竹取物语耐久截断 | 竹取物语原伤害始终归零，幻境每次至多降低 5 耐久。 |
| `tests/test_mechanics.py:3320 `test_field_redirect_within_parallel_aoe` | v0.3.0 |  | fix(对局): 修正幻境代受并完善并行数值动画 | 竹取物语在月坠全体伤害中代受 5 点并归零原伤害；幻境耐久与 |
| `tests/test_mechanics.py:3346 `test_field_absorbs_counter_damage` | v0.3.0 |  | feat(盘点+修复): 海坊主/觉/酒吞/判官/青坊主实现定案核验（灵能改治疗后延时、狂啸后置钳制、生死无常执行前复查exec_condition、舍生暴击预判+濒死门控、法界唯心重做heal反转通道、读心any_state+变形归属）；fix(幻境): 泷夜叉姬幻境代受含反击伤害、CLI场况显示双方幻境队列；feat(存储): 本地卡组迁移~/.bwpro/decks.json；docs: rules.md精简158行+去thoughts引用+行号指针改章节名；数据: 快照日期回正20200723 | 日轮之城（真实库回归）：战斗伤害口径含反击（kind: combat——三类化合并后反击 |
| `tests/test_mechanics.py:3359 `test_boost_change_positive_only` | v0.3.0 |  | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 月坠"当此牌获得耐久时，效果+2"（boost_change 挂 on_before_field_intensity、 |
| `tests/test_mechanics.py:3380 `test_boost_change_ignores_other_player_same_slot` |  |  | fix(版本): 完成 0.8.4 幻境归属与热坐诊断 | 双方同位月坠不叠加修饰：己方荒获得 1 耐久时仅自身 +2，合计 +3。 |
| `tests/test_mechanics.py:3397 `test_field_rebound_loses_ability` | v0.3.0 |  | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 荒海"被消灭时，将此牌回手并失去此能力"（field_rebound 挂 |
| `tests/test_mechanics.py:3425 `test_field_rebound_ignores_other_player_same_slot` |  |  | fix(版本): 完成 0.8.4 幻境归属与热坐诊断 | field_self 同时匹配所属玩家与队列位置：敌方同位幻境消灭时荒海不回手。 |
| `tests/test_mechanics.py:3444 `test_draw_until_level_sum` | v0.3.0 |  | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 血华散"抽牌直至所抽牌等级总和>=5"（draw_until）：逐张抽、累计所抽牌 |
| `tests/test_mechanics.py:3464 `test_draw_until_empty_deck_still_enters_draw_pipeline` | v0.6.0 | v0.6.0 | feat(对局): 修复交互与动画并完善牌库顶出牌 | 等级和未达标且牌库已空时仍再抽一次，由空库规则判负而非静默停止。 |
| `tests/test_mechanics.py:3479 `test_hand_count_half_damage_rounds_up` | v0.6.0 | v0.6.0 | fix(对局): 修正调度交互与动画帧顺序 | 墨染：奇数手牌的一半向上取整，三张手牌造成 2 点伤害。 |
| `tests/test_mechanics.py:3498 `test_draw_until_per_draw_effects` | v0.3.0 | v0.6.0 | feat(平衡性): 录入20201015/20201029/20201126/20201224四次调整共12处快照（不祥之刃/风符·龙/萤火点点/坐下！/血华散/觉醒·孟婆/死而复生/决意/丰穗/破魔符/髭切/友切）；draw_until加逐抽自伤与迅捷参数；新增环境别名吉运缘结=20201224 | 20201126 版血华散（draw_until 新参数）：每抽一张牌对己方牌手造成1点伤害 |
| `tests/test_mechanics.py:3532 `test_conditional_power_pseudo_keywords` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 连续条件力量伪关键字（stat_aura 读取时求值）：power_if_field（有幻境+1）、 |
| `tests/test_mechanics.py:3565 `test_friendly_field_condition` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 条件键 friendly_field（泷夜叉姬/久次良"若你有幻境"系列）：有幻境才触发。 |
| `tests/test_mechanics.py:3582 `test_health_floor_one` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 铃鹿山的秘宝（幻境实体关键字 health_floor_one）：伤害量保持原样，仅扣减 |
| `tests/test_mechanics.py:3600 `test_self_damage_taken_bookkeeping` | v0.3.0 | v0.3.0 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 彼岸花基础型"每当你受到己方伤害时"：on_player_damaged 条件 |
| `tests/test_mechanics.py:3620 `test_card_aura_level_self_damage_scope_field` | v0.3.0 | v0.3.0 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 火照之路型（card_aura level 谓词 + self_damage_on_play + scope="field"）： |
| `tests/test_mechanics.py:3646 `test_auto_use_combat_card` | v0.3.0 |  | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 胧月无眠型"再次使用此牌"（auto_use 扩展战斗牌）：凭空再次使用战斗牌—— |
| `tests/test_mechanics.py:3666 `test_repeat_atomic_defers_queue_through_insert_listeners` |  |  | fix(对局): 修正结算队列与界面表现 | 星陨型整体重复：伤害批次的即时监听不得冲刷队列，抽牌须等到全部轮次后。 |
| `tests/test_mechanics.py:3689 `test_zero_intensity_field_cannot_redirect_damage` |  |  | fix(对局): 修正结算队列与界面表现 | 新月之哀型：耐久已归零、消灭仍待结算的幻境不能再把式神伤害降为耐久变化。 |
| `tests/test_mechanics.py:3704 `test_repeated_combat_card_uses_sequential_battles` |  |  | fix(对局): 修正结算队列与界面表现 | 胧月无眠：再次使用排到当前战斗结束后，不在攻击后回调中嵌套开战。 |
| `tests/test_mechanics.py:3726 `test_field_intensity_change_finishes_before_outer_queue` |  |  | fix(对局): 修正结算队列与界面表现 | 月坠型：耐久变化前即时修饰不得插入外层受伤触发，变化后须先于其他分侧能力。 |
| `tests/test_mechanics.py:3748 `test_repeated_combat_card_stops_when_owner_defeated` |  |  | fix(对局): 修正结算队列与界面表现 | 胧月无眠：连续复用中途式神气绝则后续复用安全终止，不抛未在场异常。 |
| `tests/test_mechanics.py:3768 `test_summon_field_direct_and_random` | v0.3.0 |  | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | summon_field：card 指定 id 直接召唤（佛前石钵类，不经使用事件、耐久=卡牌值）； |
| `tests/test_mechanics.py:3793 `test_deck_top_play` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 彼岸归航（幻境实体关键字 deck_top_play）：牌库顶的牌视同手牌使用—— |
| `tests/test_mechanics.py:3822 `test_field_grant_keyword_veil` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 方圆之备型（field_op action=grant_keyword）：己方所有幻境获得[帷幕] |
| `tests/test_mechanics.py:3840 `test_field_played_grants_haste_and_attack` | v0.3.0 |  | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 觉醒·荒/命运螺旋型（纯数据组合验证条件键）：on_card_played 条件 |
| `tests/test_mechanics.py:3857 `test_effect_summon_field_is_not_card_play_for_haste` |  |  | fix(版本): 优化构筑加载并修正 0.8.3 回归 | 竹取物语等效果召唤不是使用幻境牌；只有实际用牌才授予荒迅捷。 |
| `tests/test_mechanics.py:3871 `test_consumed_turn_haste_does_not_remove_later_regular_haste` | v0.3.0 |  | fix(项目): 同步资源并完善安全与交互 | 回合迅捷被出击消耗后，旧账本不得误删同回合后来授予的普通迅捷。 |
| `tests/test_mechanics.py:3887 `test_haste_granted_by_card_use_persists_until_consumed` | v0.8.1 | v0.8.1 | feat(版本): 完成 0.8.1 界面与结算修正 | 未写回合期限的迅捷跨回合保留到出击消耗，不随回合结束移除。 |
| `tests/test_mechanics.py:3900 `test_awaken_swaps_ability_pseudo_keywords` | v0.3.0 | v0.8.1 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 能力伪关键字觉醒换绑（泷夜叉姬/久次良觉醒型）：觉醒时移除基础式神 def |
| `tests/test_mechanics.py:3925 `test_field_merge_awakened_merges_abilities_dedup` | v0.3.0 | v0.8.0 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 觉醒·辉夜姬（定案(6)）：合并时把其他**不同名**幻境的能力块按幻境牌 id 去重 |
| `tests/test_mechanics.py:3957 `test_field_merge_real_kaguya_orders_self_and_merged_abilities` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | 真实觉醒辉夜姬保留龙首之玉时，同时机仍按燕子安贝→佛前石钵→龙首之玉执行。 |
| `tests/test_mechanics.py:3995 `test_conditional_keywords_friendly_field` | v0.3.0 | v0.8.0 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | conditional_keywords 算子 friendly_field（曜断型条件[瞬发]）：控制者有 |
| `tests/test_mechanics.py:4011 `test_conditional_keywords_deck_field_distinct` | v0.3.0 | v0.3.0 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | conditional_keywords 算子 deck_field_distinct_ge（五道难题型条件[瞬发]）： |
| `tests/test_mechanics.py:4033 `test_field_intensity_dynamic_amount` | v0.3.0 | v0.8.0 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 星轨/星陨型动态数值：damage amount={field_intensity: self} = 触发幻境当前 |
| `tests/test_mechanics.py:4064 `test_search_deck_field_intensity_boost` | v0.3.0 | v0.3.0 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 五道难题型：search_deck(pick="choose", intensity_boost=5) 即使仅一个候选 |
| `tests/test_mechanics.py:4090 `test_search_deck_choose_selected_copy` | v0.3.0 | v0.3.0 | feat(客户端): 完善 GUI 渲染、对局交互与资源管理 | 牌库选择检索按 uid 取所选实例，而非随机同名牌；非法候选与敌方作答被拒绝。 |
| `tests/test_mechanics.py:4114 `test_real_combat_player_damage_gains_field_intensity` | v0.3.0 | v0.5.2 | fix(对局): 修正运势交互与全卡版本数据 | 荒造成战斗伤害含对牌手：基础与觉醒均使己方幻境 +1 耐久。 |
| `tests/test_mechanics.py:4127 `test_real_player_damage_requires_enemy_player` | v0.3.0 | v0.8.0 | fix(对局): 修正运势交互与全卡版本数据 | 孟婆基础与觉醒仅在伤害敌方牌手时磨牌，转移造成的自伤不触发。 |
| `tests/test_mechanics.py:4143 `test_field_damage_visual_precedes_self_destroy` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 荒的星轨/星陨/月坠均先造成伤害，再将幻境耐久归零并自毁。 |
| `tests/test_mechanics.py:4160 `test_real_summon_buff_only_new_summon` | v0.3.0 | v0.8.0 | fix(对局): 修正运势交互与全卡版本数据 | 佛前石钵耐久≥10时仅强化本次召唤者，准备区既有石钵不获得力量。 |
| `tests/test_mechanics.py:4178 `test_real_yaml_discard_pick_card_type_choice` | v0.3.0 | v0.3.0 | test(机制): 规范真实抽牌用例命名 | 真实余辉：选择幻境牌弃置后续跑抽三张，并清空 pending_choice。 |
| `tests/test_mechanics.py:4200 `test_real_yaml_turn_start_draw_count` | v0.3.0 | v0.3.0 | test(机制): 规范真实抽牌用例命名 | 真实蓬莱玉枝：普通与耐久翻倍分支均使用正确的抽牌数量参数。 |
| `tests/test_mechanics.py:4214 `test_summon_field_all_and_intensity_override` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 觉醒·辉夜姬增强型：summon_field(pick="all", intensity=1) 召唤所属式神全部 |
| `tests/test_mechanics.py:4238 `test_redirect_to_field_by_shikigami` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 竹取物语/永劫轮回型：非幻境来源（形态/基础能力块，ctx.field 为 None） |
| `tests/test_mechanics.py:4267 `test_field_op_pick_others` | v0.3.0 | v0.8.0 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 燕子安贝型（field_op pick="others"）：给除触发来源幻境外的全部己方幻境 |
| `tests/test_mechanics.py:4284 `test_stat_aura_field_count_stats` | v0.3.0 | v0.5.2 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 星辰之境型（stat_aura kind="field_count_stats"）：控制者每有一个幻境， |
| `tests/test_mechanics.py:4306 `test_player_source_damage_is_friendly` | v0.3.0 | v0.3.0 | feat(卡牌): 月夜幻响第二批5式神41卡——幻境实卡全链落地（幻境能力触发/定向操作op组/己方伤害口径/牌库顶出牌/生命下限） | 己方伤害链补全：伤害来源为牌手自身（火照之路/彼岸归航自伤点 |
| `tests/test_mechanics.py:4322 `test_field_merge_trigger_on_ability_enter` | v0.3.0 | v0.5.2 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 辉夜姬叠加的第二触发点（定案(6)）：能力进场时（on_ability_enter 自指）—— |
| `tests/test_mechanics.py:4339 `test_field_merge_awaken_pick_all` | v0.3.0 | v0.5.2 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 幻境觉醒 pick=all 多次召唤合并（原型：觉醒·辉夜姬[增强]，定案(15)+(6) 端到端）：按幻境牌 id 升序依次执行五次 |
| `tests/test_mechanics.py:4364 `test_after_shield_priority_redirect_beats_transfer` | v0.3.0 | v0.8.0 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 伤害事件"护甲计算后"批次优先级分层（定案(7)）：「伤害改为非伤害」类 |
| `tests/test_mechanics.py:4391 `test_redirect_first_same_name_only` | v0.3.0 | v0.8.0 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 泷夜叉姬代受"首个同名"（定案(10)）：同名幻境存在多个时，只由幻境队列中 |
| `tests/test_mechanics.py:4412 `test_redirect_split_by_damage_category` | v0.3.0 | v0.5.2 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 永劫轮回②（定案(10)）："幻境改为对己方所有式神有效"——己方其他式神受 |
| `tests/test_mechanics.py:4444 `test_field_op_enemy_targeted_excludes_veil` | v0.3.0 | v0.5.2 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 幻境[帷幕]（定案(11)）：带[帷幕]的幻境不能成为**敌方**效果的目标—— |
| `tests/test_mechanics.py:4471 `test_choose_pool_exclude_shikigami` | v0.3.0 | v0.3.0 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 白骨之盾"一个己方其他式神"（定案(12)）：choose 池经 exclude_shikigami |
| `tests/test_mechanics.py:4492 `test_field_threshold_within_turn_start_block` | v0.3.0 | v0.8.0 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 月坠阈值判定收窄（定案(13)）："然后若耐久>=30"只在"己方回合开始时获得 |
| `tests/test_mechanics.py:4526 `test_hand_card_type_play_condition` | v0.3.0 | v0.3.0 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 余辉使用前提（定案(9)）：play_condition {hand_card_type: field}——手牌中 |
| `tests/test_mechanics.py:4542 `test_discard_pick_empty_pool_continues` | v0.3.0 | v0.3.0 | feat(对局): 完善热坐移交与余辉弃牌选择 | 余辉结算容错（定案(9)）：手牌无幻境候选时 discard_pick 不挂起， |
| `tests/test_mechanics.py:4558 `test_field_summon_pick_choice` | v0.3.0 | v0.5.2 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 残阳无影"选择召唤一个泷夜叉姬的幻境"（定案(2)）：summon_field pick=choose |
| `tests/test_mechanics.py:4613 `test_damage_redirect_chain_order` | v0.3.0 | v0.8.0 | feat(引擎): 伤害转移链机制——新事件护甲计算前0起点/链上记账防循环/血蝠之盾对齐/redirect_damage_to_self机制先行 | 转移链例1（定案"转移链"）：A 持形态能力"其他己方角色受伤改由我承受"，B 被 |
| `tests/test_mechanics.py:4629 `test_damage_redirect_chain_double_grant` | v0.3.0 | v0.3.0 | feat(引擎): 伤害转移链机制——新事件护甲计算前0起点/链上记账防循环/血蝠之盾对齐/redirect_damage_to_self机制先行 | 转移链例2（定案"转移链"）：B 被赋予两个转移能力实例——A 受伤：第一次赋予 |
| `tests/test_mechanics.py:4645 `test_damage_redirect_chain_no_loop` | v0.3.0 | v0.8.0 | feat(引擎): 伤害转移链机制——新事件护甲计算前0起点/链上记账防循环/血蝠之盾对齐/redirect_damage_to_self机制先行 | 转移链防循环（定案"转移链"）：两个"其他己方式神受伤改由我承受"同时在场—— |
| `tests/test_mechanics.py:4663 `test_damage_redirect_chain_dying_target` | v0.3.0 | v0.3.0 | feat(引擎): 伤害转移链机制——新事件护甲计算前0起点/链上记账防循环/血蝠之盾对齐/redirect_damage_to_self机制先行 | 转移链备注（定案"转移链"）：并行伤害事件中多个转移给同一目标——目标在第一次 |
| `tests/test_mechanics.py:4686 `test_damage_redirect_chain_immune_final_victim` | v0.3.0 | v0.3.0 | fix(引擎): 免疫判定后移至护甲计算后优先级3——转移链定终后按最终受伤者判定，转移伤害可被免疫拦截 | 免疫只看最终受伤者（修正定案）：转移生成的新事件在护甲计算后优先级 3 接受 |
| `tests/test_mechanics.py:4702 `test_stat_merge_same_effect_final_snapshot` | v0.3.0 | v0.3.0 | fix(对局): 合并同源数值刷新并补充零伤害动画 | 送祝福基础/增强：同效果对同目标的连续力量、生命刷新合并为最终快照。 |
| `tests/test_mechanics.py:4715 `test_stat_merge_shield_final_snapshot` | v0.3.0 | v0.6.0 | fix(对局): 合并同源数值刷新并补充零伤害动画 | 森之佑：力量、生命、护甲连续刷新只保留含全部最终数值的快照。 |
| `tests/test_mechanics.py:4728 `test_stat_merge_multi_target_refresh_stays_parallel` | v0.3.0 | v0.6.0 | fix(对局): 合并同源数值刷新并补充零伤害动画 | 多目标各自合并力量/生命/护甲刷新，同一效果单元只产生一轮并行 stat。 |
| `tests/test_mechanics.py:4747 `test_step_chosen_side_branches_without_usage_methods` | v0.4.0 | v0.4.0 | fix(对战): 修正结算动画与卡牌实例回手 | 单一选择目标按敌我分派步骤，不需要拆成多择使用方式。 |

## tests/test_once_effect_choice.py（5 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_once_effect_choice.py:44 `test_once_effect_choice_is_made_by_drawer_only_in_own_turn` | v0.6.0 | v0.8.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_once_effect_choice.py:68 `test_once_effect_discard_half_rounds_down` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_once_effect_choice.py:83 `test_once_effect_random_defeat_and_loss` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_once_effect_choice.py:100 `test_once_effect_multiple_curses_in_one_draw_resolve_sequentially` | v0.6.0 | v0.6.0 | feat(对局): 修复交互与动画并完善牌库顶出牌 | （无 docstring） |
| `tests/test_once_effect_choice.py:120 `test_once_effect_skips_off_turn_and_when_all_used` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |

## tests/test_orb.py（34 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_orb.py:41 `test_orb_store_awakened_keeps_and_caps` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 鬼火储存：带 orb_store 标记觉醒牌的已觉醒式神在场时，回合开始鬼火不清零、 |
| `tests/test_orb.py:65 `test_orb_gain_on_turn_end_form` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 己方回合结束得火：on_turn_end（即时时机）{player: self} → gain_orb 1， |
| `tests/test_orb.py:82 `test_orb_gain_uses_universal_cap_four` | v0.3.0 | v0.3.0 | fix(对局): 修正运势交互与全卡版本数据 | 所有获得鬼火效果默认封顶 4，包含临时获得；超出部分不再保留。 |
| `tests/test_orb.py:96 `test_repeat_per_orb_and_clear` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 按鬼火重复并清空（吸魂灯）：重复次数 = 1 + 付费后剩余鬼火（基础 1 次 + 每点 |
| `tests/test_orb.py:122 `test_deck_top_pick_suspend_resume` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 检视选牌（青灯夜谈）：pending_choice 挂起期间只接受 choose 指令；每次选择 |
| `tests/test_orb.py:180 `test_form_returns_on_defeat_with_orb` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 形态返场（不灭之火）：形态随式神气绝离场时，消耗 1 点鬼火 → 复活 → 墓地中 |
| `tests/test_orb.py:213 `test_form_replaced_does_not_return` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点条目落实至书翁（青灯夜谈/吸魂灯先清火后执行、百闻一得hand_has条件、不灭之火仅气绝触发、转运延时复用栈、蛇行击弹回实例失去关键字、心技一体记账前移至预使用、纪行仅战斗伤害、明心一次性抽牌取消旗标、墨染向上取整、觉醒书翁牌手级空库燃烧旗标）；feat(gui): Web GUI基础框架（server/webgui.py+static/webgui单页应用，/gui主菜单/卡组构筑catalog API/联机对局渲染/拖拽出击，test_webgui 5例）；fix(测试): _open_deck_top_pick签名同步；docs同步 | 形态返场钉在气绝事件（全卡盘点(3)）：不灭之火被其它形态替换离场 |
| `tests/test_orb.py:234 `test_form_return_stays_in_combat_on_defeat` | v0.3.0 | v0.3.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 不灭之火裁决①（全卡盘点(3)）：气绝者移动回准备区不执行——战斗区气绝触发 |
| `tests/test_orb.py:263 `test_form_destroyed_by_effect_returns` | v0.3.0 | v0.3.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 不灭之火裁决②（全卡盘点(3)）：形态被效果消灭（destroy_form reason="effect"， |
| `tests/test_orb.py:285 `test_level_up_lowest_pool_and_overflow` | v0.3.0 | v0.6.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 百闻一得：friendly_lowest_level 池 = 己方最低等级在场式神（并列全入池由 |
| `tests/test_orb.py:327 `test_level_up_lowest_pool_includes_defeated_transformed` | v0.6.0 | v0.6.0 | fix(对局): 修复目标选择、占卜与手牌动画 | 百闻一得：气绝/变形不改变目标资格；唯一最低等级者即使是气绝变形物也可升级。 |
| `tests/test_orb.py:367 `test_orb_becomes_one_response_clears_before_effect` | v0.3.0 | v0.3.0 | fix(引擎): 治疗时机分层、鬼火重复语义与变化事件、觉醒前倒计时、turn 免疫清理 | 鬼火变为 1 响应（维护者示例 1）：2 火用青灯夜谈 → 付费 1 火后鬼火 2→1 → |
| `tests/test_orb.py:388 `test_orb_clear_is_single_change_skips_one` | v0.3.0 | v0.3.0 | fix(引擎): 治疗时机分层、鬼火重复语义与变化事件、觉醒前倒计时、turn 免疫清理 | 清空是一次性变化（维护者示例 2）：3 火用青灯夜谈 → 付费后 2 火（3→2 不触发 |
| `tests/test_orb.py:412 `test_orb_payment_emits_change_event` | v0.3.0 | v0.3.0 | fix(引擎): 治疗时机分层、鬼火重复语义与变化事件、觉醒前倒计时、turn 免疫清理 | 鬼火变化逐个发事件：使用牌付费（2→1）与出击付费均 emit on_orb_changed。 |
| `tests/test_orb.py:450 `test_charge_gain_cap_and_defeated_retain` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | [充能]：己方回合开始获得 1 点能量（上限 10，对局开始的回合开始阶段已充 1 点）； |
| `tests/test_orb.py:472 `test_on_energy_gained_trigger_no_recursion` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | on_energy_gained 触发器（烟烟罗觉醒"获得能量时改为两倍"模式）：监听 old:0 |
| `tests/test_orb.py:500 `test_burst_fixed_cost_pay_and_append_effects` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | [爆能]定值：方式 effects 追加在基础 effects 之后（非覆盖）；能量足够则支付， |
| `tests/test_orb.py:519 `test_burst_all_snapshot_and_zero_gate` | v0.3.0 | v0.6.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | [爆能]X（energy_cost="all"）：支付全部能量（至少 1 点），X = 支付时快照 |
| `tests/test_orb.py:546 `test_burst_x_merges_into_single_damage` | v0.6.0 | v0.6.0 | fix(对局): 修正爆能与回合开始动画交互 | 烟烟罗爆能 X 只增加同一段伤害值，不额外产生伤害事件。 |
| `tests/test_orb.py:594 `test_energy_free_once_and_turn_reset` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 觉醒·日和坊免单：每回合一次，消耗能量时改为不消耗（名额每半回合重置）。 |
| `tests/test_orb.py:613 `test_energy_life_substitute` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 日和坊生命代偿（全卡盘点(12) 收窄）：仅当支付方就是日和坊本人时，能量不足的 |
| `tests/test_orb.py:640 `test_player_damage_energy_gain_covers_friendly_player` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 镰鼬基础/觉醒能力（全卡盘点(15)）：镰鼬为伤害来源、**任一牌手**为受伤者的 |
| `tests/test_orb.py:669 `test_energy_power_aura_scales_with_energy` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 人多势众（stat_aura kind="energy_power"）：持有者每有 divisor(2) 点能量 +1 力量 |
| `tests/test_orb.py:689 `test_ids_energy_power_scales_with_summon_energy` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | 烟雾缭绕（stat_aura kind="ids_energy_power" ids=[分身] scope="form"）：匹配实体 |
| `tests/test_orb.py:726 `test_summon_inherit_stats_and_energy_ratio` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | summon inherit_stats/energy_ratio（烟烟罗的分身"召唤时具有与烟烟罗相同的力量和 |
| `tests/test_orb.py:766 `test_summon_inherit_defeated_source_uses_base_perm` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | summon inherit_stats 来源气绝分支（全卡盘点(9)）：进场时烟烟罗已气绝， |
| `tests/test_orb.py:790 `test_summon_inherit_copies_shield_and_fragile` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | summon inherit_stats 护甲/破甲照搬（全卡盘点(9)）：有符号直赋——护甲 2 与 |
| `tests/test_orb.py:803 `test_summon_inherit_stun_sync_release` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 分身眩晕同步（全卡盘点(9) 备注）：进场时烟烟罗眩晕 → 分身获得"己方烟烟罗解除 |
| `tests/test_orb.py:862 `test_mirror_spell_copies_active_spell_play` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | mirror_spell（烟烟罗的分身"会复制她使用的法术牌"）：在场分身监听 on_card_played |
| `tests/test_orb.py:880 `test_mirror_spell_copies_same_play_method` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 无孔不入全卡盘点(10)：分身以**相同使用方式**复制——爆能使用走爆能结算 |
| `tests/test_orb.py:912 `test_mirror_spell_copy_inherits_instance_mods` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 无孔不入全卡盘点(10)：复制牌继承原牌实例修饰——damage_boost 增减益照搬到 |
| `tests/test_orb.py:932 `test_mirror_spell_copies_awaken_with_full_rebind` | v0.3.0 | v0.3.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 无孔不入全卡盘点(10)：分身可复制使用"觉醒·烟烟罗"——分身走完整觉醒换绑 |
| `tests/test_orb.py:950 `test_use_card_copy_spell_chain_and_combat` | v0.3.0 | v0.3.0 | feat(不夜之火): 02包6式神47卡+2召唤物落地——能量/充能/爆能/移动/鼓舞扩展/持续眩晕等新机制（第二十阶段） | use_card_copy（爆能"{额外使用'X'}"类）：凭空复制指定牌自动使用——法术牌基础方式 |
| `tests/test_orb.py:978 `test_energy_gain_at_cap_emits_zero_amount` | v0.3.0 | v0.3.0 | feat(数据): 维护者定案落实+20200423平衡性数据（第二十阶段续） | 满上限仍发"时"时机（维护者定案，对照满生命治疗）：能量 10 时再获得， |

## tests/test_pack04_mech.py（142 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_pack04_mech.py:33 `test_form_no_retreat` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 扎根"己方回合开始时不会从战斗区移回准备区"。 |
| `tests/test_pack04_mech.py:47 `test_form_retreat_default_unchanged` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 对照：无 no_retreat 标记的形态照常移回。 |
| `tests/test_pack04_mech.py:74 `test_switch_form` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 神木诅咒"使一个形态变成'诅咒之木'"：旧形态消灭入墓、新形态结附、 |
| `tests/test_pack04_mech.py:90 `test_switch_form_faction_override` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 诅咒之木"被变为此形态的式神会临时变为紫岩派系"：结附期间覆写 |
| `tests/test_pack04_mech.py:108 `test_has_form_filter` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | TargetSpec has_form 过滤键：仅结附着形态的式神入池。 |
| `tests/test_pack04_mech.py:121 `test_combat_base_health` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 神木庇佑"获得'以其自身的生命造成战斗伤害'"：攻击与反击同口径。 |
| `tests/test_pack04_mech.py:143 `test_power_eq_health` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 觉醒·人面树"人面树的力量等于其生命"：覆写口径（基础/永久/临时修正不计）， |
| `tests/test_pack04_mech.py:166 `test_health_of_amount` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 灾厄之花的伤害数值 = 来源式神当前生命（{"health_of": "self"}）。 |
| `tests/test_pack04_mech.py:178 `test_delayed_health_of_self` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 灾厄之花全链：delay_grant bind=chosen + 持有者下个己方回合结束时触发， |
| `tests/test_pack04_mech.py:197 `test_orb_amount` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 汲取养分数值 = 控制者当前鬼火（{"orb": true} 的 amount 通道）。 |
| `tests/test_pack04_mech.py:213 `test_active_character_half_health` | v0.3.0 | v0.8.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 凋零之森"当每个牌手的回合开始时，对他所有角色造成等同于他自身一半生命 |
| `tests/test_pack04_mech.py:247 `test_heal_defeated_countdown` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 樱花妖"可以为己方气绝式神恢复生命，若如此做改为使其倒计时-1"： |
| `tests/test_pack04_mech.py:272 `test_damage_defeated_countdown` | v0.3.0 | v0.4.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 觉醒·樱花妖"可以对敌方气绝式神造成伤害，若如此做改为使其倒计时+1"： |
| `tests/test_pack04_mech.py:295 `test_repeat_on_kill` | v0.3.0 | v0.4.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 樱吹雪伤害侧"若击杀式神，重复此效果一次"（0928 起 repeat_on_kill=n 次数制， |
| `tests/test_pack04_mech.py:314 `test_repeat_on_kill_off` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 对照：无 repeat_on_kill 不重复。 |
| `tests/test_pack04_mech.py:327 `test_repeat_on_revive` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 樱吹雪治疗侧"若复活式神，重复此效果一次"（repeat_on_revive=n 次数制）： |
| `tests/test_pack04_mech.py:351 `test_defeated_convert_keyword_scope` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 气绝转化伪关键字通道的侧向与在场判定（维护者答复(3)）： |
| `tests/test_pack04_mech.py:389 `test_pool_include_extensions` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 目标池扩展键：include_defeated 扩 any_shikigami 池（双侧未离场气绝者入池）； |
| `tests/test_pack04_mech.py:411 `test_defeated_pool_gate` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 气绝入池门控 include_defeated_kw（樱花妖定案(2)）：己方气绝入池 iff 在场 |
| `tests/test_pack04_mech.py:445 `test_assault_any_target` | v0.3.0 | v0.4.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 飘零之舞"出击时可以指定攻击任何其他角色"：可指定己方式神/敌方准备区 |
| `tests/test_pack04_mech.py:471 `test_assault_target_without_keyword_rejected` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 对照：无 assault_any_target/追猎的式神出击不能选择目标。 |
| `tests/test_pack04_mech.py:480 `test_friendly_combat_heal` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 飘零之舞"攻击其他己方角色时改为其恢复等量于伤害的生命"。 |
| `tests/test_pack04_mech.py:496 `test_combo_grant_on_attacking_shikigami` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 飘零之舞"攻击式神时获得[连击]"：纯数据路径（形态能力挂 on_before_assault + |
| `tests/test_pack04_mech.py:521 `test_event_base_power_repeat` | v0.3.0 | v0.8.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 落英缤纷"重复该式神基础力量的次数"：repeat count={"event_base_power": key} |
| `tests/test_pack04_mech.py:544 `test_prefer_wounded` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 晚樱之意"优先受伤或气绝式神"：候选中存在受伤/气绝者时收窄到该子集再随机 |
| `tests/test_pack04_mech.py:573 `test_invocation_keywords_grant_and_revoke` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 灵咒 keywords：结附期间授予持有者、移除即按实例撤销；"stun" 特判为眩晕 |
| `tests/test_pack04_mech.py:592 `test_invocation_countdown_once_visual_removes_body` | v0.3.0 | v0.3.0 | fix(对局): 补齐倒计时移除与还原快照 | 迟钝型灵咒倒计时块（once）：结附即注册式神级倒计时、归零生效（眩晕中仍 |
| `tests/test_pack04_mech.py:621 `test_invocation_bonus_inherit_and_defeat_reset` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 数值增强 bonus 挂灵咒条目：同源同名再结附（唯一性移除旧条目）时新条目继承 |
| `tests/test_pack04_mech.py:639 `test_invocation_inv_mod` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | inv_mod 修饰层（持有方牌手 ext）：eff = (快照+bonus)*mult+add，按灵咒名+ |
| `tests/test_pack04_mech.py:660 `test_invocation_override_unique_and_attach_all` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | inv_override 覆写（祈愿之翼通道）：unique 覆写为 shikigami_unique 后同式神 |
| `tests/test_pack04_mech.py:681 `test_invocation_attached_event_uid` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | on_invocation_attached 载荷 uid = 灵咒条目 uid（局内对象身份）。 |
| `tests/test_pack04_mech.py:711 `test_replace_action_assault` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 跳跳哥哥"出击时改为结附'迟钝'"：完全替换动作——不进战斗流程（敌方牌手 |
| `tests/test_pack04_mech.py:732 `test_replace_action_combat_card` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 跳跳哥哥"使用战斗牌时改为结附'迟钝'"：战斗牌其余文本效果（steps）照常 |
| `tests/test_pack04_mech.py:752 `test_replace_action_awaken_rebind` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 觉醒·跳跳哥哥：冒号参数伪关键字按前缀换绑（移除基础侧、授予觉醒侧， |
| `tests/test_pack04_mech.py:772 `test_play_gate_shikigami_countdown_free` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 觉醒·跳跳哥哥"不能在跳跳哥哥有[倒计时]时使用"：play_condition |
| `tests/test_pack04_mech.py:789 `test_form_turn_start_damage_and_kill_countdown` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 释煞阵（0928 正式服口径）：形态能力①每个回合开始时（双方回合都触发， |
| `tests/test_pack04_mech.py:839 `test_coffin_replace_on_defeat_flag` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 不弃"使一个非召唤物式神获得'本回合气绝时替换为棺材'"（ext 旗标 |
| `tests/test_pack04_mech.py:860 `test_coffin_delayed_transform_after_kill_ledger` | v0.3.0 | v0.3.0 | feat(引擎): 暴击/贯通/吸血定案——暴击锚定扣减生命前2、贯通修正次序重排（翻倍后口径分配）、关键字不叠加；破魔符改伤害开始时按受伤者置位（防守侧不生效）；手牌显示统一使用方式枚举usage_options（含爆能/协战子选项，预留蓄力/赐能扩展）；docs/tests精简复查 | 裁决(1) 气绝时序核验：跳跳哥哥"将气绝时变棺材" = 气绝前1 赋予 |
| `tests/test_pack04_mech.py:885 `test_coffin_on_defeat_emits_defeat_event_and_kill` | v0.3.0 | v0.3.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 入棺路径裁决（全卡盘点 1(4)）："气绝时改为变形为棺材"不终止原气绝事件—— |
| `tests/test_pack04_mech.py:914 `test_coffin_form_tag` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 罡身阵"跳跳哥哥气绝时，改为将其替换为'棺材'"：形态 tags |
| `tests/test_pack04_mech.py:929 `test_coffin_countdown_revive` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 棺材倒计时1 在所属方回合开始 -1；归零→移除棺材、原式神按正常复活进场 |
| `tests/test_pack04_mech.py:950 `test_coffin_family_assault_unyielding` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 棺材归零复活跳跳家族（coffin_assault 名单）：立刻发动攻击且本次战斗获得 |
| `tests/test_pack04_mech.py:971 `test_coffin_destroyed_visual_restores_defeated_countdown` | v0.3.0 | v0.3.0 | fix(对局): 补齐倒计时移除与还原快照 | 棺材被击杀（定案(8)）：原式神保持气绝、按正常气绝倒计时复活（棺材移除 |
| `tests/test_pack04_mech.py:1011 `test_coffin_mass_replace` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 死而复生"将所有己方气绝的式神替换为'棺材'"（to_coffin 目标池 |
| `tests/test_pack04_mech.py:1028 `test_coffin_keep_combat` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 棺封"消灭一个式神。若该式神不是召唤物，将其替换为'棺材'"（destroy + |
| `tests/test_pack04_mech.py:1045 `test_coffin_destroyed_not_retrigger_coffin` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 棺葬（协战子卡）"己方基础式神气绝时变为'棺材'"：from_coffin_not 门控—— |
| `tests/test_pack04_mech.py:1097 `test_last_attacker_ledger` | v0.3.0 | v0.8.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 薰"己方回合结束时，使你本回合最后一个攻击的式神结附'鸮之守护'"： |
| `tests/test_pack04_mech.py:1122 `test_last_attacker_clear_and_defeated_gate` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 账本边界：己方回合开始清除（上回合攻击不带入）；最后攻击者已气绝/离场时 |
| `tests/test_pack04_mech.py:1139 `test_attack_trigger_before_combat` | v0.3.0 | v0.8.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 觉醒·薰"当你的式神攻击时，结附'鸮之守护'"：触发时机 = 攻击事件流程"攻击前" |
| `tests/test_pack04_mech.py:1173 `test_assault_attacker_invocation_turn_count` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 鸮鸣（协战子卡）口径："每当己方具'鸮之守护'的式神发起攻击时，该式神获得 |
| `tests/test_pack04_mech.py:1218 `test_no_damage_vs_invocation` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 干扰投掷"使其本回合不能对结附'鸮之守护'的式神造成伤害"（定案(7)：结附 |
| `tests/test_pack04_mech.py:1277 `test_has_invocation_filter` | v0.3.0 | v0.5.2 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 目标过滤键 has_invocation：结附指定灵咒的式神入池；same_source 同源限定 |
| `tests/test_pack04_mech.py:1297 `test_invocation_on_field_condition` | v0.3.0 | v0.5.2 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 条件键 invocation_on_field（麓鸣·袭[增强]"若场上已有己方的 |
| `tests/test_pack04_mech.py:1318 `test_friendly_invocation_aura` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 鸮之利爪/鸮之警惕型条件光环：己方在场且结附'鸮之守护'（不限结附来源）的 |
| `tests/test_pack04_mech.py:1349 `test_player_aura_assault_invocation` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 琼玉镇海（协战子卡）"本局游戏结附'八尺琼曲玉'式神攻击时使攻击目标获得 |
| `tests/test_pack04_mech.py:1388 `test_inv_mod_ability_scope` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | on_ability_enter 登记 scope="ability" 灵咒修饰（大岳丸基础/觉醒型）： |
| `tests/test_pack04_mech.py:1411 `test_inv_bonus_on_kill` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 觉醒·大岳丸"当结附'八尺琼曲玉'的己方式神击杀敌方式神时，'八尺琼曲玉' |
| `tests/test_pack04_mech.py:1439 `test_attach_invocation_grant_keywords` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 无尽剑狱"并于结附期间使其持续[眩晕]"：attach_invocation 的 grant_keywords |
| `tests/test_pack04_mech.py:1461 `test_holder_has_invocation_condition` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 棺击"持有'迟钝'期间"降级门控：delay_grant（uses=99）延迟能力仅在持有者 |
| `tests/test_pack04_mech.py:1492 `test_response_victim_has_invocation` | v0.3.0 | v0.5.2 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 干扰投掷响应端到端：on_before_assault + victim_has_invocation——敌方攻击 |
| `tests/test_pack04_mech.py:1530 `test_conditional_keyword_invocation_on_field` | v0.3.0 | v0.5.2 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | conditional_keywords 的 invocation_on_field 通用通道：付费时点检查己方 |
| `tests/test_pack04_mech.py:1555 `test_dual_choose_target` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 麓鸣·灭"使结附'八尺琼曲玉'的己方式神获得2护甲并攻击一个敌方式神"： |
| `tests/test_pack04_mech.py:1589 `test_combat_card_effect_chosen` | v0.3.0 | v0.3.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 麓鸣·轰"选择一个己方式神，本次攻击后将'八尺琼曲玉'结附于该式神并使其发起 |
| `tests/test_pack04_mech.py:1631 `test_invocation_proc_removes_before_attack` | v0.3.0 | v0.3.0 | fix(04包): 按裁决调整——樱吹雪exclude_self按实体排除、迟钝先移除再攻击+灵咒倒计时晚批次、棺材被击杀发气绝事件记账、觉醒薰改行动前时机（新增on_before_card_played）、不弃not_summon过滤 | 迟钝归零：先移除灵咒（含解除眩晕）再发起攻击；多条同名迟钝并存时移除 |
| `tests/test_pack04_mech.py:1665 `test_invocation_countdown_lane_after_normal` | v0.3.0 |  | fix(04包): 按裁决调整——樱吹雪exclude_self按实体排除、迟钝先移除再攻击+灵咒倒计时晚批次、棺材被击杀发气绝事件记账、觉醒薰改行动前时机（新增on_before_card_played）、不弃not_summon过滤 | 灵咒倒计时归入"式神灵咒倒计时"批次、晚于非灵咒倒计时扣减：非灵咒车道 |
| `tests/test_pack04_mech.py:1690 `test_response_allows_dying_victim_at_defeat` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 不弃响应允许濒死的受害者，气绝前仍正确写入替换旗标。 |
| `tests/test_pack04_mech.py:1708 `test_not_summon_target_filter` | v0.3.0 |  | fix(04包): 按裁决调整——樱吹雪exclude_self按实体排除、迟钝先移除再攻击+灵咒倒计时晚批次、棺材被击杀发气绝事件记账、觉醒薰改行动前时机（新增on_before_card_played）、不弃not_summon过滤 | 目标过滤键 not_summon（不弃"使一个非召唤物式神"）：选择目标合法性即排除 |
| `tests/test_pack04_mech.py:1755 `test_subcard_default_spell_hides_burst_choice` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 低能量不展开箭选项，但主牌仍是引导牌：自动使用法术后代，主牌放逐、 |
| `tests/test_pack04_mech.py:1779 `test_subcard_burst_choice_pays_discounted_arrow` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 爆能实际可支付时展开法术/箭两个真实子选项；狐狩界折扣同时作用于 |
| `tests/test_pack04_mech.py:1814 `test_subcard_arrow_versioned_combat_stats` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 破魔箭是带必选爆能方式的真实战斗牌：@20200928 +3/+1， |
| `tests/test_pack04_mech.py:1832 `test_subcard_awakened_arrow_battle_immunity` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 觉醒免疫合并到箭牌的必选爆能方式，箭牌战斗反击不伤，法术主牌不直接转化。 |
| `tests/test_pack04_mech.py:1851 `test_subcard_arrow_applies_control_effect` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 封魔箭先结算原符咒的眩晕与力量归零，再以真实战斗牌发起攻击。 |
| `tests/test_pack04_mech.py:1867 `test_subcard_auto_use_from_hand_exiles_main` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | from_hand 自动使用同样把引导主牌放逐，免费使用真实法术后代并归并账本。 |
| `tests/test_pack04_mech.py:1887 `test_subcard_targeted_prefilter_leaves_no_token` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 帷幕目标在生成子牌前即拒绝：不遗留 token、不消耗主牌或资源。 |
| `tests/test_pack04_mech.py:1905 `test_subcard_response_defaults_to_spell` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 响应路径不进行手动多择：封魔主牌放逐，自动使用真实法术后代并归并账本。 |
| `tests/test_pack04_mech.py:1924 `test_subcard_full_hand_active_exiles_main_before_generate` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 12 张手牌主动使用：先放逐主牌腾位，子牌正常入手并结算，无爆牌或残留。 |
| `tests/test_pack04_mech.py:1948 `test_subcard_full_hand_response_exiles_main_before_generate` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 12 张手牌响应使用同样先放逐主牌：无虚假爆牌，真实子牌正常入墓。 |
| `tests/test_pack04_mech.py:1975 `test_talisman_ledger_origin_order_and_auto_cast` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 首次使用顺序为破魔箭→驱魔→封魔时，账本保存主牌 08→01→05；奉祝之愿 |
| `tests/test_pack04_mech.py:2006 `test_cast_ledger_inherited_target_bypasses_veil` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 账本自动使用继承已确定的出击目标：帷幕不过滤，驱魔也不要求目标有形态。 |
| `tests/test_pack04_mech.py:2022 `test_burst_method_converts_to_combat_card` | v0.3.0 | v0.5.2 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 符咒牌[爆能3]转化为战斗牌（card_aura grant_method 通道，无自带方式时的 |
| `tests/test_pack04_mech.py:2062 `test_burst_method_merge_over_inherent` | v0.3.0 | v0.5.2 | refactor(爆能): 符咒爆能转化拆为单卡自带 methods（光环 grant_method 同 id 键级合并、text 后缀追加），御馔津能力仅余[充能]、100407/10040706 删除 20201015 传导快照；feat(数据): 33 张未加入卡（新手包 10+协战牌 23）加 unreleased 顶层标记——环境解析/构筑池/validate_deck/局内生成与牌名池统一排除，webgui catalog buildable=false；fix(测试): 20 个受波及用例按棋子用 check_deck=False/构筑用改已上线协战归类修复，新增 unreleased 拒绝用例；docs 同步 | 光环 grant_method 同 id 命中卡牌自带方式 → 键级合并：显式键覆盖、 |
| `tests/test_pack04_mech.py:2099 `test_burst_discount_field_keyword` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 狐狩界型爆能折扣：幻境实体关键字 burst_discount——你的所有[爆能]消耗 -1/个， |
| `tests/test_pack04_mech.py:2130 `test_talisman_fast_aura_scope_field` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 狐狩界"你的符咒牌获得[瞬发]"：幻境能力块 card_aura(subtype=talisman, |
| `tests/test_pack04_mech.py:2159 `test_talisman_ledger_and_cast_ledger` | v0.3.0 | v0.5.2 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 奉祝之愿（talisman_ledger 账本 + cast_ledger op）：账本记本局使用过的符咒 |
| `tests/test_pack04_mech.py:2200 `test_crit_pierce_mark_damage_start` | v0.3.0 | v0.5.2 | feat(引擎): 暴击/贯通/吸血定案——暴击锚定扣减生命前2、贯通修正次序重排（翻倍后口径分配）、关键字不叠加；破魔符改伤害开始时按受伤者置位（防守侧不生效）；手牌显示统一使用方式枚举usage_options（含爆能/协战子选项，预留蓄力/赐能扩展）；docs/tests精简复查 | 破魔标记仅令来源式神的非反击战斗攻击获得[暴击][贯通]：攻击事件翻倍并 |
| `tests/test_pack04_mech.py:2246 `test_defeat_on_damage_mark` | v0.3.0 | v0.5.2 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 驱魔符（defeat_on_damage 旗标）：本回合"受到伤害时使其气绝"——任意非零 |
| `tests/test_pack04_mech.py:2267 `test_invocation_lethality_on_attach` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 蛊蚀致死检查（裁决12）：结附后上限降低先钳当前生命（不发事件）； |
| `tests/test_pack04_mech.py:2282 `test_inv_attach_bonus_vs_count_mod` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 觉醒·巫蛊师（inv_attach_bonus）与增殖（inv_count_mod）口径（裁决13）： |
| `tests/test_pack04_mech.py:2321 `test_inv_count_mod_exclude_chosen` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 增殖"然后使其他结附'蛊蚀'敌方式神上的'蛊蚀'数量+1"：exclude_chosen |
| `tests/test_pack04_mech.py:2341 `test_inv_transfer_on_defeat` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 魔蛊毒爆（inv_transfer_on_defeat）：视作赋予登记目标敌方式神的一次性能力 |
| `tests/test_pack04_mech.py:2381 `test_redirect_to_invocation_and_power_eq_destroy` | v0.3.0 | v0.8.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 缚蝶蛊狱：双方"式神受到的伤害改为结附等量'蛊蚀'"（on_after_shield |
| `tests/test_pack04_mech.py:2427 `test_deck_invocation_attach_and_draw` | v0.3.0 | v0.4.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 梦魇结附与抽到触发：随机结附敌方牌库 N 张未标记牌（不重复标记同一张）； |
| `tests/test_pack04_mech.py:2459 `test_deck_invocation_leave_deck_removal` | v0.3.0 | v0.4.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 梦魇离库移除：抽牌以外的离库（墓地等）静默清除；回库保留； |
| `tests/test_pack04_mech.py:2478 `test_deck_invocation_count_amount` | v0.3.0 | v0.3.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | deck_invocation_count 动态数值键：指定侧牌库中结附指定灵咒的牌数 |
| `tests/test_pack04_mech.py:2497 `test_enemy_drew_invocation_fast_and_ledger_clear` | v0.3.0 | v0.4.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 惊梦型条件[瞬发]（conditional_keywords enemy_drew_invocation）：对方本回合 |
| `tests/test_pack04_mech.py:2518 `test_invocation_drawn_response_combat` | v0.4.0 | v0.4.1 | fix(卡牌): 同步原始数据修订与结算 | 惊梦（10040603）：敌方回合抽到结附梦魇的牌时自动使用战斗牌， |
| `tests/test_pack04_mech.py:2531 `test_turn_power_debuff_not_refunded_after_revive` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | 梦中低语与永眠之梦同时存在：对应式神气绝后，本回合减力不会在复活时返还。 |
| `tests/test_pack04_mech.py:2550 `test_enemy_deck_invocation_aura` | v0.3.0 | v0.4.1 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 支配者身材光环（stat_aura kind=enemy_deck_invocation）：敌方牌库每有一张 |
| `tests/test_pack04_mech.py:2571 `test_redirect_deck_invocation` | v0.3.0 | v0.3.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 支配者受伤替换（redirect_deck_invocation，on_after_shield priority=1 形态 |
| `tests/test_pack04_mech.py:2603 `test_redirect_deck_invocation_lethal` | v0.3.0 | v0.3.0 | feat(04包): 按thoughts裁决落实——移除改墓地、友切放宽至任意法术使用前+穿帷幕、罗城门反制定案、觉醒鬼切改凭空生成、气绝事件前1/前2/后分层重构、魔蛊毒爆等量转移不吃增幅、新增on_battle_end事件（影杀/麓鸣轰挂点）、CLI多择全列重选；数据:线索·休暇改名；chore(db): 登记05吉运缘结包 | 支配者替换致死（定案例）：形态 0/0 + 敌方牌库每张'梦魇'+1/+1—— |
| `tests/test_pack04_mech.py:2678 `test_choose_invocation` | v0.3.0 | v0.3.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 选择结附灵咒（choose_invocation）：>1 候选挂起 invocation_pick 交互作答； |
| `tests/test_pack04_mech.py:2706 `test_detach_invocation` | v0.3.0 | v0.5.2 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 移除灵咒（detach_invocation）：目标身上 names 列出的条目逐条移除 |
| `tests/test_pack04_mech.py:2722 `test_onimusha_trigger_combat_enter` | v0.3.0 | v0.5.2 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 髭切：敌方式神进入战斗区时（insert 时机）鬼切先攻击该式神且本次攻击 |
| `tests/test_pack04_mech.py:2739 `test_onimusha_trigger_spell_play` | v0.3.0 | v0.5.2 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 友切：敌方式神使用法术牌时鬼切攻击该式神（context 键 card_shikigami |
| `tests/test_pack04_mech.py:2758 `test_onimusha_trigger_any_play_way` | v0.3.0 | v0.3.0 | feat(04包): 按thoughts裁决落实——移除改墓地、友切放宽至任意法术使用前+穿帷幕、罗城门反制定案、觉醒鬼切改凭空生成、气绝事件前1/前2/后分层重构、魔蛊毒爆等量转移不吃增幅、新增on_battle_end事件（影杀/麓鸣轰挂点）、CLI多择全列重选；数据:线索·休暇改名；chore(db): 登记05吉运缘结包 | 友切放宽（定案(4)）：响应使用/自动使用的敌方法术专属牌同样触发（统一 |
| `tests/test_pack04_mech.py:2810 `test_onimusha_trigger_turn_end` | v0.3.0 | v0.3.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 狮子之子：敌方回合结束时鬼切在战斗区且敌方战斗区空——+2力量直击 |
| `tests/test_pack04_mech.py:2828 `test_holder_in_combat_virtual` | v0.3.0 | v0.3.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 复仇之刃视同（virtual_combat 伪关键字 → holder_in_combat 条件键）： |
| `tests/test_pack04_mech.py:2843 `test_inv_trigger_echo` | v0.3.0 | v0.3.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 刀鸣之刃（inv_trigger_echo 伪关键字）：持有者的灵咒能力块收集两份—— |
| `tests/test_pack04_mech.py:2858 `test_shadow_kill_delayed_strikes_order` | v0.3.0 | v0.3.0 | feat(04包): 按thoughts裁决落实——移除改墓地、友切放宽至任意法术使用前+穿帷幕、罗城门反制定案、觉醒鬼切改凭空生成、气绝事件前1/前2/后分层重构、魔蛊毒爆等量转移不吃增幅、新增on_battle_end事件（影杀/麓鸣轰挂点）、CLI多择全列重选；数据:线索·休暇改名；chore(db): 登记05吉运缘结包 | 影杀延时打击次序（裁决(2)，鬼刃·影杀+狮子之子+刀鸣之刃）：敌方回合结束 |
| `tests/test_pack04_mech.py:2901 `test_higekiri_nested_kill_aborts_outer_battle` | v0.3.0 | v0.3.0 | feat(04包): 按thoughts裁决落实——移除改墓地、友切放宽至任意法术使用前+穿帷幕、罗城门反制定案、觉醒鬼切改凭空生成、气绝事件前1/前2/后分层重构、魔蛊毒爆等量转移不吃增幅、新增on_battle_end事件（影杀/麓鸣轰挂点）、CLI多择全列重选；数据:线索·休暇改名；chore(db): 登记05吉运缘结包 | 髭切插入击杀原攻击者（裁决(3)）：髭切在战斗准备步骤"攻击者移入战斗区" |
| `tests/test_pack04_mech.py:2923 `test_response_on_invocation_trigger` | v0.3.0 | v0.3.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 两断型响应：鬼切触发髭切时自动使用手牌响应——带 response 覆盖块的响应牌 |
| `tests/test_pack04_mech.py:2959 `test_response_counter_on_kill` | v0.3.0 | v0.3.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 罗城门反制（counter_on_kill）：响应登记后鬼切击杀式神（友切攻击击杀 |
| `tests/test_pack04_mech.py:3002 `test_response_counter_any_victim_and_echo` | v0.3.0 | v0.3.0 | feat(04包): 按thoughts裁决落实——移除改墓地、友切放宽至任意法术使用前+穿帷幕、罗城门反制定案、觉醒鬼切改凭空生成、气绝事件前1/前2/后分层重构、魔蛊毒爆等量转移不吃增幅、新增on_battle_end事件（影杀/麓鸣轰挂点）、CLI多择全列重选；数据:线索·休暇改名；chore(db): 登记05吉运缘结包 | 罗城门反制定案：① 本次友切战斗中鬼切击杀**双方任一**式神 |
| `tests/test_pack04_mech.py:3057 `test_pick_generate_guqie` | v0.3.0 | v0.3.0 | feat(04包): 按thoughts裁决落实——移除改墓地、友切放宽至任意法术使用前+穿帷幕、罗城门反制定案、觉醒鬼切改凭空生成、气绝事件前1/前2/后分层重构、魔蛊毒爆等量转移不吃增幅、新增on_battle_end事件（影杀/麓鸣轰挂点）、CLI多择全列重选；数据:线索·休暇改名；chore(db): 登记05吉运缘结包 | 觉醒·鬼切通道：选择并**凭空生成**一张战斗牌置入手牌—— |
| `tests/test_pack04_mech.py:3107 `test_real_form_no_retreat` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 扎根（10040101）：no_retreat 形态出击后己方回合开始不移回准备区。 |
| `tests/test_pack04_mech.py:3120 `test_real_switch_form_faction` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 神木诅咒（10040102）：一目连结附风符·破 → 变诅咒之木（1/6 满血、紫岩覆写、 |
| `tests/test_pack04_mech.py:3138 `test_real_combat_base_health` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 神木庇佑（10040104）：白狼获得 combat_base_health，出击以当前生命造伤。 |
| `tests/test_pack04_mech.py:3150 `test_real_delayed_health_of` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 灾厄之花（10040105）：被选式神在其下个回合结束时受等同于自身生命的伤害。 |
| `tests/test_pack04_mech.py:3160 `test_real_field_half_health` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 凋零之森（10040107）：每个牌手回合开始时对其所有角色造成等同于其一半生命 |
| `tests/test_pack04_mech.py:3175 `test_real_power_eq_health` | v0.3.0 |  | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 觉醒·人面树（10040108）：力量等于当前生命（6+2=8），随生命浮动。 |
| `tests/test_pack04_mech.py:3195 `test_full_heal_waits_for_same_turn_repeat_damage` |  |  | fix(版本): 修正代伤与人面树并整理测试清单 | 星陨全部重复伤害完成后才执行人面树的同时机全恢复，最终生命回满。 |
| `tests/test_pack04_mech.py:3221 `test_real_spell_methods` | v0.3.0 |  | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 樱落（10040301）双择：damage 对敌方式神 3 伤 / heal 为己方式神恢复 6（封顶）。 |
| `tests/test_pack04_mech.py:3235 `test_real_heal_defeated_countdown` | v0.3.0 | v0.4.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 樱落 heal 法对气绝己方式神：转化倒计时-1（heal_defeated_countdown 基础能力）， |
| `tests/test_pack04_mech.py:3252 `test_real_awaken_keyword_rebind` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 觉醒·樱花妖（10040305）：能力伪关键字换绑为 heal+damage 双转化通道。 |
| `tests/test_pack04_mech.py:3263 `test_real_after_assault_convert` | v0.3.0 | v0.4.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 绚烂之舞（10040304）：敌方式神攻击后对其 2 伤；攻击者已气绝时转化倒计时+1。 |
| `tests/test_pack04_mech.py:3275 `test_real_repeat_heal_all_friendly` | v0.4.0 | v0.4.0 | fix(卡牌): 同步原始数据修订与结算 | 绽放（10040303）：为己方所有式神恢复3生命并重复一次；气绝目标经基础 |
| `tests/test_pack04_mech.py:3289 `test_real_wave_repeat` | v0.3.0 | v0.4.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 樱吹雪（10040307，0928 改版）：伤害池=所有敌方式神、治疗池=所有己方式神 |
| `tests/test_pack04_mech.py:3320 `test_real_switch_form_chain` | v0.3.0 | v0.4.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 落英缤纷⇄晚樱之意（10040351/52）：己方式神复活→按复活者基础力量次数打敌方 |
| `tests/test_pack04_mech.py:3346 `test_real_bond_include_player` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 落英缤纷（10040351）羁绊"己方受伤角色"含牌手（维护者答复定案）： |
| `tests/test_pack04_mech.py:3358 `test_real_invocations_loaded` | v0.3.0 | v0.4.1 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 三张灵咒定义入库：字段与 text（逐字 = card_data_raw.md）校验；环境解析 |
| `tests/test_pack04_mech.py:3376 `test_real_invocations_pack04_new_loaded` | v0.3.0 | v0.5.2 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 梦魇（06_shimengmo）与鬼斩三灵咒（09_guiqie）入库：字段与 text |
| `tests/test_pack04_mech.py:3412 `test_real_invocation_damage_reduce` | v0.3.0 | v0.5.2 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 鸮之守护在扣减生命前减伤：护甲先按原伤害量吸收，破甲先按原伤害量增幅。 |
| `tests/test_pack04_mech.py:3432 `test_real_coffin_entity_loaded` | v0.3.0 | v0.6.0 | feat(04包): 灵咒实体化+yaml化，跳跳哥哥/薰/大岳丸全卡落地；fix(数据): 山兔/书翁版本日期占位修正（构筑缺失） | 棺材占位实体（10040299）入库：kind=transform 不能攻击 0/3、coffin_assault |
| `tests/test_pack04_mech.py:3451 `test_real_clue_self_trigger` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 线索·休憩（10040462，定案(6)）：线索也是委托牌（subtype=quest）；"使用牌时" |
| `tests/test_pack04_mech.py:3464 `test_real_clue_damage_choose_target` | v0.3.0 | v0.4.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 线索·判明（10040466，定案(6)）：主动使用时选择合法目标（双方任一角色）—— |
| `tests/test_pack04_mech.py:3475 `test_real_assault_defeated_gate` | v0.3.0 | v0.5.2 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 飘零之舞（10040308，定案(2)）：出击目标含气绝者按樱花妖门控——己方气绝 |
| `tests/test_pack04_mech.py:3502 `test_real_raw_text_updates` | v0.5.2 | v0.6.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |
| `tests/test_pack04_mech.py:3518 `test_real_piercing_invocation_combat_without_conditional_fast` | v0.5.2 | v0.6.0 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 20200928 麓鸣·穿自带贯通并结附灵咒；已有场上灵咒也不触发旧增强瞬发。 |
| `tests/test_pack04_mech.py:3534 `test_real_invocation_barrier_active_and_response` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | 覆土之术主动/响应均授予一次性屏障：首次伤害归零并消耗，第二次正常受伤。 |
| `tests/test_pack04_mech.py:3562 `test_real_battle_immunity_requires_preexisting_invocation` | v0.3.0 | v0.5.2 | fix(对局): 修正运势交互与全卡版本数据 | 麓鸣·袭：本牌结附的灵咒不令增强自满足；使用前已有灵咒才免疫反击。 |
| `tests/test_pack04_mech.py:3579 `test_parallel_wave_conversions_share_visual_groups` | v0.4.0 | v0.4.0 | fix(对战): 修正结算动画与卡牌实例回手 | 樱吹雪每波伤害/治疗及气绝倒计时转化均为同组并行动画。 |
| `tests/test_pack04_mech.py:3606 `test_parallel_aoe_stat_changes_share_visual_group` | v0.4.0 | v0.6.0 | fix(对战): 修正结算动画与卡牌实例回手 | 蜃楼观光的力量/生命与全部己方式神在同一组同步刷新。 |

## tests/test_pack05_coin_deck_luck.py（15 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_pack05_coin_deck_luck.py:39 `test_auto_use_hand_limit_after_each_and_tag_ledger` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 手牌自动使用按 hand_seq 至多 N 张，每张后执行通用子步骤并计入 tag 账本。 |
| `tests/test_pack05_coin_deck_luck.py:62 `test_auto_use_returned_original_does_not_repeat` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 硬币运势成功回原实例时，限量自动使用仍只处理开局的每张手牌一次。 |
| `tests/test_pack05_coin_deck_luck.py:80 `test_card_aura_turn_use_limit_counts_manual_and_auto` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 每回合首次同名 tag 卡牌免火；自动使用同样占用这个名额。 |
| `tests/test_pack05_coin_deck_luck.py:114 `test_card_use_dynamic_value_and_condition` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 战斗增强数值与骗局类条件读取同一本回合 tag 使用账本。 |
| `tests/test_pack05_coin_deck_luck.py:139 `test_luck_add_turn_stacks_caps_and_total_uses_final_dice` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 占卜后修正可叠加且封顶 6；历史和累计条件只读修正后的最终有效骰点。 |
| `tests/test_pack05_coin_deck_luck.py:165 `test_luck_failure_retarget_can_include_original` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 乱流失败分支将原攻击者改随机攻击敌方角色，随机池可包含原目标。 |
| `tests/test_pack05_coin_deck_luck.py:185 `test_deck_top_condition_move_and_reveal_memo` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 牌库顶归属条件、置顶底与展示等级暂存可组合成基础能力和大河之歌。 |
| `tests/test_pack05_coin_deck_luck.py:212 `test_drawn_turn_conditional_keywords` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 抽到回合是实例状态；同名牌只有本回合实际抽到的实例获得条件关键字。 |
| `tests/test_pack05_coin_deck_luck.py:232 `test_first_drawn_belonging_card_attacks_with_immunity` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 本回合首张抽到己方式神牌时自动攻击，本次免疫战斗伤害。 |
| `tests/test_pack05_coin_deck_luck.py:254 `test_last_drawn_belongs_to_controls_extra_attack` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 抽 1 后的额外攻击以刚抽牌归属为条件，非本式神牌不触发。 |
| `tests/test_pack05_coin_deck_luck.py:275 `test_form_event_return_to_deck_adds_permanent_form_mods` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 任意形态离场均可把事件中的原实例回库，并强化之后装配的同名形态。 |
| `tests/test_pack05_coin_deck_luck.py:303 `test_defeat_draw_revive_and_conditional_reattach` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 气绝离场时抽 1、复活；刚抽到本式神牌则墓地原形态重新结附。 |
| `tests/test_pack05_coin_deck_luck.py:330 `test_damage_response_auto_coin_and_immunity` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 受伤监听可在同一即时窗口自动用手牌硬币并免疫该次伤害。 |
| `tests/test_pack05_coin_deck_luck.py:355 `test_deck_top_not_belongs_to_requires_foreign_nonempty_card` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 基础能力的“非本式神牌”条件在命中、未命中与空库时分别求值。 |
| `tests/test_pack05_coin_deck_luck.py:370 `test_card_aura_grants_response_with_original_coin_effect` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 卡牌光环可授予响应块；响应付费/名额与原硬币运势回手均走正常管线。 |

## tests/test_pack05_deck_play_and_bond.py（14 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_pack05_deck_play_and_bond.py:183 `test_deck_top_combat_auto_use_is_free_on_either_battle_side` | v0.6.0 |  | feat(吉运缘结): 实现牌库顶使用与缘结机制 | （无 docstring） |
| `tests/test_pack05_deck_play_and_bond.py:214 `test_deck_top_combat_auto_use_after_attack` | v0.6.0 |  | feat(吉运缘结): 实现牌库顶使用与缘结机制 | 攻击后自动使用战斗牌免费，并核对双方鬼火/出击次数及事件顺序。 |
| `tests/test_pack05_deck_play_and_bond.py:234 `test_deck_top_combat_chain_inserts_into_current_battle` | v0.8.0 | v0.8.0 | feat(吉运缘结): 完善卡图与觉醒及牌库顶结算 | 恶戏攻击时连续鬼袭只强化该战斗，不增加战斗段数且自动使用均免费。 |
| `tests/test_pack05_deck_play_and_bond.py:255 `test_divine_turn_grants_conditional_fast` | v0.6.0 | v0.8.0 | feat(吉运缘结): 实现牌库顶使用与缘结机制 | （无 docstring） |
| `tests/test_pack05_deck_play_and_bond.py:272 `test_bond_draw_heals_corresponding_shikigami_and_player` | v0.6.0 |  | feat(吉运缘结): 实现牌库顶使用与缘结机制 | （无 docstring） |
| `tests/test_pack05_deck_play_and_bond.py:286 `test_bond_effect_repeats_after_source_defeated_and_despawned` | v0.6.0 | v0.8.0 | feat(吉运缘结): 实现牌库顶使用与缘结机制 | （无 docstring） |
| `tests/test_pack05_deck_play_and_bond.py:305 `test_bond_repetition_is_atomic_before_delayed_heal_listeners` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | 觉醒缘结神的双次治疗属于同一效果，青坊主在治疗全部结束后逐个触发。 |
| `tests/test_pack05_deck_play_and_bond.py:325 `test_linked_conditional_aura_refreshes_between_delayed_damage` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 觉醒人面树与蛮勇剑豪的联动在青坊主两次延时伤害之间完成刷新。 |
| `tests/test_pack05_deck_play_and_bond.py:376 `test_bond_repetition_preserves_form_once_per_turn` | v0.6.0 | v0.8.0 | feat(吉运缘结): 实现牌库顶使用与缘结机制 | （无 docstring） |
| `tests/test_pack05_deck_play_and_bond.py:391 `test_bond_draw_trigger_precedes_nested_form_draw` | v0.8.0 |  | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_pack05_deck_play_and_bond.py:411 `test_bond_form_revives_or_buffs_corresponding_shikigami` | v0.6.0 |  | feat(吉运缘结): 实现牌库顶使用与缘结机制 | 缘结治疗按目标状态复活或增益，并核对永久/临时修正边界。 |
| `tests/test_pack05_deck_play_and_bond.py:429 `test_deck_invocation_field_bonus_is_opt_in_and_stacks` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现牌库顶使用与缘结机制 | （无 docstring） |
| `tests/test_pack05_deck_play_and_bond.py:440 `test_hand_invocation_path_does_not_read_deck_field_bonus` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现牌库顶使用与缘结机制 | 都要在一起的手牌结附不读绯色花月的牌库结附加成。 |
| `tests/test_pack05_deck_play_and_bond.py:454 `test_draw_with_invocation_selects_random_bonded_card` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现牌库顶使用与缘结机制 | （无 docstring） |

## tests/test_pack05_final_data.py（44 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_pack05_final_data.py:112 `test_release_date_boundary` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:126 `test_first_player_damage_divines_once_per_turn` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:139 `test_deck_top_combat_auto_uses_real_card_on_either_side` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:158 `test_draw_then_choose_hand_card_to_deck_top` | v0.6.0 |  | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:173 `test_divine_turn_grants_combat_fast` | v0.6.0 |  | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:184 `test_hand_to_deck_top_triggers_after_attack_auto_use` | v0.8.0 | v0.8.0 | feat(吉运缘结): 完善卡图与觉醒及牌库顶结算 | 换面置顶恶戏后，本次攻击后仍展示并免费自动使用恶戏追加一段攻击。 |
| `tests/test_pack05_final_data.py:206 `test_divine_during_combat_preserves_after_attack_auto_use` | v0.8.0 | v0.8.0 | feat(吉运缘结): 完善卡图与觉醒及牌库顶结算 | 战斗伤害触发占卜，置恶戏于牌顶并完成占卜后仍结算攻击后自动使用。 |
| `tests/test_pack05_final_data.py:232 `test_awaken_haste_consistently_refreshes_on_ability_entry` | v0.8.0 | v0.8.2 | feat(吉运缘结): 完善卡图与觉醒及牌库顶结算 | 觉醒迅捷均为可跨回合保留的一次性迅捷，消耗后由复活刷新。 |
| `tests/test_pack05_final_data.py:263 `test_awaken_haste_refreshes_on_effect_revive` | v0.8.2 | v0.8.2 | fix(版本): 完成 0.8.2 对局交互与日志修正 | 觉醒迅捷在桃华灼灼等效果复活时同样重新进场，不限倒计时自然复活。 |
| `tests/test_pack05_final_data.py:279 `test_returned_combat_card_accumulates_power` | v0.6.0 | v0.8.2 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:292 `test_awaken_replaces_base_and_grants_haste` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:304 `test_combat_generates_five_deck_top_copies` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:310 `test_form_critical_doubles_real_damage` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:319 `test_turn_end_attaches_bond_to_deck` | v0.6.0 |  | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:327 `test_bond_form_draws_only_once_per_turn` | v0.6.0 |  | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:337 `test_bond_field_adds_one_attachment_per_copy` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:347 `test_traveler_attaches_three_then_draws_bonded_card` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:357 `test_bond_form_gains_one_orb_per_turn` | v0.6.0 |  | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:367 `test_inspire_and_prior_bond_targets_gain_turn_keywords` | v0.6.0 |  | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:380 `test_bond_target_restores_defeat_origin` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修复终审缘结与监听回归 | 幽魂经 defeat_origin 映射原座次，对应牌仍可触发神赐良缘复活。 |
| `tests/test_pack05_final_data.py:397 `test_bond_target_tracks_switched_white_and_delayed_grant` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修复终审缘结与监听回归 | 真实切换白经 transform_owner 接收对应牌效果，月下花监听正常登记。 |
| `tests/test_pack05_final_data.py:411 `test_bond_without_corresponding_shikigami_still_completes_draw` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修复终审缘结与监听回归 | 牌无所属座次时只跳过对应式神目标与月下花登记，抽牌和牌手治疗照常。 |
| `tests/test_pack05_final_data.py:424 `test_defeated_exists_uses_revivable_pool` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修复终审缘结与监听回归 | 只有不可复活的觉醒幽魂时，惊鸿之舞的复活分支不进入随机池。 |
| `tests/test_pack05_final_data.py:450 `test_hand_bonds_return_to_deck_then_draw_three` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:462 `test_hand_bond_return_preserves_prebonded_card_uid` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正专用牌、回库与形态生命周期 | （无 docstring） |
| `tests/test_pack05_final_data.py:479 `test_awakened_bond_attaches_two_and_repeats_healing` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:494 `test_energy_defeat_switches_only_when_affordable` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:507 `test_white_countdown_restores_black_and_counts` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:519 `test_pierce_burst_combat_ignores_armor_and_barrier` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:534 `test_white_only_spell_switches_and_attacks_with_immunity` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:549 `test_white_dedicated_cards_reject_black_and_allow_white` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正专用牌、回库与形态生命周期 | （无 docstring） |
| `tests/test_pack05_final_data.py:563 `test_form_damage_grants_energy_for_shikigami_and_player` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:573 `test_burst_hunt_combat_can_target_bench` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:585 `test_awaken_renames_all_copies_and_switch_cost` | v0.6.0 | v0.8.0 | feat(平衡性): 补录 2021 年版本改动 | （无 docstring） |
| `tests/test_pack05_final_data.py:601 `test_awaken_stats_stay_with_switch_origin` | v0.8.0 | v0.8.0 | feat(吉运缘结): 完善卡图与觉醒及牌库顶结算 | 觉醒结算中黑气绝切白：永久身材仍落入黑快照，不错误增强白。 |
| `tests/test_pack05_final_data.py:626 `test_reverse_switch_awaken_stats_stay_with_counterpart` | v0.8.0 | v0.8.0 | feat(吉运缘结): 完善卡图与觉醒及牌库顶结算 | 白觉醒结算中气绝还原黑：能力替换与永久身材仍归白快照。 |
| `tests/test_pack05_final_data.py:652 `test_effect_switch_sets_countdown_buffs_and_attacks` | v0.6.0 | v0.8.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:662 `test_reuse_scales_with_prior_uses_and_countdown_switches` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:676 `test_player_aura_source_scope_preserves_legacy_and_form_self` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修复终审缘结与监听回归 | 旧 game 监听的伤害仍无来源；form 监听的 self 在双方回合切白并给甲。 |
| `tests/test_pack05_final_data.py:707 `test_turn_end_form_switches_and_grants_energy_shield` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |
| `tests/test_pack05_final_data.py:721 `test_form_aura_does_not_stack_when_replaced` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正专用牌、回库与形态生命周期 | （无 docstring） |
| `tests/test_pack05_final_data.py:734 `test_form_aura_stops_after_white_defeat` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正专用牌、回库与形态生命周期 | （无 docstring） |
| `tests/test_pack05_final_data.py:753 `test_form_aura_stops_after_effect_switch_discards_form` | v0.6.0 | v0.6.0 | fix(吉运缘结): 清理效果切黑的形态监听 | （无 docstring） |
| `tests/test_pack05_final_data.py:772 `test_awakened_white_auto_soul_hunt_inherits_damage_amount` | v0.6.0 | v0.6.0 | feat(吉运缘结): 完成末批式神数据与机制文本 | （无 docstring） |

## tests/test_pack05_interactions.py（13 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_pack05_interactions.py:83 `test_defeated_actionable_uses_original_cards_and_assaults` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正跨卡互动与即时改目标 | （无 docstring） |
| `tests/test_pack05_interactions.py:99 `test_defeated_actionable_is_not_normal_target_and_cannot_block_projectile` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正跨卡互动与即时改目标 | （无 docstring） |
| `tests/test_pack05_interactions.py:111 `test_awakened_defeated_actionable_is_not_revive_target` | v0.6.0 | v0.8.0 | fix(吉运缘结): 修正跨卡互动与即时改目标 | （无 docstring） |
| `tests/test_pack05_interactions.py:129 `test_awaken_stats_apply_to_defeated_actionable_form` | v0.8.0 | v0.8.0 | feat(吉运缘结): 完善卡图与觉醒及牌库顶结算 | 觉醒先使自己气绝，永久身材随后结算到同座次的幽魂而非原式神快照。 |
| `tests/test_pack05_interactions.py:142 `test_curse_triggers_when_drawn_card_burns_over_hand_cap` | v0.6.0 | v0.8.0 | fix(吉运缘结): 修正跨卡互动与即时改目标 | （无 docstring） |
| `tests/test_pack05_interactions.py:161 `test_zero_orb_invocation_requires_actual_draw_not_placement` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正跨卡互动与即时改目标 | （无 docstring） |
| `tests/test_pack05_interactions.py:178 `test_zero_orb_invocation_is_consumed_by_already_free_play` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正跨卡互动与即时改目标 | （无 docstring） |
| `tests/test_pack05_interactions.py:196 `test_replacing_form_does_not_apply_its_own_leave_buff` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正跨卡互动与即时改目标 | （无 docstring） |
| `tests/test_pack05_interactions.py:213 `test_divine_not_opened_outside_controller_turn` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正跨卡互动与即时改目标 | （无 docstring） |
| `tests/test_pack05_interactions.py:225 `test_hunt_any_target_excludes_enemy_player_but_allows_friendly` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正跨卡互动与即时改目标 | （无 docstring） |
| `tests/test_pack05_interactions.py:246 `test_stacked_retarget_rolls_immediately_and_applies_in_order` | v0.6.0 | v0.6.1 | fix(吉运缘结): 修正跨卡互动与即时改目标 | （无 docstring） |
| `tests/test_pack05_interactions.py:271 `test_divine_then_multi_draw_enters_top_card_first` | v0.6.1 | v0.6.1 | fix(对局): 修正交互时序、多抽顺序与灵咒卡面 | 瞥视未来占卜置顶的牌必须是随后抽两张中的第一张。 |
| `tests/test_pack05_interactions.py:287 `test_invocation_clear_visual_follows_trigger_at_full_health` | v0.6.0 | v0.6.1 | fix(对局): 修正调度交互与牌库动画结算 | （无 docstring） |

## tests/test_pack05_mechanisms.py（8 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_pack05_mechanisms.py:26 `test_conditional_hunt_target_matches_runtime_state` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_pack05_mechanisms.py:63 `test_battle_power_cleanup_does_not_touch_replacement` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_pack05_mechanisms.py:83 `test_combat_reuse_requires_new_defeat_and_reapplies_card` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_pack05_mechanisms.py:109 `test_combat_reuse_does_not_trigger_when_already_defeated` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_pack05_mechanisms.py:122 `test_effect_revive_restores_defeat_origin` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_pack05_mechanisms.py:141 `test_no_revive_blocks_effect_revive_before_origin_restore` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_pack05_mechanisms.py:162 `test_spell_piercing_overflow_reaches_player` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |
| `tests/test_pack05_mechanisms.py:182 `test_field_invocation_attachment_independent_of_source_survival` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |

## tests/test_pack05_new_cards.py（32 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_pack05_new_cards.py:80 `test_upgrade_generates_real_coin` | v0.6.0 |  | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:88 `test_opening_and_defeated_upgrade_generate_coin` |  |  | fix(版本): 优化构筑加载并修正 0.8.3 回归 | 开局自动升级与气绝时 0 升 1 均触发铁鼠能力。 |
| `tests/test_pack05_new_cards.py:104 `test_coin_fast_and_original_instance_return_on_success` | v0.6.0 |  | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:122 `test_combat_damage_to_player_generates_coin` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:133 `test_coin_form_direct_attacks_only_once_per_turn` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:146 `test_coin_empowers_hand_combat_and_immunity` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:164 `test_damage_form_coin_response_immunizes_and_returns` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:184 `test_coin_grants_hand_combat_lethal` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:200 `test_coin_form_gain_is_temporary_until_defeat` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | 钱多不压身未写“永久”，沿用获得身材至气绝清除的通用口径。 |
| `tests/test_pack05_new_cards.py:217 `test_windfall_uses_first_three_coins_and_projects_after_each` | v0.6.0 |  | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:232 `test_awakened_first_coin_is_free_without_using_natural_fast` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:249 `test_awakened_coin_use_grants_turn_power_and_haste` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:267 `test_base_luck_success_divines_only_once_per_turn` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:282 `test_divine_three_then_draw` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:294 `test_water_bolt_fragile_then_luck_damage` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:307 `test_divine_form_dice_bonus_stacks_and_caps_at_six` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:326 `test_summer_form_lifesteal_on_either_battle_side` | v0.6.0 | v0.6.1 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:347 `test_awakened_luck_success_divines_and_draws` | v0.6.0 | v0.6.1 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:360 `test_river_song_reveals_top_and_damages_all_by_level` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:371 `test_turbulence_failed_roll_retargets_including_original` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:390 `test_dice_total_thresholds_stack_form_enhancements` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:407 `test_base_turn_start_moves_foreign_top_to_bottom` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:417 `test_awakened_turn_start_has_both_deck_top_branches` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:436 `test_first_draw_form_attacks_with_immunity_only_for_own_card` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:458 `test_drawn_combat_fast_allows_zero_orb_play` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:477 `test_guide_returns_original_and_buffs_future_copies_globally` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:495 `test_drawn_form_unyielding_prevents_lethal_damage` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:511 `test_drawn_hunt_combat_lethal_defeats_high_health_target` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:525 `test_shackle_player_damage_draws_and_extra_attacks_for_own_card` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:537 `test_shackle_foreign_draw_does_not_extra_attack` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:549 `test_moon_cloth_revives_and_reattaches_original_for_own_draw` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |
| `tests/test_pack05_new_cards.py:565 `test_moon_cloth_revives_without_reattach_for_foreign_draw` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现铁鼠河童鬼童丸并完善调度详情 | （无 docstring） |

## tests/test_pack05_switch_shikigami.py（13 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_pack05_switch_shikigami.py:125 `test_energy_defeat_switch_spends_energy_and_accounts_one_kill` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现鬼使黑白双向切换 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:144 `test_energy_defeat_without_enough_energy_is_normal_defeat` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现鬼使黑白双向切换 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:161 `test_awakened_energy_defeat_switch_costs_one` | v0.6.0 | v0.8.0 | feat(吉运缘结): 实现鬼使黑白双向切换 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:176 `test_white_defeat_restores_defeated_black_without_switch_back_count` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现鬼使黑白双向切换 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:196 `test_switch_snapshots_preserve_white_permanents_and_share_status` | v0.6.0 | v0.8.1 | feat(吉运缘结): 实现鬼使黑白双向切换 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:244 `test_white_allows_only_dedicated_original_cards` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现鬼使黑白双向切换 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:269 `test_reuse_after_attack_scales_with_prior_uses_and_countdown_switches` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现鬼使黑白双向切换 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:289 `test_turn_end_switch_grants_current_energy_shield_even_as_white` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现鬼使黑白双向切换 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:309 `test_game_card_transform_covers_zones_and_future_generation` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现鬼使黑白双向切换 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:335 `test_countdown_switch_back_clears_dying_after_real_lethal_damage` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正切换气绝与复制边界 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:356 `test_energy_switch_records_battle_defeat_and_clears_card_power` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正切换气绝与复制边界 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:386 `test_normal_transform_does_not_allow_white_dedicated_cards` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正切换气绝与复制边界 | （无 docstring） |
| `tests/test_pack05_switch_shikigami.py:398 `test_reuse_stops_when_attacker_dies_during_first_copy` | v0.6.0 | v0.6.0 | fix(吉运缘结): 修正切换气绝与复制边界 | （无 docstring） |

## tests/test_pack06_data.py（73 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_pack06_data.py:75 `test_combat_damage_projectile_base_and_awakened` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:89 `test_enter_combat_then_forced_attack` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:98 `test_enrage_on_spell_and_turn_delayed_damage` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:117 `test_player_combat_redirect_then_damage_reduction` | v0.8.0 |  | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:146 `test_other_friendly_character_damage_redirect` | v0.8.0 |  | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:162 `test_damage_taken_threshold_snapshot_tiers` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:183 `test_defeat_revive_invocation_and_awaken_attack` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:197 `test_invocation_count_combat_and_form_snapshots` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:208 `test_turn_end_detach_and_combat_ally_defeat` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:241 `test_response_defeat_revive_followup_immunity` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:261 `test_pre_battle_attack_real_combat_card` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:272 `test_no_revive_play_gate_and_rebirth_sequence` | v0.8.0 |  | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:295 `test_second_faction_card_before_play_and_awaken` | v0.8.0 | v0.8.1 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:313 `test_awakened_faction_aura_follows_revive_and_faction` | v0.8.0 | v0.8.1 | fix(四相琉璃): 将领主觉醒身材改为持续光环 | （无 docstring） |
| `tests/test_pack06_data.py:353 `test_assault_boost_transfer_to_combat_card` | v0.8.0 | v0.8.1 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:368 `test_power_threshold_aura_and_all_faction_hunt` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:387 `test_field_entry_and_turn_start_stat_maximum` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:413 `test_other_alive_faction_form_snapshot` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:426 `test_faction_alive_count_basic_boost` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:437 `test_form_snapshot_stats_and_keywords_include_defeated` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:462 `test_other_faction_card_played_and_awaken` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:476 `test_combat_heal_overheal_power` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:485 `test_choice_method_heal_and_field_pick` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:508 `test_combat_damage_fragile_and_self_shield` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:523 `test_revive_move_all_faction_bonus` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:536 `test_stackable_game_aura_permanent_faction_buffs` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | （无 docstring） |
| `tests/test_pack06_data.py:551 `test_form_full_heal_on_both_turn_ends` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 心经真实 YAML：结附后在己方与敌方回合结束均恢复全部生命。 |
| `tests/test_pack06_data.py:565 `test_other_faction_card_played_power_and_awakened_aura` | v0.8.0 |  | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 净琉璃基础/觉醒在使用其他苍叶牌后获得本回合力量，觉醒光环持续修饰其他苍叶。 |
| `tests/test_pack06_data.py:584 `test_hand_luck_enhance_dedupes_current_keywords` | v0.8.0 |  | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 明澈每张手牌独立增强；外来关键词从当前池剔除，池空仍逐次增加力量。 |
| `tests/test_pack06_data.py:618 `test_conditional_effect_damage_and_piercing` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 启示全苍叶时同一段效果伤害由 3 增至 4 并贯通，非全苍叶不贯通。 |
| `tests/test_pack06_data.py:641 `test_other_alive_faction_power_only_form_snapshot` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 无染/画境苏生仅按其他未气绝同派系式神数量固化力量，生命保持各自白字。 |
| `tests/test_pack06_data.py:654 `test_field_damage_boost_any_kind_and_both_players` | v0.8.0 |  | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 琉璃光境只看当前来源为己方苍叶式神，任意伤害类型与双方牌手均 +1。 |
| `tests/test_pack06_data.py:687 `test_countdown_luck_reduction_and_direct_attack` | v0.8.0 |  | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 双生运势成功减倒计时；归零攻击带一次性直击，越过敌方战斗区。 |
| `tests/test_pack06_data.py:708 `test_countdown_resets_before_zero_effect` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 原版顺序：双生归零块发起攻击前，倒计时已经重置并刷新为 3。 |
| `tests/test_pack06_data.py:726 `test_countdown_reentry_loop_is_capped` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 原版先重置顺序下，双生 + 萌即正义 + 三乱流仍须在专限处安全终止。 |
| `tests/test_pack06_data.py:752 `test_continuous_direct_grant_survives_attack` | v0.8.0 |  | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 暗羽授予所有己方式神持续直击，攻击后不移除，也不攻击交战式神。 |
| `tests/test_pack06_data.py:767 `test_random_order_effect_attacks_then_combat_card` | v0.8.0 |  | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 净琉璃让其他苍叶各攻击一次，本牌来源只执行最后的正常战斗。 |
| `tests/test_pack06_data.py:794 `test_second_faction_card_projectile_precedes_effect_and_awaken` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 樱雪姬基础/觉醒在使用前第二张青岚牌投射 2，早于该牌眩晕；觉醒光环另生效。 |
| `tests/test_pack06_data.py:814 `test_stun_generate_and_token_damage` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 意临眩晕任一式神并生成俱利伽罗丸；衍生牌瞬发且只伤害眩晕敌方式神。 |
| `tests/test_pack06_data.py:834 `test_spell_before_play_energy_and_form_leave_inheritance` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 窥秘之瞳法术使用前充能、回合末支付 4 投射眩晕；形态离场能量保留并继承。 |
| `tests/test_pack06_data.py:857 `test_divine_before_draw_all_faction` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 勾勒全青岚时先挂起占卜 3，作答后才抽两张；其他局面直接抽两张。 |
| `tests/test_pack06_data.py:875 `test_second_faction_card_field_draw_on_both_turns` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 红染之樱只统计控制者每回合青岚牌，双方回合均可在第二张时抽牌且可叠加。 |
| `tests/test_pack06_data.py:895 `test_random_stun_then_destroy_all_stunned` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 写意先随机眩晕一个敌方式神，再消灭双方所有当前眩晕式神。 |
| `tests/test_pack06_data.py:910 `test_field_combat_immunity_and_dynamic_faction_stun` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 山之石雪之雫只在己方回合按当前青岚派系免疫战斗伤害并眩晕受伤角色。 |
| `tests/test_pack06_data.py:935 `test_field_combat_immunity_after_armor_barrier_and_visual_order` | v0.8.0 | v0.8.1 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | 山之石雪之雫走真实免疫：护甲/屏障先结算，免疫呈现随后；屏障未消耗免疫不得残留。 |
| `tests/test_pack06_data.py:988 `test_four_faction_play_methods` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 新生双面/幻化万象/觉醒均须先选四个有色派系方式；只有新生双面再选式神。 |
| `tests/test_pack06_data.py:1017 `test_combat_card_faction_condition_after_response_swap` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 心生七面在响应把牌手换成实际式神后判定：同派系必杀，不同派系免疫反击。 |
| `tests/test_pack06_data.py:1042 `test_combat_card_faction_condition_after_final_retarget` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 心生七面按乱流最终改换目标判定，并把同一目标交给攻击伤害结算。 |
| `tests/test_pack06_data.py:1081 `test_combat_card_condition_does_not_cover_battle_preparation` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 心生七面不覆盖准备步骤：髭切嵌套攻击的反击先正常命中，外层反击才免疫。 |
| `tests/test_pack06_data.py:1099 `test_faction_count_damage_and_friendly_draw` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 自欺旧版为派系种数×2、20210605 为种数+2；禁断之面只统计己方。 |
| `tests/test_pack06_data.py:1119 `test_form_faction_change_effects_and_keyword_lifecycle` | v0.8.0 | v0.8.1 | feat(四相琉璃): 实装面灵气派系切换 | 轮回之面进场不补发；回合开始随机切换，四类事件各授予来源关键词并结算效果。 |
| `tests/test_pack06_data.py:1176 `test_invocation_aura_keyword_removal_preserves_faction_instance` | v0.8.0 | v0.8.0 | fix(界面): 修正关键词账本与动态生命气绝边界 | 灵咒光环与派系来源同名时按实际实例撤销，两种授予顺序后续切换均不残留。 |
| `tests/test_pack06_data.py:1220 `test_faction_aura_health_loss_checks_defeat_without_recursive_refresh` | v0.8.0 | v0.8.0 | fix(界面): 修正关键词账本与动态生命气绝边界 | 动态生命降至不大于 0 时必须气绝；来源气绝与目标改派系均不递归刷新。 |
| `tests/test_pack06_data.py:1244 `test_repeat_recalculates_source_faction_without_intermediate_drain` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 妒心为一个三轮整体：每轮重算同派系存活数、再切换，轮间不排水。 |
| `tests/test_pack06_data.py:1279 `test_repeat_stops_remaining_rounds_when_source_defeated` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装面灵气派系切换 | 妒心首轮切换时面灵气气绝：后续投射与切换均跳过，不在整段中途排水复活。 |
| `tests/test_pack06_data.py:1307 `test_removal_invocation_empty_unique_and_countdown` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | 空移除不结附；实际移除结附唯一饱腹，+2 力量并在两次己方回合开始后移除。 |
| `tests/test_pack06_data.py:1348 `test_combat_strip_shield_uses_final_retarget` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | 剥甲与获甲都落在乱流改换后的实际交战式神，原交战目标不受影响。 |
| `tests/test_pack06_data.py:1377 `test_combat_strip_shield_empty_and_fragile_do_not_attach` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | 零护甲为空移除；破甲在攻击伤害前仍保持原值，二者均不结附饱腹或获得护甲。 |
| `tests/test_pack06_data.py:1405 `test_combat_field_destroy_optional_and_full_chain` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | 无幻境时战斗照常；有幻境时必须作答，所选幻境完整消灭后才记移除。 |
| `tests/test_pack06_data.py:1432 `test_invocation_keyword_aura_is_continuous_self_only` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | 饱腹只让饿鬼本人连续获得迅捷；不消耗光环，也不误删另一来源的迅捷实例。 |
| `tests/test_pack06_data.py:1462 `test_form_entry_conditional_keywords` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | 酒饱饭足仅在使用时持有饱腹才获得本形态的不屈与帷幕。 |
| `tests/test_pack06_data.py:1482 `test_awakened_positive_perm_transfer_target_and_optional` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | 觉醒可选双方其他未气绝正永久增益；只转移正值，空目标正常觉醒且不移除。 |
| `tests/test_pack06_data.py:1517 `test_repeat_deck_removal_type_branches` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | 回味依本次牌顶主类型分别鼓舞、治疗和抽牌；使用前提读饿鬼本人的饱腹。 |
| `tests/test_pack06_data.py:1542 `test_repeat_deck_removal_empty_overwrites_previous_type` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | 回味首轮移除战斗牌后，后两轮空库必须覆盖类型，不得重复旧鼓舞分支。 |
| `tests/test_pack06_data.py:1560 `test_form_entry_removal_accumulation_and_keyword_cap` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | 吞天跨区保留实例，每次进场累加当前总移除数；关键词仅自身历史去重且至多 14 项。 |
| `tests/test_pack06_data.py:1595 `test_friendly_player_damage_ledger_and_turn_conditional_fast` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装阿修罗己方伤害体系 | 浴血只读本半回合的己方伤害；基础能力按受伤事件获得 1 力量。 |
| `tests/test_pack06_data.py:1624 `test_attack_self_damage_form_versions` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装阿修罗己方伤害体系 | 黑暗之子旧版每次攻击自伤；20210605 改为 2/6 且每回合一次。 |
| `tests/test_pack06_data.py:1641 `test_friendly_character_damage_heals_shikigami_and_player` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装阿修罗己方伤害体系 | 无生炼狱分别处理式神与牌手受伤，只恢复己方来源造成的实际伤害。 |
| `tests/test_pack06_data.py:1663 `test_combat_redirect_preserves_source_kind_and_expires` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装阿修罗己方伤害体系 | 征伐先消耗阿修罗护甲，再把保留来源与战斗类型的余量转移给牌手。 |
| `tests/test_pack06_data.py:1697 `test_form_entry_friendly_damage_and_stats` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装阿修罗己方伤害体系 | 狱渊魔神以 6/7 进场并对己方牌手造成 5 点己方伤害。 |
| `tests/test_pack06_data.py:1712 `test_revive_countdown_snapshot_adds_damage_repeats` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装阿修罗己方伤害体系 | 破渊未气绝仍伤害一次；气绝时先快照倒计时，再复活并追加等量次数。 |
| `tests/test_pack06_data.py:1730 `test_awaken_cancel_replaces_combat_damage_before_redirect` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装阿修罗己方伤害体系 | 觉醒取消原战斗伤害并另造非战斗己方伤害；同场征伐不再转移，且每回合一次。 |
| `tests/test_pack06_data.py:1767 `test_all_character_parallel_damage_before_combat` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装阿修罗己方伤害体系 | 无尽业火把双方八个未气绝式神与双方牌手放进同一并行伤害队列。 |

## tests/test_pack06_mechanics.py（57 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_pack06_mechanics.py:15 `test_enraged_only_limits_legal_normal_assaults` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 其他式神在激怒者眩晕时不受限；激怒者恢复后重新限制。 |
| `tests/test_pack06_mechanics.py:29 `test_enraged_clears_after_attack_and_defeat` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 攻击后和气绝时均清除全部类别的激怒状态。 |
| `tests/test_pack06_mechanics.py:57 `test_enraged_does_not_limit_combat_cards_or_effect_attacks` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 激怒只限制常规出击，战斗牌与效果攻击仍可选择其他式神。 |
| `tests/test_pack06_mechanics.py:76 `test_faction_target_filter_and_all_friendly_condition` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 派系过滤适用于选择目标与全体目标；全派系条件按字面包含气绝式神。 |
| `tests/test_pack06_mechanics.py:94 `test_faction_dynamic_count_and_current_stat_sum` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 派系动态数值统一支持数量、当前力量和当前生命，并支持存活及其他口径。 |
| `tests/test_pack06_mechanics.py:127 `test_faction_change_event_permanence_and_random_other` | v0.8.0 |  | feat(引擎): 支持派系变更与来源关键词 | 只有实际改变才发即时事件；临时/永久字段分离，随机另一派系不含旧派系。 |
| `tests/test_pack06_mechanics.py:179 `test_faction_change_same_current_permanence_across_forms` | v0.8.0 | v0.8.0 | feat(引擎): 支持派系变更与来源关键词 | 当前派系相同仍更新永久派系且不发事件，跨形态替换与离场均保持。 |
| `tests/test_pack06_mechanics.py:218 `test_faction_keyword_form_entry_switch_and_leave` | v0.8.0 | v0.8.0 | feat(引擎): 支持派系变更与来源关键词 | 形态进场不补发；切换与离场仅撤销该形态来源的旧关键词实例。 |
| `tests/test_pack06_mechanics.py:275 `test_faction_keyword_consumed_instance_does_not_remove_other_source` | v0.8.0 | v0.8.0 | feat(引擎): 支持派系变更与来源关键词 | 本形态的一次性迅捷消耗后，下次切换不把其他来源的同名实例误删。 |
| `tests/test_pack06_mechanics.py:312 `test_faction_keyword_mixed_turn_haste_consumes_one_source` | v0.8.0 | v0.8.0 | feat(引擎): 支持派系变更与来源关键词 | 派系迅捷与回合迅捷混合时，一次出击只核销实际消耗实例的来源。 |
| `tests/test_pack06_mechanics.py:367 `test_faction_keyword_all_removal_paths_sync_ledger` | v0.8.0 | v0.8.0 | feat(引擎): 支持派系变更与来源关键词 | 通用移除、全量移除与穿刺清屏障均同步来源，后续切换不误删新来源。 |
| `tests/test_pack06_mechanics.py:417 `test_faction_count_damage_draw_and_repeat` | v0.8.0 | v0.8.0 | feat(引擎): 支持派系变更与来源关键词 | 自欺/禁断之面型动态种数只计未气绝式神，并通用于伤害、抽牌与重复次数。 |
| `tests/test_pack06_mechanics.py:457 `test_damage_redirect_preserves_original_shield_but_not_piercing` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 己方牌手战斗伤害转移：牌手护甲先吸收，新事件无贯通且不会再次转移。 |
| `tests/test_pack06_mechanics.py:482 `test_actual_damage_taken_game_ledger_and_snapshot_damage_mod` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 实际受伤本局累计；形态在使用时把 2/6 增伤与贯通固化到卡牌实例。 |
| `tests/test_pack06_mechanics.py:542 `test_invocation_retention_and_owner_card_removal_protection` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 可叠加灵咒气绝保留；其他式神卡牌不能移除，所属式神卡牌可以。 |
| `tests/test_pack06_mechanics.py:569 `test_invocation_threshold_removes_exclusive_cards_from_every_zone` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 五层立即移除所有当前及扩展区域中的专属牌（保留指定 id），并禁止复活。 |
| `tests/test_pack06_mechanics.py:596 `test_invocation_threshold_redafeats_after_base_revive` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 基础能力先复活并结附第五层时，阈值随后再次气绝且不能复活。 |
| `tests/test_pack06_mechanics.py:616 `test_no_revive_blocks_coffin_conversion` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 不能复活的气绝式神不会被死而复生通道替换为棺材。 |
| `tests/test_pack06_mechanics.py:637 `test_rebirth_removal_precedes_revive_and_later_bonuses` | v0.8.0 |  | feat(四相琉璃): 实装前四式神与派系激怒机制 | 向死而生顺序：清九命和禁复活→复活→结附两层→永久身材/迅捷→随机两战斗牌。 |
| `tests/test_pack06_mechanics.py:676 `test_response_revive_followup_attack_has_combat_immunity` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 报复响应被攻击后：若已气绝则复活并额外攻击，该攻击免疫反击伤害。 |
| `tests/test_pack06_mechanics.py:711 `test_response_conditional_combat_power_not_repeated` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 响应插入战斗的条件战力只提取一次，且随战斗结束清理。 |
| `tests/test_pack06_mechanics.py:749 `test_pre_battle_attack_does_not_inherit_card_power` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 前置额外攻击不吃战斗牌力量；攻击者未气绝时原战斗保留该力量。 |
| `tests/test_pack06_mechanics.py:769 `test_pre_battle_attack_target_defeat_skips_original` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 前置攻击击杀原追猎目标后，不再执行原战斗并清理本牌力量。 |
| `tests/test_pack06_mechanics.py:789 `test_pre_battle_attacker_defeat_continues_original_without_card_power` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 前置攻击中即使复活过也算气绝过：原战斗继续，但不享本牌力量。 |
| `tests/test_pack06_mechanics.py:813 `test_faction_play_count_before_effect_and_turn_reset` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 使用前第二张红莲牌（含自己的牌）触发临时增益，回合计数重置。 |
| `tests/test_pack06_mechanics.py:840 `test_assault_boost_fast_condition_negative` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 没有力量、护甲或关键词出击加成时不获得瞬发。 |
| `tests/test_pack06_mechanics.py:852 `test_friendly_other_stat_aura_threshold_count_and_faction` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 同一动态光环支持力量阈值存在性与每个未气绝派系式神计数。 |
| `tests/test_pack06_mechanics.py:885 `test_conditional_stat_aura_converges_after_linked_health_change` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 人面树生命降力后，蛮勇剑豪依赖该力量的条件光环须在同一结算点撤销。 |
| `tests/test_pack06_mechanics.py:909 `test_power_zero_iteration_uses_previous_aura_snapshot` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | 力量覆写分支也必须读取上一轮 overlay，条件光环不得提前稳定到旧值。 |
| `tests/test_pack06_mechanics.py:934 `test_mutually_incompatible_stat_auras_detect_state_cycle` | v0.8.0 | v0.8.0 | feat(DIY): 完善校验工具链并修复结算与动画 | DIY 条件光环互相否定对方时检测状态环，不无限迭代或污染读取快照。 |
| `tests/test_pack06_mechanics.py:965 `test_stat_aura_cycle_detection_includes_noninitial_transient` | v0.8.0 |  | feat(DIY): 完善校验工具链并修复结算与动画 | 状态环检测覆盖长前缀：1→2→3→4→5→4 中的初始状态不属于循环。 |
| `tests/test_pack06_mechanics.py:985 `test_power_eq_health_is_evaluated_after_other_auras_and_power_zero` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 力量=生命最后求值，先叠加其他光环与力量覆写，不能直接读取初始力量。 |
| `tests/test_pack06_mechanics.py:1008 `test_dynamic_lethal_aura_emits_single_defeated_stat_snapshot` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 动态生命上限致死时，后续小卡刷新不得重入并重复记录气绝者快照。 |
| `tests/test_pack06_mechanics.py:1032 `test_friendly_faction_stat_aura_tracks_sources_and_once_key` | v0.8.0 |  | docs(四相琉璃): 同步全卡机制与版本进度 | 同 once_key 按来源独立；来源换座、气绝与复活均正确重算其他同派系式神。 |
| `tests/test_pack06_mechanics.py:1070 `test_heal_overheal_converts_to_power_even_at_full_health` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 本步治疗过量转力量：满血时全额转化，普通治疗事件仍照常发出。 |
| `tests/test_pack06_mechanics.py:1085 `test_keyword_only_assault_boost_is_consumed` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 仅有关键词的出击加成也满足瞬发条件并被夜袭型效果消耗。 |
| `tests/test_pack06_mechanics.py:1103 `test_transformed_defeat_does_not_trigger_original_revive_but_retains_invocation` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 变形物气绝不触发原式神基础复活；还原后的原式神仍保留九命。 |
| `tests/test_pack06_mechanics.py:1127 `test_conditional_mod_exclusive_tier_refreshes_between_generate_and_play` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 怒目档位在生成点获得低档后，达到阈值的使用点应替换为高档而非累加。 |
| `tests/test_pack06_mechanics.py:1169 `test_invocation_threshold_also_exiles_current_form_after_form_leave` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 五层时结附中的专属形态也移除，随后形态离场不会把它重新留在墓地。 |
| `tests/test_pack06_mechanics.py:1191 `test_invocation_count_reduction_uses_owner_card_protection` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 其他式神效果驱动的减量会被拒绝；所属式神自身效果可正常减少九命。 |
| `tests/test_pack06_mechanics.py:1214 `test_form_snapshot_replaces_previous_use_on_same_instance` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 同一形态实例回手再用时覆盖旧实时快照，持久增强不重复也不被覆盖。 |
| `tests/test_pack06_mechanics.py:1250 `test_basic_boost_shield_supports_dynamic_faction_count` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 义盟型鼓舞护甲支持派系数量×2；力量与固定数值路径保持原接口。 |
| `tests/test_pack06_mechanics.py:1272 `test_field_pick_timeout_uses_choice_answer` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 联机超时对当前幻境选择使用 choice，而非把复合选项误作 uid。 |
| `tests/test_pack06_mechanics.py:1284 `test_enraged_clears_when_initiative_kill_ends_battle_early` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 先攻致死且无贯通会提前终止战斗，仍属于攻击后并清除全部激怒。 |
| `tests/test_pack06_mechanics.py:1300 `test_cancelled_attack_does_not_clear_enraged` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 攻击在宣言阶段被取消时不进入攻击后，激怒保留。 |
| `tests/test_pack06_mechanics.py:1317 `test_field_choice_excludes_enemy_veil_by_candidate_owner` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装前四式神与派系激怒机制 | 双方幻境取对象选择按候选所属方过滤敌方帷幕，而非只看 side 参数。 |
| `tests/test_pack06_mechanics.py:1338 `test_faction_relation_and_event_endpoint_factions` | v0.8.0 | v0.8.0 | feat(引擎): 增加派系伤害时点与倍率修正 | 事件来源/受伤者派系按当前式神派系读取；关系任一端为牌手即不成立。 |
| `tests/test_pack06_mechanics.py:1374 `test_actual_removal_shield_only_and_ledger` | v0.8.0 | v0.8.0 | feat(引擎): 统一实际移除事件与增益转移 | 仅正护甲的实际移除计入一次；零护甲与破甲均不触发，动态值读取累计次数。 |
| `tests/test_pack06_mechanics.py:1415 `test_actual_removal_form_runs_leave_chain` | v0.8.0 | v0.8.0 | feat(引擎): 统一实际移除事件与增益转移 | 无形态为空操作；实际移除形态先走完整离场能力，再计一次移除。 |
| `tests/test_pack06_mechanics.py:1449 `test_actual_removal_field_runs_full_destroy_chain` | v0.8.0 | v0.8.0 | feat(引擎): 统一实际移除事件与增益转移 | 无合法幻境不记账；显式移除完整触发消灭前后事件与消灭前能力。 |
| `tests/test_pack06_mechanics.py:1482 `test_damage_defeat_does_not_count_as_actual_removal` | v0.8.0 | v0.8.0 | feat(引擎): 统一实际移除事件与增益转移 | 普通伤害造成气绝不是移除，不触发事件或累计账本。 |
| `tests/test_pack06_mechanics.py:1498 `test_positive_perm_gain_filter_and_transfer` | v0.8.0 | v0.8.0 | feat(引擎): 统一实际移除事件与增益转移 | 觉醒型双方目标排除自身、气绝及 0/0；正增益分别转移且每个目标只记一次。 |
| `tests/test_pack06_mechanics.py:1553 `test_actual_removal_deck_type_memo_overwrites_empty_result` | v0.8.0 | v0.8.0 | feat(引擎): 统一实际移除事件与增益转移 | 同一效果连续磨牌时，空库覆盖上一轮类型；后续类型条件不得复用旧 memo。 |
| `tests/test_pack06_mechanics.py:1584 `test_form_snapshot_accumulate_preserves_previous_instance_bonus` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装净琉璃御前与樱雪姬 | accumulate=True 回手再用时累加本次动态快照；默认覆盖模式由既有测试守护。 |
| `tests/test_pack06_mechanics.py:1614 `test_invocation_aura_holder_target_self` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | friendly_invocation 的 holder=self 只强化光环持有者，其他同灵咒己方式神不受影响。 |
| `tests/test_pack06_mechanics.py:1635 `test_repeat_count_uses_actual_removal_ledger` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | repeat 的 removal_count 与身材动态值共用同一来源式神本局实际移除次数。 |
| `tests/test_pack06_mechanics.py:1652 `test_play_condition_holder_has_invocation_uses_card_owner` | v0.8.0 | v0.8.0 | feat(四相琉璃): 实装饿鬼移除与饱腹机制 | play_condition 的 holder 是卡牌所属式神，而非任意己方结附者。 |

## tests/test_quest.py（23 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_quest.py:41 `test_quest_ledger_counts` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 账本记账点：使用牌数/形态牌/委托牌/抽牌/出击/攻击/伤害/非战斗伤害。 |
| `tests/test_quest.py:75 `test_quest_ledger_offdeck_play` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 阵容套牌以外口径（定案(5)）：同名牌不在本局卡组（deck_names）的使用才计 |
| `tests/test_quest.py:93 `test_quest_ledger_enemy_defeat_and_revive` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 敌式神气绝/己方复活账本：按归属方记账（shareable=False 不吃多事多忙扩域）。 |
| `tests/test_quest.py:114 `test_quest_ledger_shared_by_quest_enemy_form` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 多事多忙（quest_enemy）：对方有在场形态含该标记时，己方行为同时计入对方账本。 |
| `tests/test_quest.py:142 `test_quest_play_counts_response` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | '使用了四张牌'类 play 账本不限主动使用（定案(3)）：响应使用同计。 |
| `tests/test_quest.py:158 `test_quest_regen_when_sanmu_defeated` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 三目基础/觉醒能力气绝时整体失效（裁决(11)，推翻早先定案(3)）：紧急委托 |
| `tests/test_quest.py:180 `test_quest_play_condition_gate` | v0.3.0 | v0.4.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | quest_count_ge 使用前提：未达不可用、达成可用、quest_done 视为达成。 |
| `tests/test_quest.py:200 `test_quest_round_count_gate` | v0.3.0 | v0.4.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | round 账本（今日委托·柒"还需N回合可用"，定案(5)）：己方回合开始 +1； |
| `tests/test_quest.py:234 `test_quest_step_condition` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 增强步级条件（蜃楼观光口径）：quest_count_ge 不满足则跳过该步。 |
| `tests/test_quest.py:255 `test_quest_complete_single_marks_directly` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | quest_complete（委托整理）：手牌唯一未完成的紧急委托直接标记，不挂起交互。 |
| `tests/test_quest.py:267 `test_quest_complete_pick_choice` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | quest_complete 多候选：挂起 quest_complete_pick，choose uid 作答标记并续跑。 |
| `tests/test_quest.py:289 `test_quest_deadline_aura` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 休暇口径：己方回合结束时复活（friendly_defeated 限定式神）+ 随机完成紧急委托。 |
| `tests/test_quest.py:327 `test_multi_strike_extra_strikes` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | multi_strike：交战阶段后追加段数依次单独结算；反击只一段且被全类别免疫； |
| `tests/test_quest.py:342 `test_multi_strike_stops_without_piercing` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | multi_strike：被攻击者气绝且无贯通时后续段终止。 |
| `tests/test_quest.py:354 `test_battle_immunity_all_not_outside_battle` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | battle_immunity kind=all：仅战斗作用域——战斗外的效果伤害不免疫。 |
| `tests/test_quest.py:373 `test_weekday_quest_replaced_in_deck` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 日常委托每日替换：构筑进牌库时按当日星期替换为对应'今日委托'（生成口径）。 |
| `tests/test_quest.py:387 `test_weekday_quest_replaced_on_generate` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 日常委托每日替换：对局中经 generate 生成时同样按当日星期替换。 |
| `tests/test_quest.py:400 `test_sanmu_game_start_urgent_quest` | v0.3.0 | v0.3.0 | feat(04包): 御馔津/巫蛊师全卡落地+三协战子卡，按0928正式服数据修正——薰改攻击账本last_attacker、释煞阵重写（击杀倒计时-1）、樱吹雪分池重复至多1次、觉醒人面树每回合回血；删on_before_card_played事件/holder_countdown键；符咒爆能转化/蛊蚀机制（critical/talisman/cast_ledger/inv_*系列op） | 三目基础能力'游戏开始时'（定案(3)）：0 级未入场也触发，且早于先手首个回合 |
| `tests/test_quest.py:413 `test_pick_generate_unique` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | pick_generate：多候选挂起交互选择；unique_ext 记账剔除本局已获得者。 |
| `tests/test_quest.py:440 `test_quest_clue_player_aura` | v0.3.0 | v0.3.0 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 线索·休憩口径：本局游戏中当控制者使用委托牌时触发（player_aura，可叠加）。 |
| `tests/test_quest.py:465 `test_revive_on_defeat_form` | v0.3.0 | v0.4.1 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | revive_on_defeat：结附该形态的式神气绝结算完成后复活（形态已消灭）。 |
| `tests/test_quest.py:492 `test_quest_progress_label` | v0.3.0 | v0.4.1 | feat(04包): 委托机制+三目/人面树/樱花妖全卡落地；衍生牌去稀有度+专属子类型 | 手牌委托条件进度标签：未达成显示计数，达成带 ✓。 |
| `tests/test_quest.py:504 `test_urgent_quest_progress_is_per_hand_instance` | v0.4.0 | v0.4.1 | fix(对战): 修正结算动画与卡牌实例回手 | 紧急委托仅从身处手牌时累计；多张同步推进，多事多忙合并敌方行为。 |

## tests/test_reinforce.py（29 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_reinforce.py:69 `test_deck_reinforce_counts_toward_owner` | v0.3.0 | v0.3.1 | feat(机制): 协战牌打出流程与风之乐章/致命之羽（阶段C，计划收尾） | 协战牌计入所属式神 8 张（挂到剩余配额较多的在队所属式神名下）：海国共主×2 |
| `tests/test_reinforce.py:81 `test_deck_reinforce_single_owner_and_limit` | v0.3.0 | v0.3.1 | feat(机制): 协战牌打出流程与风之乐章/致命之羽（阶段C，计划收尾） | 双归属任一出战即可编入（队无大岳丸时海国共主仍合法）；同名限 2。 |
| `tests/test_reinforce.py:98 `test_deck_reinforce_no_owner_rejected` | v0.3.0 | v0.3.1 | feat(机制): 协战牌打出流程与风之乐章/致命之羽（阶段C，计划收尾） | 两位所属式神均未出战：不可编入。 |
| `tests/test_reinforce.py:109 `test_deck_reinforce_unreleased_rejected` | v0.3.0 | v0.3.0 | refactor(爆能): 符咒爆能转化拆为单卡自带 methods（光环 grant_method 同 id 键级合并、text 后缀追加），御馔津能力仅余[充能]、100407/10040706 删除 20201015 传导快照；feat(数据): 33 张未加入卡（新手包 10+协战牌 23）加 unreleased 顶层标记——环境解析/构筑池/validate_deck/局内生成与牌名池统一排除，webgui catalog buildable=false；fix(测试): 20 个受波及用例按棋子用 check_deck=False/构筑用改已上线协战归类修复，新增 unreleased 拒绝用例；docs 同步 | 未上线协战牌（unreleased 条目）：构筑校验拒绝（刃影鹤唳/狂歌豪情）。 |
| `tests/test_reinforce.py:123 `test_play_choice_full_flow_and_main_exiled` | v0.3.0 | v0.5.2 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 选择子选项：费用按子卡（1 火）、生成 token 视作从手牌使用（效果完整结算）、 |
| `tests/test_reinforce.py:142 `test_bond_gated_by_shikigami_active` | v0.3.0 | v0.3.0 | feat(协战): 羁绊触发条件落地——对应式神在场(等级≥1且未气绝)，generate 类经 shikigami_active 门控 | 羁绊触发条件（维护者确认）：使用此牌时对应式神在场（等级 ≥1 且未气绝）。 |
| `tests/test_reinforce.py:185 `test_play_invalid_choice_rejected` | v0.3.0 | v0.3.0 | feat(机制): 协战牌打出流程与风之乐章/致命之羽（阶段C，计划收尾） | 缺 choice / 非法 choice：拒绝且主牌留在手中。 |
| `tests/test_reinforce.py:195 `test_play_level_checked_by_sub` | v0.3.0 | v0.3.0 | feat(机制): 协战牌打出流程与风之乐章/致命之羽（阶段C，计划收尾） | 等级检测按子选项：风韵雅乐需要一目连 2 级（1 级拒绝），幻音绝弦看妖琴师。 |
| `tests/test_reinforce.py:204 `test_play_owner_defeated_rejects_only_that_side` | v0.3.0 | v0.3.0 | feat(机制): 协战牌打出流程与风之乐章/致命之羽（阶段C，计划收尾） | 子选项所属式神气绝：仅该侧不可用；另一侧（一目连）照常。 |
| `tests/test_reinforce.py:215 `test_play_no_owner_deployed_rejected` | v0.3.0 | v0.3.0 | feat(机制): 协战牌打出流程与风之乐章/致命之羽（阶段C，计划收尾） | 两位所属式神均未出战：拒绝（等级/费用检查之前）。 |
| `tests/test_reinforce.py:224 `test_delay_grant_countdown_and_revive` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 下一个己方回合开始：己方式神倒计时 -1（妖琴师 1→0 归零治疗）；已气绝者改为 |
| `tests/test_reinforce.py:246 `test_replay_countdown_history` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 触发本局生效过的一目连倒计时（风符·破投射 3）+ 随机获得一张妖琴师觉醒牌。 |
| `tests/test_reinforce.py:264 `test_mod_hand_tag_token_filter` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 修饰手牌真黄金羽（金风流羽不修饰）：气绝时可用/伤害+1/复活倒计时-1； |
| `tests/test_reinforce.py:283 `test_mod_hand_read_points` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 修饰后的黄金羽：伤害+1（3 伤）；以津真天气绝时可用；使用后双方气绝倒计时 -1。 |
| `tests/test_reinforce.py:300 `test_playable_when_defeated_gates_methods` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 维护者答复(11)联动：已觉醒的以津真天气绝后，经鎏金幻羽修饰的黄金羽只能打 |
| `tests/test_reinforce.py:320 `test_fragile_echo_grants_equal_amount` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 攻击有破甲的角色：攻击后使其获得相同数量的破甲；羁绊：以津真天倒计时 -2 |
| `tests/test_reinforce.py:337 `test_fragile_echo_requires_fragile` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 被攻击者无破甲：不触发翻倍（正常战斗）。 |
| `tests/test_reinforce.py:348 `test_consume_assault_boosts_as_combat_bonus` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 羁绊 2：己方全部鼓舞（战力/护甲）作为此战斗牌加成赋予白狼并消耗。 |
| `tests/test_reinforce.py:361 `test_consume_assault_boosts_requires_bond_shikigami_active` | v0.3.0 | v0.3.0 | fix(对局): 修正运势交互与全卡版本数据 | 羁绊对象气绝时不消耗鼓舞，也不把鼓舞转化为本次战斗加成。 |
| `tests/test_reinforce.py:422 `test_reapply_attack_buff_power_only_power` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 离（+3）与无我（+3）挂账中：灵矢贯虹使白狼再次临时获得合计 6 力量 |
| `tests/test_reinforce.py:435 `test_trigger_form_enter_replays_effect` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 羁绊 1：攻击前触发萤草当前形态进场效果（形态 B 进场 +2 护甲再执行一次）。 |
| `tests/test_reinforce.py:444 `test_trigger_form_enter_no_form_noop` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 萤草未结附形态（当前正式数据永远如此）：羁绊 1 空操作，战斗照常。 |
| `tests/test_reinforce.py:471 `test_spell_echo_base_projection_and_graveyard_order` | v0.3.0 | v0.3.0 | feat(协战): 繁花似锦本体入库；樱吹雪改敌我同池整波重复+觉醒门控、落英缤纷羁绊含牌手；tests 精简合并（-136行） | 涅槃业火真卡回归（spell_echo op 语义见 test_response.py）：回响序列牌按 |
| `tests/test_reinforce.py:508 `test_launch_attack_and_retreat_linkage` | v0.3.0 | v0.8.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 羁绊：姑获鸟发起一次攻击（不耗火/出击次数），并联动其基础能力攻击后退回。 |
| `tests/test_reinforce.py:519 `test_card_aura_stacks_and_stats` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 觉醒：打脸登记战斗牌[瞬发]+1/+1 光环（可叠加）；战意吃满光环数值且瞬发免费。 |
| `tests/test_reinforce.py:545 `test_reinforce_main_dual_ownership` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 协战主牌双归属（刃影鹤唳/狂歌豪情/森佑灵矢）：options 登记两侧子卡。 |
| `tests/test_reinforce.py:554 `test_play_sub_side_bond_generate` | v0.3.0 | v0.8.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 狂歌豪情选副侧醉酒当歌：主牌离手放逐；酒吞自伤 3（触发基础能力）+ 等量 |
| `tests/test_reinforce.py:584 `test_search_deck_form_filtered_by_target_level` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 森佑灵引（目标力量<4）：从牌库抽取 1 张不高于目标等级的形态牌置入手牌 |
| `tests/test_reinforce.py:606 `test_search_deck_direct_play_form` | v0.3.0 | v0.3.0 | docs(规则): 第十四阶段文档同步——rules/terminology/card-status/README 与杂项修正 | 森佑灵引（20191212 环境；目标力量>=4且存活）：形态牌改为直接使用——从牌库 |

## tests/test_response.py（60 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_response.py:169 `test_jieqie_response_insert` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 见切响应：妖刀姬被出击时自动使用——+1 战力、免疫战斗伤害、反击照常； |
| `tests/test_response.py:192 `test_card_aura_turn_boundary_response_cost` | v0.3.0 | v0.3.0 | fix(引擎): 修正卡牌光环回合边界 | 卡牌光环在所属回合结束失效：妖刀姬的见切在敌方回合恢复 1 费并正常响应。 |
| `tests/test_response.py:213 `test_jieqie_active_play` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 见切主动使用：正常战斗牌流程（回归防呆）。 |
| `tests/test_response.py:228 `test_response_combat_non_attack_timing_keeps_boost` | v0.3.0 | v0.4.0 | feat(盘点): 不夜之火全卡盘点21条落实——damage并行通道(群鸦乱舞)、move into_combat+atomic(羽迹)、on_before_battle_prep新事件+英雄无畏解除时机修正、不夜之舞响应不耗出击加成、初会之舞收窄为出击式神、惊鸿之舞19分支门控对齐raw(enemy_alive_exists/enemy_power_ge/prefer_alive)、光影贯通按分配前原始值(pre_pierce_amount)、分身继承气绝分支+护甲眩晕同步(on_stun_released)、无孔不入复制同方式+实例状态+觉醒换绑(_awaken_rebind提炼)、日和坊生命代偿收窄自身、镰鼬基础能力任一牌手、声东击西响应重做(终止原战斗+新攻击)、同生共死改护甲计算后+cancel_damage终止伤害；docs同步 | 不夜之舞（全卡盘点）：仅非响应方式使用战斗牌才获得并移除出击加成—— |
| `tests/test_response.py:260 `test_response_form_attach_insert` | v0.3.0 | v0.3.0 | refactor(引擎): op 注册表与测试精简复查（第十一阶段） | 风符·瞬响应：一目连被攻击时立即结附 6/9——受 3 余 6，反击 6 击杀攻击者； |
| `tests/test_response.py:281 `test_dun_response_shield_before_damage` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 古尘之盾响应：兵俑被攻击时 +5 护甲先于伤害结算；choose 自动选择被攻击者。 |
| `tests/test_response.py:300 `test_yuanhu_response_hits_attacker` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 援护响应：己方其他式神被攻击时，对攻击者造成白狼力量值伤害（战斗继续）。 |
| `tests/test_response.py:317 `test_yuanhu_response_kill_aborts_battle` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 援护直接击杀攻击者：战斗中止，被攻击者无伤。 |
| `tests/test_response.py:335 `test_response_victim_not_shikigami_filter` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 白狼自己被攻击时不触发（victim_not_shikigami）。 |
| `tests/test_response.py:351 `test_response_card_active_play` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 援护主动使用：对敌方战斗区式神造成白狼力量值伤害。 |
| `tests/test_response.py:364 `test_delay_grant_turn_start_damage` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 会：指定敌方式神，下个己方回合开始造成 8 点；触发后条目移除不二次触发。 |
| `tests/test_response.py:378 `test_delay_grant_cleared_on_defeat` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 白狼先气绝：延迟能力消失，不触发。 |
| `tests/test_response.py:393 `test_hui_target_already_defeated_no_error` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 目标已气绝：触发时无伤且不报错；条目照常消耗。 |
| `tests/test_response.py:407 `test_hui_delayed_damage_inherits_piercing_lifesteal` | v0.3.0 | v0.3.0 | feat(平衡性+盘点): 落实thoughts全卡盘点(1)-(11)——森罗之阵两段式贯通防护（on_pre_shield_1）、伤害插入帧（风神一扇/引燃）、鬼之手选取目标与无目标战斗分离、drain深度门控修嵌套排水截断；姑获鸟20200722四卡快照+best改标、雪女快照日期订正；文档同步 | 会（裁决(1)）：延时 8 伤 = 白狼造成的非战斗伤害——白狼持[贯通]时贯通溢出 |
| `tests/test_response.py:425 `test_hui_delayed_damage_not_spell` | v0.3.0 | v0.3.0 | feat(平衡性+盘点): 落实thoughts全卡盘点(1)-(11)——森罗之阵两段式贯通防护（on_pre_shield_1）、伤害插入帧（风神一扇/引燃）、鬼之手选取目标与无目标战斗分离、drain深度门控修嵌套排水截断；姑获鸟20200722四卡快照+best改标、雪女快照日期订正；文档同步 | 会（裁决(1)）：延时伤害不是法术伤害（kind=effect——延时能力 ctx 无来源卡牌） |
| `tests/test_response.py:446 `test_chendao_power_snapshot` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 尘刀：按打出瞬间护甲获得战力（3 甲 → 战力 +3，总 4 力量直击）。 |
| `tests/test_response.py:463 `test_senluo_damage_cap` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 森罗之阵：进场 +2 甲；有护甲时至多受到等于护甲值的伤害。 |
| `tests/test_response.py:488 `test_senluo_piercing_segmented_guard` | v0.3.0 | v0.3.0 | feat(平衡性+盘点): 落实thoughts全卡盘点(1)-(11)——森罗之阵两段式贯通防护（on_pre_shield_1）、伤害插入帧（风神一扇/引燃）、鬼之手选取目标与无目标战斗分离、drain深度门控修嵌套排水截断；姑获鸟20200722四卡快照+best改标、雪女快照日期订正；文档同步 | 森罗之阵两段式（裁决(4) 测试例）：7 攻[暴击][贯通]攻击 1 生命 2 护甲的 |
| `tests/test_response.py:513 `test_budong_enter_combat_and_power_gain` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 不动如山：进场移入战斗区；己方回合开始（on_turn_start 早于延时移回执行） |
| `tests/test_response.py:536 `test_buff_health_amount_shield_of_source` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 古尘之壁：进场时按兵俑护甲使其余己方式神 +生命/生命上限，兵俑自身不变。 |
| `tests/test_response.py:553 `test_buff_health_temp_cleared_on_defeat` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 古尘之壁"获得x生命"非永久：上限增益气绝时清除（维护者答复(1)）。 |
| `tests/test_response.py:568 `test_buff_health_not_a_heal_event` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 古尘之壁"获得x生命"不算治疗：不走 heal 事件、不触发"恢复生命时"能力。 |
| `tests/test_response.py:595 `test_enraged_assault_restriction` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 激怒：被激怒者可出击时其他式神不能出击；被激怒者出击后激怒移除、限制解除。 |
| `tests/test_response.py:615 `test_fu_combat_zone_lock` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 尘缚之阵锁定（兵俑在战斗区且敌方战斗区有式神）：召唤无效； |
| `tests/test_response.py:651 `test_fu_lock_inactive_when_bing_not_in_combat` | v0.3.0 | v0.3.0 | feat: 响应插入使用/延迟触发/激怒与尘缚之阵（4 式神 32 卡第五批，32 卡全录） | 兵俑不在战斗区：锁定不生效，敌方准备区式神可正常出击。 |
| `tests/test_response.py:669 `test_fu_lock_blocks_response_combat_swap` | v0.3.0 | v0.3.0 | feat: 穿刺改为"造成伤害前"生效 + 尘缚之阵锁定补全响应/效果路径 | 尘缚之阵：响应战斗牌插入使用会替换被锁定的战斗区式神 → 该响应不可用 |
| `tests/test_response.py:710 `test_fu_destroy_immune_in_combat` | v0.3.0 | v0.3.0 | feat(机制): 按原版修正妖刀姬/禁锢之刀，新增免疫直接消灭与会目标保密，建立卡牌实现状态文档 | 尘缚之阵：兵俑在战斗区时免疫直接消灭效果；退回准备区后不再免疫。 |
| `tests/test_response.py:798 `test_card_leaves_hand_before_before_play_events` |  |  | fix(结算): 统一卡牌使用前离区顺序 | 任何类型的使用都在两个“使用前”事件之前离手，并清理来源快照。 |
| `tests/test_response.py:826 `test_nullify_proactive_delay_grant` | v0.3.0 |  | feat(core): 使用手牌前时机与无效化、transform/动态费用/黄金羽计数（阶段A6-A8，阶段A收尾） | 主动使用魔音扰心：下一次敌方用牌被无效化——费用/瞬发名额已付、牌离手进墓地、 |
| `tests/test_response.py:848 `test_turn_scope_grant_expires` | v0.3.0 | v0.3.0 | feat(core): 使用手牌前时机与无效化、transform/动态费用/黄金羽计数（阶段A6-A8，阶段A收尾） | "本回合"无效化能力：未消耗时于己方回合开始清除；之后敌方用牌照常。 |
| `tests/test_response.py:863 `test_nullify_response_card` | v0.3.0 | v0.3.0 | feat(core): 使用手牌前时机与无效化、transform/动态费用/黄金羽计数（阶段A6-A8，阶段A收尾） | 响应牌魔音扰心：敌方回合用牌的使用手牌前必发——付响应费、牌进墓地、 |
| `tests/test_response.py:883 `test_nullify_response_only_on_hand_play` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 响应仅"使用手牌前"触发（全卡盘点(19)）：敌方凭空自动使用（非手牌来源）不发出 |
| `tests/test_response.py:913 `test_nullify_delay_not_consumed_after_response` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | 已被响应无效化不消耗延迟能力（全卡盘点(19)）：响应挂"使用手牌前"（早一个时机） |
| `tests/test_response.py:933 `test_delay_grant_unique_replaces` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点桃花妖~一目连条目(1)-(20)落实——花信风可选气绝目标、跳跳弟弟破甲濒死门控、觉醒雪女眩晕限式神、流霰目标豁免帷幕、雪童子免疫嵌套战斗保有、雪融之时封3改护甲后挂点、不祥之刃限战斗伤害、大合奏固定顺序、觉醒神乐歌可减气绝倒计时、魔音扰心使用手牌前新时机+延迟能力unique、一目连形态离场致死检查补实现；docs同步 | [唯一]延迟能力（魔音扰心 delay_grant unique=True，全卡盘点(19)）：重复登记 |
| `tests/test_response.py:943 `test_nullify_player_bound_survives_source_defeat` | v0.3.0 | v0.3.0 | feat(规则): 四项裁决落实——觉醒雪童子双向眩晕免疫/连击、形态替换致气绝新形态入墓地通用规则、魔音扰心改牌手级一次性唯一能力（PlayerState.delayed 新通道）、霜天之织类光环增强手牌显示核查补测试；docs同步 | 牌手级延迟能力（裁决③）：魔音扰心主动登记在己方牌手身上，来源式神（妖琴师） |
| `tests/test_response.py:974 `test_transform_switches_to_alt_effects` | v0.3.0 | v0.3.0 | feat(core): 使用手牌前时机与无效化、transform/动态费用/黄金羽计数（阶段A6-A8，阶段A收尾） | transformed 置位后：本局同名卡全部改用 alt_effects（含新生成的）、失去瞬发。 |
| `tests/test_response.py:993 `test_transform_via_triggers_add_mod` | v0.3.0 | v0.3.0 | feat(core): 使用手牌前时机与无效化、transform/动态费用/黄金羽计数（阶段A6-A8，阶段A收尾） | 计数触发用现有 triggers + add_mod(to=persistent) 表达：置位后改用 alt。 |
| `tests/test_response.py:1011 `test_cost_zero_if_ext` | v0.3.0 | v0.3.0 | feat(core): 使用手牌前时机与无效化、transform/动态费用/黄金羽计数（阶段A6-A8，阶段A收尾） | cost_zero_if: 对应 ext 键非 0 时费用为 0（本回合使用过黄金羽）。 |
| `tests/test_response.py:1023 `test_tag_play_accounting_game_turn` | v0.3.0 | v0.3.0 | refactor(引擎): 区域 removed 并入 exiled；测试函数机制化命名并合并同机制用例 | 使用 tags 含 golden_feather 的牌：game/turn 两级计数；turn 键回合开始清除。 |
| `tests/test_response.py:1058 `test_spell_echo_sequence` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 法术回响：持有者以外的式神从手牌使用法术 → 按序列依次凭空免费使用。 |
| `tests/test_response.py:1082 `test_spell_echo_excludes_holder` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 持有者自己的法术不触发；敌方从手牌使用法术同样触发（打敌方的牌手=己方）。 |
| `tests/test_response.py:1100 `test_spell_echo_once_key_and_turn_clear` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | once_key 不可叠加（同键再授予不覆盖）；己方回合开始清除（"本回合"）。 |
| `tests/test_response.py:1121 `test_spell_echo_void_auto_payload` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 回响的自动使用照常 emit on_card_played：play_from=void、triggered=auto。 |
| `tests/test_response.py:1144 `test_spell_echo_random_choose_target` | v0.3.0 | v0.3.0 | feat(引擎): 落地凤凰火/山童/协战底层 11 项引擎扩展 | 有目标的回响牌：自动使用在合法目标中随机选择（池中仅 1 个时确定）。 |
| `tests/test_response.py:1182 `test_lethal_response_player_immunity` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 致命响应（舍生）：你（牌手）将受到致命伤害（面板伤害 ≥ 当前生命）时自动使用—— |
| `tests/test_response.py:1227 `test_combat_victim_response_with_delayed_heal` | v0.3.0 | v0.3.0 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 战斗区式神被攻击响应（沧海之盾）：自动对被攻击者使用（choose 取事件 victim） |
| `tests/test_response.py:1252 `test_response_seat_order_bubble_swap` | v0.3.0 | v0.3.0 | test(响应): 座次冒泡排序的真实卡牌用例（暴风之盾/沧海之盾） | 响应触发顺序按所属式神座次从左往右，与入手顺序无关（冒泡排序）： |
| `tests/test_response.py:1298 `test_revenge_echo_proactive_copy_once` | v0.3.0 | v0.3.0 | feat(引擎): 记仇复仇复制与蛇行击条件回手落地，两卡接入 20191212 | 主动使用记仇注册一次性监听：己方下一个以单个己方式神为目标的法术被凭空 |
| `tests/test_response.py:1316 `test_revenge_echo_response_registers` | v0.3.0 | v0.3.0 | feat(引擎): 记仇复仇复制与蛇行击条件回手落地，两卡接入 20191212 | 记仇响应：敌方对单个己方式神使用法术时自动使用此牌（该法术本身不被复制—— |
| `tests/test_response.py:1343 `test_revenge_echo_persists_across_turns` | v0.3.0 | v0.3.1 | feat(引擎): 记仇复仇复制与蛇行击条件回手落地，两卡接入 20191212 | 记仇监听跨回合留存（无 scope，未触发前一直存在）：主动使用后空过两个 |
| `tests/test_response.py:1363 `test_revenge_echo_friendly_spell_data` | v0.3.0 | v0.3.1 | feat(引擎): 记仇复仇复制与蛇行击条件回手落地，两卡接入 20191212 | 记仇 2019（数据端对端）：主动使用注册监听——己方百闻一得（单体己方式神 |
| `tests/test_response.py:1383 `test_revenge_echo_enemy_spell_data` | v0.3.0 | v0.3.0 | feat(引擎): 记仇复仇复制与蛇行击条件回手落地，两卡接入 20191212 | 记仇 2019 响应（数据端对端）：敌方蛇行击（单体己方式神法术）触发响应自动 |
| `tests/test_response.py:1412 `test_revenge_echo_response_triggers_on_auto_use` | v0.3.0 | v0.8.0 | feat(数据): 维护者定案落实+20200423平衡性数据（第二十阶段续） | 记仇响应对自动使用的法术同样触发（维护者定案确认现状：响应收集不按 triggered |
| `tests/test_response.py:1436 `test_response_on_turn_end_combat_empty` | v0.3.0 | v0.3.0 | feat(数据): 维护者定案落实+20200423平衡性数据（第二十阶段续） | 偷袭 20200423 型响应：when=on_turn_end + condition {player: opponent, |
| `tests/test_response.py:1458 `test_response_one_card_per_timing` | v0.3.0 | v0.3.0 | feat(引擎): 规则评审批次②③⑤⑨⑩——ext集中登记/loader键白名单/kind=replace/响应窗口名额/击杀账本 | 每空闲点限一张（原版）：同一行动结算（窗口）内、同一时机的两张同名响应牌 |
| `tests/test_response.py:1487 `test_response_parallel_events_merged` | v0.3.0 |  | feat(引擎): 规则评审批次②③⑤⑨⑩——ext集中登记/loader键白名单/kind=replace/响应窗口名额/击杀账本 | 并行事件同时机响应合并：一次并行伤害产生多个受伤事件（同一结算点）， |
| `tests/test_response.py:1522 `test_response_target_pool_excludes_defeated_upgrade_target` |  |  | fix(版本): 完成 0.8.3 结算与对局表现修正 | 阳炎响应不选择气绝的升级者，响应牌与能量均不消耗。 |
| `tests/test_response.py:1575 `test_response_energy_gate_life_substitute` | v0.3.0 | v0.3.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 阳炎裁决 2(4)：energy_ge 响应门控经 _can_pay_energy——持有者为日和坊时 |
| `tests/test_response.py:1598 `test_response_energy_gate_free_quota` | v0.3.0 | v0.3.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 阳炎裁决 2(4)：觉醒·日和坊免单名额在时 0 能量也可响应（支付经 |
| `tests/test_response.py:1612 `test_response_energy_gate_no_substitute_for_others` | v0.3.0 | v0.3.0 | feat(规则): thoughts遗留裁决批——不灭之火气绝原地复活拦截+效果消灭触发、入棺气绝事件计击杀回归、并行AOE泛化(羽刃暴风/淬毒damage+佛光heal parallel、转化回退队列结算、转移濒死互动)、英雄无畏解除挂点改气绝前1、energy_ge响应门控走_can_pay_energy(代偿/免单,修响应条件holder传递)、日出有曜清power_zero覆写层；docs与questions归档 | 阳炎裁决 2(4) 连带口径：其他式神持有的 energy_ge 响应门控不被日和坊 |

## tests/test_reveal.py（12 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_reveal.py:13 `test_reveal_modes` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | reveal 三档：random（随机一张未展示，全展示则无效果）/ shikigami（指定式神 |
| `tests/test_reveal.py:51 `test_mulligan_reveal_transfer` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | 调度展示传递（rules.md 第二十一章）：换入牌（返回牌库的手牌）具有已展示则失去； |
| `tests/test_reveal.py:72 `test_mulligan_hand_auto_opponent_revealed` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | 强索通道（mulligan_hand auto）：敌方手牌中已展示牌按入手顺序（hand_seq）前 |
| `tests/test_reveal.py:109 `test_on_card_played_card_revealed_condition` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | on_card_played 载荷 card_revealed：{card_revealed: true} 条件仅命中使用 |
| `tests/test_reveal.py:129 `test_burst_play_revealed_hand_triggers` | v0.3.0 | v0.3.0 | chore(环境/文档): 删除赛季环境别名、支持6位日期；清理阶段提法与往期简报 | 爆能使用已展示的手牌同样触发"使用已展示的手牌时"能力（爆能=使用方式， |
| `tests/test_reveal.py:155 `test_dealt_damage_turn_filter` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | TargetSpec 过滤键 dealt_damage_turn：本回合造成过伤害（任意类型/受伤者）的 |
| `tests/test_reveal.py:173 `test_enemy_hand_all_revealed_keyword` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | conditional_keywords 算子 enemy_hand_all_revealed：敌方有手牌且全部已展示 |
| `tests/test_reveal.py:193 `test_enemy_revealed_count` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | _step_amount {"enemy_revealed_count": 口径}：敌方手牌已展示牌按 spell（法术）/ |
| `tests/test_reveal.py:230 `test_cost_delta_revealed_hand` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | cost_delta_player(side=opponent, card_flag=revealed)：敌方下回合使用已展示 |
| `tests/test_reveal.py:254 `test_enter_hand_reveal_passive` | v0.3.0 | v0.8.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | 入手统一钩子（on_card_enter_hand）：「每当一张牌进入敌方手牌时将其展示」 |
| `tests/test_reveal.py:281 `test_cost_delta_form_scope` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | cost_delta_player(scope="form")：形态结附期间持续（不按回合号过期）， |
| `tests/test_reveal.py:300 `test_forced_mulligan_shuffles_deck` | v0.3.0 | v0.3.0 | feat(引擎): 记仇复仇复制与蛇行击条件回手落地，两卡接入 20191212 | 强索（10010804 数据端对端）：调度对手已展示的手牌（前 3 张）后洗牌库—— |

## tests/test_runtime_trace.py（4 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_runtime_trace.py:11 `test_command_event_and_actual_op_trace` | v0.3.0 | v0.3.0 | feat(日志): 记录指令事件与实际原子动作 | （无 docstring） |
| `tests/test_runtime_trace.py:28 `test_trace_sink_receives_structured_entries` | v0.3.0 | v0.3.0 | feat(日志): 记录指令事件与实际原子动作 | （无 docstring） |
| `tests/test_runtime_trace.py:81 `test_command_trace_precedes_validation` | v0.3.0 | v0.3.0 | fix(日志): 在校验前记录完整指令 | （无 docstring） |
| `tests/test_runtime_trace.py:95 `test_card_play_has_public_animation_metadata` | v0.3.0 | v0.3.0 | feat(gui): 添加式神移动与双方用牌动画 | （无 docstring） |

## tests/test_server.py（106 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_server.py:32 `test_parse_client_messages` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:40 `test_parse_rejects_bad_messages` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:47 `test_server_message_builders` | v0.3.0 | v0.3.3 | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:76 `test_rate_limiter` | v0.3.0 | v0.3.0 | feat(server): 联机安全加固与默认端口 1037 | （无 docstring） |
| `tests/test_server.py:84 `test_text_field_caps` | v0.3.0 | v0.3.0 | feat(server): 联机安全加固与默认端口 1037 | （无 docstring） |
| `tests/test_server.py:145 `test_room_seed_composition_and_shared_rng` |  |  | feat(联机): 记录并统一对局随机序列 | 默认 seed 由时间、双方名字 hash 与卡组码联合计算，房间和引擎共用实例。 |
| `tests/test_server.py:168 `test_room_seed_override_only_before_start` |  |  | feat(服务端): 支持开局前指定随机种子 | set_rng_seed 仅在未开局时接受，覆盖默认 seed；开局后不得重置 RNG。 |
| `tests/test_server.py:185 `test_trace_sanitized_for_viewer` | v0.3.0 |  | feat(联机): 服务端按视角下发对战追踪 | （无 docstring） |
| `tests/test_server.py:195 `test_room_broadcasts_server_trace` | v0.3.0 | v0.3.0 | feat(联机): 服务端按视角下发对战追踪 | （无 docstring） |
| `tests/test_server.py:215 `test_rejected_command_does_not_accumulate_trace_or_log_padding` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:226 `test_failed_apply_rolls_back_only_new_trace` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:241 `test_accepted_command_trace_filters_fields_and_preserves_animation_trace` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:266 `test_trace_message_bounded_and_normal_pending_never_capped` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:277 `test_rejection_log_truncates_attacker_controlled_fields` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:294 `test_room_id_unique` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:301 `test_join_full_room_rejected` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:309 `test_invalid_deck_code_rejected` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:323 `test_custom_room_id` | v0.3.0 | v0.3.0 | feat(联机): 自建房间代码与开局前准备确认（15s 自动/可离开），服务端日志增强，结算明细补运势判定与0量治疗 | 自建房间代码：6 位大小写字母/数字；格式非法或冲突均拒绝。 |
| `tests/test_server.py:335 `test_lobby_manual_ready_and_leave` | v0.3.0 | v0.3.0 | feat(联机): 自建房间代码与开局前准备确认（15s 自动/可离开），服务端日志增强，结算明细补运势判定与0量治疗 | 准备阶段状态机：双方都位后不计时（IDLE）；一方准备对另一方计 15s |
| `tests/test_server.py:362 `test_lobby_unready_cancels_countdown` | v0.3.0 | v0.3.0 | feat(联机): 准备流程重构为 IDLE→COUNTDOWN→STARTING 状态机 | 取消准备：COUNTDOWN 中已准备方取消 → 回 IDLE（计时取消、名单清空）； |
| `tests/test_server.py:389 `test_lobby_auto_ready` | v0.3.0 | v0.3.0 | feat(联机): 自建房间代码与开局前准备确认（15s 自动/可离开），服务端日志增强，结算明细补运势判定与0量治疗 | 无人准备不计时；一方准备后另一方超时（15s，测试 0.05s）自动准备， |
| `tests/test_server.py:408 `test_lobby_leave_frees_seat` | v0.3.0 | v0.3.0 | feat(联机): 自建房间代码与开局前准备确认（15s 自动/可离开），服务端日志增强，结算明细补运势判定与0量治疗 | 准备阶段离开/断线（含开始倒计时中）：座位释放、对手收到 peer_left、 |
| `tests/test_server.py:436 `test_start_maps_seats_to_players` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:453 `test_cmd_player_field_rewritten` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | mulligan/ready 的 player 字段由服务端按座位改写，不能冒充对方调度。 |
| `tests/test_server.py:470 `test_illegal_cmd_returns_error` | v0.3.0 |  | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:490 `test_debug_room_flag` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:503 `test_rejected_command_logs_room_context` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:516 `test_engine_exception_logs_room_context_and_traceback` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:530 `test_log_admin_token_not_captured` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:545 `test_reconnect_token_is_short_copyable_hex` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:553 `test_reconnect_by_token` | v0.3.0 | v0.4.1 | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:572 `test_pregame_reconnect_validates_public_ip_and_machine_id` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | 开局前保留座位：令牌配合入座时的公网 IP 与机器码可自动重连。 |
| `tests/test_server.py:591 `test_pregame_disconnect_pauses_starting_and_reconnect_resumes` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | 开始倒计时断线只暂停而不错误开局；座位重连后从自动准备倒计时续接。 |
| `tests/test_server.py:613 `test_reconnect_resync_full_log` | v0.3.0 | v0.4.1 | fix(客户端): 联机阶段提示滞后与目标编号基准，优化结算明细格式 | 断线期间的日志不被广播游标吞掉：重连后 resync 向重连者全量补发 |
| `tests/test_server.py:633 `test_mulligan_timeout_forces_ready` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | 并行调度超时：全阶段共用一个截止时刻，超时统一将所有未完成调度的玩家 |
| `tests/test_server.py:647 `test_mulligan_shared_deadline_not_reset` | v0.3.0 | v0.3.0 | fix(联机): 并行调度共用截止时刻（不再一方超时重置另一方计时），客户端调度块按指纹去重、断线打印原因与重连指引 | 一方提前完成调度：双方共用的截止时刻不重置、计时 key 不变（客户端状态栏 |
| `tests/test_server.py:661 `test_turn_timeout_random_upgrade_then_end` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | 回合超时：升级阶段先随机升级，再立即结束回合（换手）。 |
| `tests/test_server.py:680 `test_turn_timeout_pending_choice_random_choose` | v0.3.0 | v0.6.0 | feat(联机): 结算合并时间线、pending_choice 重连续答与超时随机作答 | 回合超时遇结算中交互选择（检视选牌）挂起：先随机作答到底，再走常规超时 |
| `tests/test_server.py:726 `test_turn_timeout_divine_uses_current_or_original_order` | v0.6.0 |  | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_server.py:759 `test_turn_timeout_battle_mulligan_preserves_current_hand` | v0.6.0 |  | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_server.py:781 `test_non_divine_confirm_false_still_broadcasts_state` | v0.6.0 |  | feat(占卜): 重做双区拖拽与弹窗超时处理 | （无 docstring） |
| `tests/test_server.py:796 `test_discard_pick_sanitized_and_timeout_random_choose` | v0.3.0 |  | feat(对局): 完善热坐移交与余辉弃牌选择 | 交互弃牌限类型候选：联机仅作答方可见合法 uid；超时随机作答也只弃 |
| `tests/test_server.py:843 `test_turn_timeout_field_summon_pick_random_choose` | v0.3.0 | v0.5.2 | feat(引擎): 幻境15条定案落实——辉夜姬叠加重做/伤害改非伤害优先级分层/残阳无影真选择/帷幕幻境/余辉合法性/月坠收窄/永劫轮回分代代受 | 回合内主动选择（选择召唤幻境，kind="field_summon_pick"）超时：系统自动 |
| `tests/test_server.py:878 `test_turn_timeout_invocation_pick_random_choose` | v0.3.0 | v0.3.0 | feat(04包): 食梦貘/鬼切全卡落地，04沧海刀鸣包完结（wip清零）——梦魇牌库灵咒、鬼斩选择结附与响应灵咒联动、反制机制；CLI/联机补灵咒选择与检索选择界面；删exclude_self目标键 | 回合内主动选择（选择灵咒结附，kind="invocation_pick"，鬼切选鬼斩）超时： |
| `tests/test_server.py:913 `test_reconnect_resync_pending_choice` | v0.3.0 | v0.3.0 | feat(联机): 结算合并时间线、pending_choice 重连续答与超时随机作答 | 结算中交互选择期间断线重连：resync 全量 state 的 pending_choice 对选择方 |
| `tests/test_server.py:936 `test_timer_not_reset_by_actions_within_turn` | v0.3.0 | v0.3.0 | feat(server): FastAPI + WebSocket 联机对战初版 | 同一回合内的操作不重置回合计时器（120s 覆盖整个回合）。 |
| `tests/test_server.py:954 `test_state_carries_timer_deadline` | v0.3.0 | v0.3.0 | feat(TUI): 底部输入框 + 常驻状态行，联机状态栏倒计时 | state 消息附带当前计时器（kind/deadline）：调度阶段 kind=mulligan， |
| `tests/test_server.py:972 `test_state_sanitized_per_viewer` | v0.3.0 | v0.3.0 | feat(server): 联机安全加固与默认端口 1037 | 对手的手牌/牌库内容脱敏为占位卡（张数公开），己方不受影响。 |
| `tests/test_server.py:988 `test_state_sanitizes_private_quest_clues_per_viewer` | v0.3.0 | v0.5.0 | fix(项目): 同步资源并完善安全与交互 | 今日委托线索账本仅所属方可见，原有私密日志仍按 viewer 过滤。 |
| `tests/test_server.py:1010 `test_mulligan_log_privacy_per_viewer` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | 初始与战中调度均只向所属方显示剩余次数；对方获得不含次数的通用行为行， |
| `tests/test_server.py:1061 `test_private_log_visible_only_to_owner` | v0.3.0 | v0.8.0 | feat(校验): db.validate 加 text 逐字=raw 与 README 无卡名两项硬门禁；引擎非法操作报错点名规则与目标池；fix(显示): 不在场卡牌触发器不打印结算行、非公开信息结算行联机仅所属方可见；fix(cli): 热坐中途退出结果打印崩溃；docs 同步 | 非公开信息行（维护者改进②）：引擎打 owner 标的日志行仅所属方可见—— |
| `tests/test_server.py:1097 `test_response_orb_failure_log_visible_only_to_owner` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | 响应在执行阶段才发现鬼火不足时，隐藏卡名仅所属方可见。 |
| `tests/test_server.py:1134 `test_hand_privacy_visual_event_has_no_card_identity_for_opponent` | v0.3.0 |  | feat(对局): 增加抽牌与生成入手动画 | 本人保留卡面 id；敌方的增量与完整状态均脱敏，但保留公开动画元数据。 |
| `tests/test_server.py:1162 `test_pending_choice_sanitized_for_opponent` | v0.3.0 | v0.5.2 | feat(引擎): 治疗管线过量/反转、鬼火储存、结算中交互选择等新机制 | 联机信息隐藏：pending_choice 的可检视牌与展示覆写仅选择方可见。 |
| `tests/test_server.py:1177 `test_sanitize_hides_secret_delayed_chosen` | v0.3.0 | v0.5.2 | feat(机制): 按原版修正妖刀姬/禁锢之刀，新增免疫直接消灭与会目标保密，建立卡牌实现状态文档 | 会（secret 延迟能力）：对手视角抹除选择目标；非 secret 条目与原始状态不受影响。 |
| `tests/test_server.py:1195 `test_max_rooms_cap` | v0.3.0 | v0.3.0 | feat(server): 联机安全加固与默认端口 1037 | （无 docstring） |
| `tests/test_server.py:1204 `test_watchdog_dissolves_idle_lobby_room` | v0.3.0 | v0.4.1 | feat(联机+数据): 变形/替换式神可升级且解除变形继承等级；房间10分钟无人员变动自动解散；录入200723/200820/200928平衡数据与别名'沧海刀鸣' | 未开局房间超过 600s（测试注入超时时间戳）无人员变动：看门狗扫描解散—— |
| `tests/test_server.py:1224 `test_watchdog_keeps_connected_waiting_creator` | v0.4.1 | v0.4.1 | fix(客户端): 修复结算交互与联机重连并移除旧 CLI | 房主仍在线等待对手时不因超时断联；只有离线等待房才按 idle 时限回收。 |
| `tests/test_server.py:1238 `test_watchdog_activity_refresh_keeps_room` | v0.3.0 | v0.4.1 | feat(联机+数据): 变形/替换式神可升级且解除变形继承等级；房间10分钟无人员变动自动解散；录入200723/200820/200928平衡数据与别名'沧海刀鸣' | 人员变动刷新计时：join/lobby_leave 刷新 last_activity，未超时的房间不解散； |
| `tests/test_server.py:1262 `test_watchdog_skips_started_room` | v0.3.0 | v0.8.0 | feat(联机+数据): 变形/替换式神可升级且解除变形继承等级；房间10分钟无人员变动自动解散；录入200723/200820/200928平衡数据与别名'沧海刀鸣' | 已开局房间不适用看门狗（对局超 10 分钟是常态）：即使人员变动时刻超过 |
| `tests/test_server.py:1292 `test_worker_port_isolated_by_xdist_worker` | v0.8.0 | v0.8.0 | test(并发): 默认八 worker 并隔离服务端端口 | （无 docstring） |
| `tests/test_server.py:1340 `test_websocket_disconnect_logs_code` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:1351 `test_websocket_invalid_client_close_logs_code_and_reason` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:1367 `test_websocket_disconnect_logs_room_context_and_reason` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:1382 `test_websocket_normal_leave_logs_code_and_room` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:1396 `test_websocket_leave_keeps_socket_for_create_and_join` | v0.3.0 | v0.3.3 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:1414 `test_waiting_creator_disconnect_keeps_room_for_token_reconnect` | v0.3.3 | v0.3.4 | fix(联机): 保留等待房主的断线房间 | （无 docstring） |
| `tests/test_server.py:1433 `test_free_deck_rules_are_independent_of_data_environment` | v0.3.4 | v0.3.4 | feat(客户端): 拆分数据环境与卡组规则 | （无 docstring） |
| `tests/test_server.py:1454 `test_full_match_flow` | v0.3.0 | v0.3.4 | feat(server): FastAPI + WebSocket 联机对战初版 | （无 docstring） |
| `tests/test_server.py:1568 `test_parse_rejects_invalid_cmd_op` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | （无 docstring） |
| `tests/test_server.py:1575 `test_malformed_cmd_op_returns_error_and_match_continues` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | 畸形 op 只回普通 error，不进入 engine_error，之后仍可完成调度。 |
| `tests/test_server.py:1589 `test_player_name_rejects_unicode_control_characters` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | create/join 名称拒绝 C0/C1 控制字符；正常中文由房间建立流程持续覆盖。 |
| `tests/test_server.py:1609 `test_command_data_errors_return_generic_error_and_match_continues` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | 指令数据异常不得泄露内部细节或终止对局，恢复原指令处理后可继续。 |
| `tests/test_server.py:1638 `test_room_binding_rejects_second_hello` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | 同一 socket 第二次成功 create/join 不得抢占新的房间身份。 |
| `tests/test_server.py:1660 `test_room_binding_failed_reconnect_preserves_lobby_binding` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | 无效 token 不得把已入座 socket 绑到另一房间操作 ready/env/leave。 |
| `tests/test_server.py:1679 `test_room_binding_failed_reconnect_preserves_started_binding` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | 已开局房间的无效重连失败后，cmd 仍只作用于原房间。 |
| `tests/test_server.py:1691 `test_reconnect_socket_closes_replaced_socket` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | 重连换绑新 socket 后必须关闭旧 socket，阻断旧指令入口。 |
| `tests/test_server.py:1703 `test_reconnect_socket_stale_send_failure_preserves_new_socket` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | 旧发送挂起期间完成重连，随后旧发送失败不得清掉新 socket。 |
| `tests/test_server.py:1732 `test_reconnect_socket_old_command_cannot_act` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | 旧 socket 在重连后发送 cmd 只能发现连接已关闭或收到 error。 |
| `tests/test_server.py:1751 `test_reconnect_socket_stale_disconnect_preserves_new_socket` | v0.3.0 | v0.3.0 | fix(项目): 同步资源并完善安全与交互 | 旧 socket 断开不得清理新连接；大厅 ready 与开局 cmd 均继续可用。 |
| `tests/test_server.py:1771 `test_http_probe_gets_403_no_server_header` | v0.3.0 | v0.3.0 | feat(联机): HTTP 探针一律 403 空体并关闭 server 响应头，不暴露框架指纹 | 非 WS 的 HTTP 探针（无 UA 可直达服务端的场景）：任意路径一律 403 空体， |
| `tests/test_server.py:1785 `test_client_id_soft_gate` | v0.3.0 | v0.3.0 | fix(联机): 客户端软门槛移至应用层，修复穿透下 HTTP 403 | 客户端标识软门槛（应用层）：握手一律放行（穿透代理可能改写 HTTP 头）； |
| `tests/test_server.py:1802 `test_connected_lobby_has_no_auth_timeout` | v0.3.0 | v0.3.0 | fix(联机): 修复大厅断连与界面导航 | 已连接但尚未创建/加入房间的大厅不因旧版 5 秒认证看门狗被 1008 关闭。 |
| `tests/test_server.py:1812 `test_unentered_connection_times_out_after_five_minutes` | v0.3.0 | v0.3.0 | fix(联机): 修复大厅断连与界面导航 | 连接后连续 5 分钟未入房才关闭；测试仅压缩时间，不改变期限口径。 |
| `tests/test_server.py:1828 `test_debug_room_rejected_by_default` | v0.3.0 | v0.3.0 | feat(联机): debug 建房门控（--allow-debug-rooms，公网默认拒绝） | debug 建房门控：服务端未开 --allow-debug-rooms 时，create 带 debug=true 被拒。 |
| `tests/test_server.py:1840 `test_room_env_date_restricts_decks` | v0.3.0 | v0.6.1 | feat(数据库): 平衡性多版本与对局环境指定 | 房间环境早于数据版本：入座卡组校验失败（错误带环境日期）；最新环境正常。 |
| `tests/test_server.py:1853 `test_room_standard_faction_rules_follow_environment` | v0.6.1 | v0.6.1 | feat(界面): 完善详情机制、环境规则与资源打包 | 旧环境允许四派系入座；切到 20210330 后同一卡组复核失败且不改变环境。 |
| `tests/test_server.py:1880 `test_room_set_env` | v0.3.0 | v0.6.1 | feat(数据库): 平衡性多版本与对局环境指定 | 自由模式房间：房主在双方均未准备时可更改环境（广播 lobby 携带 env_date）； |
| `tests/test_server.py:1911 `test_room_mode_standard_gates_env` | v0.3.0 | v0.3.0 | feat(联机): 标准/自由对局模式与环境别名（S1/S2），构筑环境筛选与卡牌两行式打印 | 标准模式（默认）：create 忽略所带 env_date、set_env 一律拒绝； |
| `tests/test_server.py:1937 `test_sanitize_keeps_revealed_hand_cards` | v0.3.0 | v0.3.0 | feat(卡牌): 第十七阶段——觉全卡落地，经典包完结 | 已展示脱敏例外：对手手牌中 mods.revealed 的卡保留真实内容； |
| `tests/test_server.py:1956 `test_state_hand_info_shape` | v0.3.0 | v0.3.0 | feat(规则): thoughts全卡盘点经典包收官批（以津真天/萤草/鸩/座敷童子/妖狐/跳跳妹妹(1)-(17)）——黄金羽方式替换常规使用、闪烁不覆光环层、鸩条件授予改确定目标后求值、毒蚀转化锚点护甲计算前1、碧羽散华破甲来源穿线、福寿双全形态进出鬼火、和气满满战斗内临时力量、无羁风弹停止条件链；fix(数据): 觉醒雪女雪球条件恢复'你造成眩晕'、今日委托·贰战斗改法术鼓舞（raw已修正为正式服版）；feat(gui): 对局可操作性补齐——协战子选项/使用方式/target2出牌全流程、state附hand_info手牌数值段、timeline结算展示、pending_choice全kind作答；docs同步 | state 推送附带己方手牌实时信息（hand_info，键 = 手牌 uid 字符串）： |
| `tests/test_server.py:1984 `test_server_base_dependencies_exclude_gui_and_standard_extras` | v0.3.0 | v0.4.1 | build(服务端): 精简基础运行依赖 | 服务端部署仅安装网络/数据依赖，不拉取桌面 GUI 或非必需扩展。 |
| `tests/test_server.py:2005 `test_termux_launcher_syntax_and_dirty_tree_guard` | v0.3.0 | v0.8.1 | feat(服务端): 添加Termux更新启动脚本 | Termux 启动脚本语法有效，本地改动存在时不执行拉取或覆盖。 |
| `tests/test_server.py:2046 `test_termux_launcher_accepts_equivalent_remote_urls` | v0.3.0 | v0.3.0 | fix(服务端): 兼容GitHub等价远端地址 | GitHub 无 .git、尾斜杠与 SSH 地址均属于同一预期仓库。 |
| `tests/test_server.py:2066 `test_reconnect_failure_budget_spans_websockets_and_blocks_valid_token` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:2093 `test_reconnect_failure_budget_expires_and_success_preserves_window` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:2115 `test_termux_chmod_failure_warns_and_continues` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:2147 `test_uvicorn_uses_project_logging_without_tty_probe` | v0.3.0 | v0.3.0 | fix(服务端): 兼容Termux前台启动与日志重定向 | uvicorn 不再覆盖项目日志配置，避免 tee stdout 缺少 isatty。 |
| `tests/test_server.py:2155 `test_room_trace_logs_are_correlated_by_room_id_without_duplicates` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:2181 `test_websocket_reconnect_and_reject_log_context_without_tokens` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:2210 `test_room_sends_opponent_cardback_on_broadcast_and_resync` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:2227 `test_cardback_snapshot_ignores_reconnect_and_updates_on_new_join` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server.py:2251 `test_websocket_hello_logs_validated_client_ip` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:2265 `test_websocket_rejects_invalid_client_ip` | v0.3.0 | v0.4.1 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server.py:2275 `test_websocket_rejects_invalid_machine_id` | v0.4.1 | v0.5.2 | chore(发布): 安全审查与精简并更新至 0.4.1 | （无 docstring） |
| `tests/test_server.py:2284 `test_deck_invocation_summary_is_public_without_revealing_cards` | v0.5.2 | v0.5.2 | feat(卡牌): 完善多择子卡与牌框外观并优化式神录 | （无 docstring） |

## tests/test_server_log_admin.py（17 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_server_log_admin.py:21 `test_token_rotation_and_log_listing` | v0.3.0 | v0.5.2 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:46 `test_preview_limit_download_path_and_traversal` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:60 `test_terminal_failure_never_prints_token` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:71 `test_token_rotation_is_atomic_and_restricted` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:121 `test_auth_throttles_after_five_failures_and_success_clears_history` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:197 `test_log_admin_api_auth_preview_download_and_invalid_paths` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:236 `test_log_admin_routes_are_disabled_by_default` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:247 `test_log_admin_lifespan_rotates_and_stops_cleanly` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:265 `test_non_ascii_auth_is_counted_as_failure` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:281 `test_forwarded_headers_do_not_change_auth_throttle_bucket` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:299 `test_auth_failure_cleanup_expires_all_sources` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:311 `test_rotation_failure_preserves_old_token_and_loop_recovers` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:360 `test_log_listing_skips_file_deleted_after_discovery` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:376 `test_log_admin_returns_404_when_file_disappears_after_validation` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server_log_admin.py:397 `test_download_streams_complete_file_without_read_bytes` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |
| `tests/test_server_log_admin.py:422 `test_log_path_rejects_windows_unsafe_names_before_lookup` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_server_log_admin.py:430 `test_windows_token_acl_failure_aborts_rotation_and_preserves_old_token` | v0.3.0 | v0.3.0 | feat(项目): 完善联机运维与对局体验并升级 0.3.0 | （无 docstring） |

## tests/test_trigger_queue.py（31 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_trigger_queue.py:9 `test_trigger_registry_order_remove_and_snapshot` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:40 `test_trigger_registry_form_leave_and_awaken_rebind` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:82 `test_trigger_registry_lifecycle_defeat_revive_and_not_in_play` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:121 `test_trigger_registry_untransform_reenters_snapshot_sources` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:155 `test_spell_echo_untransformed_snapshot_clears_registry_entry` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:176 `test_trigger_registry_replace_entry_removes_old_slot_sources` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:193 `test_trigger_registry_invocation_retain_and_precise_removal` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:219 `test_trigger_registry_field_disable_and_destroy` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:241 `test_trigger_registry_player_aura_and_delayed_boundaries` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:269 `test_trigger_registry_enemy_temp_grant_keeps_controller` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:294 `test_temp_grant_unlimited_uses_not_consumed` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:317 `test_summon_registers_real_trigger` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:331 `test_invocation_count_increase_registers_abilities` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:349 `test_trigger_collection_uses_registry_order_across_sources` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:384 `test_trigger_snapshot_executes_after_holder_defeated_after_collect` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:408 `test_response_condition_rechecked_after_collect` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:435 `test_trigger_registry_switch_roundtrip_restores_current_payloads` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:478 `test_trigger_registry_switch_effect_black_unregisters_deleted_aura` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:499 `test_trigger_registry_switch_defeated_registers_current_exception` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:518 `test_trigger_registry_coffin_break_replaces_coffin_ability` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:540 `test_trigger_registry_defeat_untransform_restores_snapshot_sources` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:582 `test_response_usage_cost_checked_after_earlier_trigger` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:608 `test_response_trigger_starting_hand_and_mulligan` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:637 `test_response_trigger_leave_return_and_play_paths` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:677 `test_response_trigger_dynamic_grant_and_revoke` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:702 `test_response_dying_self_victim_exception_at_execution` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:722 `test_response_trigger_turn_use_limit_restores_after_ledger_clear` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:756 `test_hand_trigger_scope_is_per_instance` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:787 `test_game_trigger_scope_counts_once_and_preserves_history` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:812 `test_deck_top_trigger_scope_uses_only_actual_top_instance` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |
| `tests/test_trigger_queue.py:845 `test_transform_card_registers_new_scope_without_old_entry` | v0.8.0 | v0.8.0 | feat(引擎): 统一触发队列并完善对局表现 | （无 docstring） |

## tests/test_turn_defeated_snapshot.py（1 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_turn_defeated_snapshot.py:9 `test_previous_half_turn_defeated_snapshot_drives_destroy_and_revive` | v0.6.0 | v0.6.0 | feat(吉运缘结): 实现武士之灵、百目鬼与追月神 | （无 docstring） |

## tests/test_update.py（24 项）

| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |
|---|---|---|---|---|
| `tests/test_update.py:101 `test_version_is_strict_numeric_and_matches_project_metadata` | v0.3.0 |  | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:118 `test_release_check_handles_missing_rate_limited_and_older_releases` | v0.3.0 | v0.3.1 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:136 `test_release_assets_must_exactly_match_the_strict_tag` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:150 `test_https_redirects_stay_https_without_downgrade` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:162 `test_download_streams_both_assets_and_stages_verified_zip` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_update.py:181 `test_bad_hash_and_interrupted_download_remove_partial_files` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:206 `test_cancel_and_actual_byte_limit_clean_partial_download` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:243 `test_non_frozen_launch_never_replaces_python_executable` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:250 `test_frozen_launch_starts_complete_temporary_onedir_copy` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_update.py:287 `test_update_zip_rejects_traversal_and_illegal_windows_paths` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_update.py:302 `test_update_zip_member_rejects_backslash_before_zipfile_normalization` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_update.py:311 `test_update_zip_rejects_links_duplicates_and_excessive_unpacked_size` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_update.py:340 `test_update_zip_requires_single_named_onedir_payload` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_update.py:366 `test_windows_process_wait_uses_bounded_synchronization_handle` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:419 `test_windows_process_wait_accepts_process_that_already_exited` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:431 `test_apply_waits_then_replaces_onedir_and_restarts_new_executable` | v0.5.0 | v0.5.0 | feat(发布): 改用 onedir ZIP 并统一调度交互，更新至 0.5.0 | （无 docstring） |
| `tests/test_update.py:451 `test_replace_failure_restores_backup_and_restarts_old_version` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:479 `test_wait_failure_preserves_files_and_never_restarts` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:499 `test_logging_initialization_failure_does_not_start_update` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:513 `test_checksum_asset_has_small_limit_and_strict_format` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:532 `test_restart_passes_temporary_updater_cleanup_location` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:555 `test_post_wait_cleanup_metadata_failure_restarts_old_version` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:575 `test_cleanup_thread_start_failure_is_logged_not_raised` | v0.3.0 | v0.5.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
| `tests/test_update.py:587 `test_cleanup_waits_for_updater_and_never_breaks_restarted_app` | v0.3.0 | v0.3.0 | fix(发布): 加固日志更新并完善 0.3.0 交互 | （无 docstring） |
