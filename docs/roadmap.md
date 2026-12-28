# 待做和不做

## 待做，按价值排序

1. **出牌 AI**：升本比真人慢，后期能到哪还不知道。进展和计划在 [ai/EXPERIMENTS.md](../ai/EXPERIMENTS.md)。
2. **模拟输入还缺的**：卡面和日志都不写计数的英雄技能（写了的由 `sim/src/side.rs` 的 `power_counter` 反推）。日志里会变而我们没读的，用 `tools/unread.py` 列。
3. **悬停卡补全**：对手的神明（`SecretDeityDnt` 的 `BACON_EVOLUTION_CARD_ID`）、投降或掉线（tag 3479）、饰品和任务奖励。
4. **边界情形实测**：
   - 双人模式的排行榜悬停：位置应该是队伍名次 × 2 − `BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT`，头像画在哪要一张双人的截图。胜率要引擎会打接力的战斗。
   - 投降后 HDT 记的名次；观战；英雄重随（同一实体 `CHANGE_ENTITY` 换卡，`BACON_NUM_MULLIGAN_REFRESH_USED`）。
5. **截图核对**：酒馆老板的按钮和金币位置；英雄选项上的小标记、悬停卡的位置（商店卡上的已核对）；游戏是不是一直显示异常规则（是的话就不再显示）。
6. **攻略里的变体**：一篇攻略写几种成型方向，节点分别统计。
7. **去中心化的下一步**：见 [decentralization.md](decentralization.md) 的“以后”。

## 不做

- 给“同一大厅有别人作证”的对局加权：造假的人自己就能凑齐几个证人，理由见 [decentralization.md](decentralization.md)。
- 悬停是哪个头像：光标位置已经够用。
- Mac 上读内存（要管理员授权）；Intel 芯片的 Mac。
- 排位分数（没有玩家在意，2026-12-26 去掉）；对手昵称、双人模式队友的阵容。
- “断线重连”跳过动画：在干预连接。
- 引擎还原不了的不猜：异常规则、对手的神明大小。
