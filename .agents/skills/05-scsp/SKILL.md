---
name: 05-scsp
description: 《晚风有信》H3 视频离线预检、AutoDL 6008 端点选择、Zealman 面板及 ComfyUI 提交、批量生成、轮询、下载和按 prompt_id 续查。仅写提示词或租卡时使用对应上游技能。
---

# H3 视频执行

[《晚风有信》按戏选招](../../../AGENTS.md#按戏选招)　仅在项目视频预检和成片交接时使用。提交前比对索引第四节与本组决定，核角色切片、锁脸与表情自由度、时长及声画要求。下载后用源镜号交给 short-drama-production 核对移焦落点、空间光向、道具、反应时序和气口。记录实际偏差；采用后才交 wf-frames。查机器和补下载无需重新创作。

项目根运行，设 `cli=.agents/skills/05-scsp/scripts/u08.py`，md 为实际正式稿路径。只读规则、试写或预检不授权上传。以下示例按任务选用，不顺序重复提交。

## 选择工作流

默认沿用模板 U00、0.4MP、16:9，项目画幅或用户指定优先。用 `python3 "$cli" workflows` 看本地参数。U00 最多 18 秒（正戏最多 15 秒，可另带 3 秒站位镜），U22/U08/U30/U06V9 最多 15 秒。U06 直连与 U0X 模板另见 references 下节点说明。用户选定的工作流在校验与执行时保持一致。普通参考图槽无法保证首尾帧锁定，I2VA/FL2VA 只预检，实际提交前须有支持对应绑定的工作流。参见[连续性排查](references/成片连续性排查.md)。

## 预检和选机

1. 用 [出词入口](../h3-prompt-md/SKILL.md) 核对就绪状态、组号、文件路径、授权素材和画幅。按 short-drama-production 的完整版本与协作边界核对视频目录的 u08_tasks.jsonl，已有同版任务先续查；提交者重读生效稿并确认写入者已结束本组修订，不与同版改稿并行。旧版任务不冻结未提交的新版本，已提交输入不原地修改。项目稿名用 01A_内容.md，合并场稿用集目录下的 02_场稿.md，拆分组可用 01A1 等编号，旧目录仍支持场稿和 docs。独立稿可单文件检查。
2. 运行 `python3 "$cli" run --md "$md" --workflow u00 --aspect 16:9 --dry-run`。仅明确需要配乐设计时校验与执行均附 --with-music。默认无配乐便于混音。不要用纯文本绕过项目校验。
3. 明确要求生成时，按 [AutoDL](../01-qiangjiqi/SKILL.md) 选择已授权账号及实例，无运行机器不自动开机。令 account、id 为别名和完整实例 ID。运行 `python3 "$cli" --account "$account" --instance "$id" status`，再用相同前缀执行 workflows --check 核对目标工作流。若用户直接给出可信面板地址，可将账号实例两项替换为 --endpoint "$url"。不混用账号、不向未知地址传素材。
4. 检查任务中不需要的旧素材没有留在引用表，视频与声线均已获准用于本任务。换机、换模型或延迟启动后重新核对。

## 执行与恢复

- 提交并跟进到下载用 `python3 "$cli" --account "$account" --instance "$id" run --md "$md" --workflow u00 --aspect 16:9 --no-auto-free`。只入队用 submit 替换 run。不要为同一组执行两种命令。多机重复 --instance，run 后用 --batch 代替 --md，列出多个独立就绪文件，按端点分配，同机串行。
- 面板任务续查用 `python3 "$cli" --account "$account" --instance "$id" poll "$pid" --panel --out "$out"`。out 为原视频目录，原始 U06 直连不带 --panel。U0X 使用 --panel。网络异常先查账本和原机队列，不能确定是否入队时不重发。轮询超时不代表远端停止。
- 《晚风有信》按集统一下载，提交、续查和补下载都用同一目录，例如 `--out 04_分集制作/E01/视频`。同集不同场、重拍版本都直接放在这里。逐组报告工作流、实例、prompt_id、文件及异常，失败组单列。日志含临时端点，仅本地保留。交回实片验收，按采用剪点调用 [wf-frames](../wf-frames/SKILL.md)。不自动关机或释放，提醒运行中的计费实例。
- 离线测试用 `python3 -B .agents/skills/05-scsp/scripts/test_bridge.py`，本地回环模拟面板，需 OpenCV、NumPy、imageio_ffmpeg。生产提交脚本使用标准库。
