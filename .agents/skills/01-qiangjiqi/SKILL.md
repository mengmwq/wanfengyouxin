---
name: 01-qiangjiqi
description: AutoDL.Art 抢机器、抢卡、租 5090、按终端号开实例、查余额、实例列表、抢占进度、6008 端点、开关机与释放。也识别 01-qianjiqi、autod。写提示词、剪辑、查询账单明细或向现有端点提交视频不触发抢卡。
---
# AutoDL 算力管理

在本技能 scripts 目录运行 Python 3.9+（macOS/Linux）。只用 retry_until_available.py 管理实例。create_instance.py 是内部创建器，单独调用仅可用 --dry-run 预览。默认沿用模板 5090-p 单卡、应用 spcwDDc6XW v9.47，正式租用前核对是否仍适用。

## 账号与本地数据

- 命名账号从 ~/.config/wanfeng/autodl/tokens.json 取值，格式为账号名到 Token 字符串的 JSON 对象。可用 AUTODL_PROFILES 指向用户指定的已有文件。只有用户明确指定使用参考模板账号时，才可将它设为 "$HOME/Desktop/参考skills/short-drama-template/.agents/skills/01-qiangjiqi/autodl/tokens.json"。只读取账号键名供选择，不输出或复制密钥。配置文件权限建议 600。使用已有 AUTODL_TOKEN 时指定账号 @env。
- 状态、端点和锁在 ~/.local/state/wanfeng/autodl/。查进度读抢占状态.json 和当前会话输出，核对账号、时间和任务。文件是缓存，不能证明仍在运行。其他项目独立脚本不共享此锁。

## 操作

以下命令中 account 是本次选择的账号名，id 是完整实例 ID。操作、账号、台数或目标不明时只补问缺项。仅查余额或机器时执行相应只读命令即可。

```bash
python3 retry_until_available.py --token-name "$account" --balance
python3 retry_until_available.py --token-name "$account" --list
```

新抢或开机前查看余额和现有机器，余额不正或结果不明就停止。明确计费账号、数量、配置及用户租用意图。有机器时说明可复用。每次只选一项，不批量执行下列示例。

|在 python3 retry_until_available.py --token-name "$account" 后追加|含义|
|---|---|
|--count 1|新抢 1 台，支持 1 至 10 台，已有机器不计入|
|--terminal 2 4|按指定终端编号抢占，已占用则停止|
|--power-on "$id"|启动已关机机器，按量计费|
|--shutdown "$id"|核对运行任务和目标后关机，保留实例|
|--release "$id"|不可恢复，明确告知后凭用户确认的完整 ID 释放，运行中会先关机|

只有明确要求同时抢才在 count 或 terminal 后加 --parallel。顺序模式默认逐台。仅明确缺货时每台最多请求 60 次、间隔 5 秒。结果不明时核实后停止，不另开循环。保存进程会话并跟进到完成。用户要求停止时中断该会话，确认退出，再查列表核实在途请求，不自动释放已创建机器。

交付逐台列名称、实例 ID、状态、已核实的 6008 地址。超时、部分成功或地址缺失时重新查列表，禁止拿旧地址补齐或直接重抢。仅在用户要求时将实时端点交给视频生成工具。提示仍在计费的机器。离线自检用 python3 -B test_endpoints.py。

## H3 交接

向 05-scsp 交接账号别名和完整实例 ID，不传 Token。其 --account 和 --instance 会调用本脚本 --endpoint-for 实时核对，仅返回所选运行实例的 JSON，不触发租卡、开机或关机。端点尚未就绪时继续查询原实例。提交、补下载和管理机器分别记录。
