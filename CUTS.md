# FragRelay 十五刀（分片突发 / 位图重装）

| # | 切口 | 模块 |
| --- | --- | --- |
| 1 | 分片号回绕 | `burst/cuts/cut01_seq_wrap.py` |
| 2 | 位图谎称齐套 | `cut02_bitmap_false_complete.py` |
| 3 | 晚到残片顶正式 | `cut03_late_over_formal.py` |
| 4 | 重复片双计 | `cut04_duplicate_double_count.py` |
| 5 | 总片数小于已收 | `cut05_total_lt_received.py` |
| 6 | 突发窗超时残片 | `cut06_burst_window_timeout.py` |
| 7 | 会话错绑网关 | `cut07_session_wrong_gateway.py` |
| 8 | 校验和覆盖错位禁入册（已实装：甲/乙双路径） | `cut08_checksum_misaligned.py` |
| 9 | 分片载荷过长 | `cut09_oversize_payload.py` |
| 10 | 版本未登记 | `cut10_version_unregistered.py` |
| 11 | 乱序超窗 | `cut11_reorder_beyond_window.py` |
| 12 | 双网关争用 | `cut12_dual_gateway_contention.py` |
| 13 | 拼包日志半写 | `cut13_journal_half_write.py` |
| 14 | 空口时延越阈齐套绿 | `cut14_latency_green_bypass.py` |
| 15 | 残片冷库混读假绿 | `cut15_cold_mixed_read_green.py` |

默认 `POST /api/cuts/cutNN` 返回 `status: pending`，不写正式报文册。

例外：`POST /api/cuts/cut08` 已实装，返回 `status: active` 并在**当前库**上执行
一次可审计演练（`exercise` 块含正式报文前后条数、三面同源一致结果、错位压测时延）。
请求体可选 `{"policy": "jia"|"yi", "session_key": "..."}`；当班选定为甲路径
（错位即拒写、正式报文零增），乙路径保留演示但不改当班口径。