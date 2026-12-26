---
name: davinci-independent-voice-audio
description: Use DaVinci Resolve MCP whenever the user asks to process, clean, enhance, batch, or export human-voice/audio files in Resolve, especially with the user's zz6 clip/Fairlight chain and audio render preset; keep every file independent, preserve originals, and head-sync by default. Do not use GUI automation for this workflow.
---

# DaVinci 独立人声音频

版本 0.1.0

## 适用范围

用户要把多条人声音频分别送进 DaVinci Resolve，套用已有的片段、Fairlight 和导出预设，并让每条输出保持独立时使用。每个输入对应一条独立时间线和一个独立 WAV；绝不把多条输入拼成一个文件，也不修改原始媒体。

## 绝对入口：必须使用 DaVinci Resolve MCP

这是一个 MCP 工作流，不是 GUI 自动化工作流。

必须优先使用以下工具：

1. `mcp__davinci_resolve__get_resolve_status({})`
2. `mcp__davinci_resolve__get_whats_new({"since":"2025-01-01"})`
3. 如果状态为未运行，使用 `mcp__davinci_resolve__launch_resolve(...)` 后重新检查状态
4. `mcp__davinci_resolve__run_script(...)`，提交 Python 脚本（不是 JavaScript）；`resolve` 和当前 `project` 已预注入，通过 DaVinciResolveScript API 操作项目、媒体池、时间线和渲染队列
5. 只有需要读写 Resolve MCP 沙箱以外的文件时，才使用 `mcp__davinci_resolve__run_script_unsafe(...)`；音频元数据可用外部 `afinfo` 检查

不得把 `mcp__cua_repl`、Playwright、鼠标键盘自动化或 Resolve 导入对话框作为本流程的替代入口。导入窗口卡住、UI 不响应或 MCP 脚本超时，都应拆小 MCP 脚本、重试或报告阻塞，不得改走 GUI。

如果 DaVinci Resolve MCP 工具在当前对话中不可用，或 `get_resolve_status` 显示 Resolve 未运行且 `launch_resolve` 也无法恢复，立即说明“当前对话没有可用的 DaVinci Resolve MCP”，不要用 ffmpeg、GUI 或手工操作冒充完成。

## 默认配置（本次消息明确指定时覆盖）

- 片段音频预设：`zz6人声`（也可能在 UI 中显示为 `zz6 人声`）
- Fairlight 轨道预设：`zz6人声预设`
- Fairlight 模板时间线：`低音量A`。这是自定义 Fairlight 轨道预设无法被 API 枚举时的可靠模板；复制其轨道/总线链，不声称成功调用了未暴露的预设 API
- 音频导出预设：`音频wav_32bit`
- 默认输出位置：每个输入所在文件夹下的 `达芬奇处理音频/`
- 默认文件名：`<原文件名去扩展名>_达芬奇处理.wav`
- 默认时长策略：片头对轨。保留 Resolve 帧边界产生的少量片尾余量，不做采样级裁剪

本次用户消息指定的输入路径、输出目录、后缀、预设和时长模式优先于以上默认值；没有重新指定时直接使用以上配置，不要再次询问已经确定的选项。

## 默认精简执行（保留全部检查）

用户按原录音开头贴齐。默认固定源起点 0 和模板时间线起点，按精确帧率将结束位置向上取整一次。只在片尾多出不足一帧（允许一个采样的计数误差）时直接接受，不为此重导、裁切、补静音、拉伸或移头。输出短于源、片头偏移或中间漂移仍须排查。仅用户明确要求严格时长才做采样级尾部处理。

工程名以用户指定或本机 ~/.config/davinci-independent-voice-audio/project.txt 单行配置为准。未配置时先只读确认工程与模板归属，不能把任意当前工程直接认作目标。配置文件仅保存在本机，不发布。

1. 仍按上文状态、更新顺序进入 MCP。先用 afinfo / ffprobe 读本次原件的采样数与采样率，检查源和目标路径，目标已存在时不得覆盖。记录原件哈希。只在单条普通 WAV、默认输出与默认预设、已确认的人声工程使用快路径。其他情况按下方分步流程。
2. 读取本技能同目录 submit.py。用 Python 字面量安全赋值（字符串用 repr，禁止未转义拼接）前置 expected_project、src、samples、rate、folder、name 六个变量，分别为已确认的工程名、原件绝对路径、整数采样数、整数采样率、绝对输出目录、无扩展名的输出名。把拼好的全文通过 run_script(timeout=60) 提交一次。不要在 shell 执行 Resolve 代码。已有媒体按完整路径复用。此脚本整合预检、复制、切换回读、加队列与启动，仅限已验证模板结构。API 无法枚举时使用模板上的片段属性和轨道链，如实说明。
3. 保存返回值。读取同目录 status.py，前置同一个 expected_project 以及 job、name、src、props、start、frames 的 Python 字面量赋值（props 用 Python 字典，保持布尔值类型）。每次查询都用 run_script，按进度间隔轮询，完成时同时回读。仅 Complete、100% 和 verified=True 后进入下方「完成核验」，不能省略文件核验。对比源与成品首段有效口播的波形或包络，中后段抽检是否漂移，停顿或降噪导致匹配不稳时扩大至有声区间，不能据此自动挪动。保留原有工程保存习惯。
4. 超时、返回异常或不匹配时先只读核对当前工程、媒体池、时间线、队列、目标文件。已有任务只查状态，不整段重跑，不重复导入、排队或覆盖。确认无副作用后再按下方流程从缺失步骤继续。模板、效果或预设不能确认就停止。批量可复用预检，每条仍单独核验。调用次数不设硬上限。

## 分步执行及核验

### 1. 预检

- 先检查 Resolve 状态，再调用 `get_whats_new`，然后才调用 `run_script`。
- 用 Resolve API 读取当前项目、媒体池、时间线名称、渲染预设和 Fairlight 预设可见性。
- 片段/Fairlight/导出预设找不到时停止并报告具体缺项；不要静默换成别的预设。
- 用 `afinfo` 或等价只读检查记录每个输入的采样率、声道、采样数和时长。
- 只处理本次输入的原始音频；排除 `达芬奇处理音频/`、已有 `_达芬奇处理` 文件和其他历史输出。

### 2. 建立独立时间线

对每个输入文件单独执行：

1. 精确路径已在媒体池时直接复用，否则用 `AddItemListToMediaPool` 导入原始媒体，保留原始路径。
2. 复制 `低音量A` 模板时间线，或创建与模板相同的音频轨道结构；删除模板占位片段时保留轨道级和总线级 Fairlight 效果。
3. 从模板实际读取时间线起点、轨道结构和片段属性；不要把某一次项目的帧号硬编码成所有项目的起点。
4. 将当前源文件放到统一时间线起点，不改变速度、音调、源范围或内容。
5. 在当前时间线中应用 `zz6人声` 片段预设。切换时间线后重新读取片段属性，确认设置仍存在；不要只凭“调用返回成功”判断。
6. 每条时间线只能有一个主要音频片段。若为避免 Resolve 帧边界截掉末尾而加一帧保护片段，保护片段只能位于片尾，默认允许它产生极少量余量。
7. 时间线名称必须包含原始文件名，便于渲染和追踪。

### 3. 音频导出

对每条时间线：

1. 加载 `音频wav_32bit`；确认 `ExportVideo=False`、`ExportAudio=True`。
2. 设置用户指定的目标文件夹和 `<stem>_达芬奇处理.wav` 文件名。
3. 只把本次新建的 render job ID 加入并启动；不要删除或启动旧队列任务。
4. 等待本批任务结束，逐个读取 `GetRenderJobStatus`；任何失败、取消或缺失都不能宣称完成。

### 4. 完成核验

至少核验：

- 输出数量与应处理的原始文件数量一致；
- 每个文件名、目录和扩展名正确；
- 原始文件仍存在且未被覆盖；
- 输出是 WAV，采样率、位深和声道符合导出预设；
- 默认片头对轨模式下，输出覆盖原始内容，片尾只允许少量帧边界余量；
- 严格时长模式下，另行按原始 WAV 的精确采样数裁剪/补齐，并再次用 `afinfo` 检查；
- 输出不是空文件或原文件的完全相同副本；
- Resolve 工程中的每条处理时间线仍对应正确的源文件。

## 预设不可见时的边界

Resolve MCP 可能无法枚举用户自定义 Fairlight 预设，即 `GetFairlightPresets()` 返回空结果。这不等于预设不存在：

- 优先使用已配置好的 `低音量A` 模板复制轨道链；
- 可以报告“使用 `低音量A` 模板中已验证的 Fairlight 链”；
- 不得声称调用了一个 API 没有确认成功的 `zz6人声预设`；
- 若模板也不存在或属性无法确认，停止并报告，不得猜测或硬编码另一套效果。

## 性能和失败处理

Voice Isolation、Dialogue Leveler 和 Fairlight 轨道效果会实际渲染；长音频和多个独立时间线按队列顺序执行。预设、模板和起点一旦验证，后续文件直接复用，不重复探索。

如果 MCP 脚本超过默认超时，拆成“预检 / 建时间线 / 加队列 / 查询状态”几段，每段不超过 MCP 允许的最大超时；不要因此切换成 GUI。任何阻塞点都要保留原始文件和已经完成的输出，并明确说明未完成部分。

## 最终交接

报告处理数量、实际使用的片段/轨道/导出预设、输出目录、时长模式、排除的历史输出、核验结果和原始文件保留情况。只有在渲染和核验都完成后，才给出“完成”。
