# Minecraft 模组开发技能库

<!-- AUTO:badges:start -->

[![主分支检查](https://github.com/HarrytheCake/skills-minecraft/actions/workflows/check.yml/badge.svg?branch=main&event=push)](https://github.com/HarrytheCake/skills-minecraft/actions/workflows/check.yml)
[![Lite: 30 项技能](https://img.shields.io/badge/Lite-30%20skills-216e4e)](#lite)
[![Full: 38 项技能](https://img.shields.io/badge/Full-38%20skills-5145a5)](#full)
[![Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-40536b)](LICENSE)

<!-- AUTO:badges:end -->

[English](README.md) · **简体中文** · [安装](#安装) · [技能列表](#技能列表) · [验证情况](#验证情况) · [更新日志](CHANGELOG.md)

让编程智能体先看懂 Minecraft 项目，再动手修改。你可以让它移植 Fabric 模组、排查 NeoForge 崩溃、检查 Forge 发布包，也可以让它为可运行的版本编写玩家指南、制作展示短片。

![按 16×16 Minecraft 物品绘制的霜刃弯刀、三文鱼握寿司、西瓜和扳手，各自放在物品栏格子里](docs/images/example-items.png)

![按 Minecraft 方块绘制的电池箱、粉碎机和电炉，分别为待机和工作状态](docs/images/example-machines.png)

*开发[美术技能](#art美术)期间由智能体制作：物品为逐像素绘制，机器分别展示待机和工作状态。*

## 第一次做模组？（Beta）

不需要会写代码，也不需要了解模组开发。打开 [Claude Code](https://code.claude.com/docs/en/overview)，粘贴下面这段话，把最后的想法换成你自己的：

```text
按照 https://github.com/HarrytheCake/skills-minecraft 的 README 安装里面的 Minecraft 技能。
装好后不用等重启，直接阅读其中的 mc-first-mod 技能，带着我一步步做。
我从来没做过模组。我的想法：做一个魔法模组
```

智能体会先问几个简单的问题，再告诉你需要安装什么，然后做出一个可以在游戏里试玩的小版本。已经装过这些技能的话，直接说“我想做一个魔法模组”就行。以后想接着做，说“继续做我的第一个模组”。

**目前是 Beta 版。** 我们测试过它的开头，还没有和真正的新手完整走过一遍。遇到问题请[告诉我们](https://github.com/HarrytheCake/skills-minecraft/issues)。

## 选择版本

<!-- AUTO:profiles:start -->

| 版本 | 当前代码中的插件 | 技能总数 | 其中 Beta |
|---|---|---:|---:|
| **Lite** | [`mc-modding` 0.24.1](.claude-plugin/plugin.json) | 30 | 14 |
| **Full** | [`mc-modding` 0.24.1](.claude-plugin/plugin.json) + [`mc-creator` 0.18.0](creator/.claude-plugin/plugin.json) | 38 | 22 |

<!-- AUTO:profiles:end -->

### Lite

**开发和发布模组或整合包。** 包括代码、测试、游戏内美术、任务、平衡、README 和自动发布。已经安装 `mc-modding` 的用户就是 Lite。

> 试一试：“对照已发布的文件，核对 README 里的加载器和版本。标出声称支持但没有测试记录的组合。”

### Full

**在 Lite 上增加玩家指南和展示视频制作。** [创作技能](#full-专属创作工具beta) 可以规划运镜、录制无声预览、剪辑视频、制作旁白与封面、检查成片并预览社交平台公告。安装插件不会自动启动服务器或连接账号。

> 试一试：“为这台机器设计一个六秒的展示镜头，拍清楚输入、启动和产出。我还没连接编辑器。”

**使用 Full 不必下载大型模型。** 在仓库目录中运行 `python scripts/export_profile.py full --size` 可查看未压缩的导出文件总大小（Lite 改用 `lite`）。[外部工具和缓存另计](skills/beta/mc-environment/FOOTPRINT.md)。制作封面可以直接使用游戏截图，也可以在明确授权后使用云端编辑服务，无需下载本地模型权重。

安装时选择版本。**Beta** 表示技能仍在完善，不代表仅限 Full。上表数据来自当前分支的插件清单，顶部的实时检查徽章则对应 `main` 分支的推送。

## 安装

每个智能体**只选一种**安装方式。以 Claude Code 为例，先安装 Lite：

```sh
claude plugin marketplace add HarrytheCake/skills-minecraft
claude plugin install mc-modding@skills-minecraft
```

需要 Full 时，在同一范围内加装创作插件：

```sh
claude plugin install mc-creator@skills-minecraft
```

加 `--scope project`（项目共享设置）或 `--scope local`（仅当前工作副本）可限定安装范围。新开会话后试试上面的提示词。退回 Lite 时只需在原范围内卸载 `mc-creator` 并重启智能体。

<details>
<summary><strong>Codex、GitHub Copilot、Gemini CLI 和 Antigravity</strong></summary>

### Codex（插件，启动时更新）

```
codex plugin marketplace add HarrytheCake/skills-minecraft
codex plugin add mc-modding@skills-minecraft
# 仅 Full：
codex plugin add mc-creator@skills-minecraft
```

### GitHub Copilot（CLI 和 VS Code）

```
copilot plugin marketplace add HarrytheCake/skills-minecraft
copilot plugin install mc-modding@skills-minecraft
# 仅 Full：
copilot plugin install mc-creator@skills-minecraft
```

在 VS Code 里：运行 **Chat: Install Plugin From Source**，填入 `https://github.com/HarrytheCake/skills-minecraft`。

### Gemini CLI（重新运行即可更新）

```
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/dev
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/art
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/beta
# 仅 Full：
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path creator/skills/beta
```

### Antigravity CLI（`agy`）

本仓库本身就是一个 Antigravity 插件（`.antigravity-plugin/plugin.json`），克隆后安装：

```
git clone https://github.com/HarrytheCake/skills-minecraft.git
agy plugin install ./skills-minecraft      # 更新：git -C skills-minecraft pull，然后重新安装
# 仅 Full：
agy plugin install ./skills-minecraft/creator
```

已经在 Claude Code 里装了插件？用 `agy plugin import claude` 直接导入即可。

</details>

<details>
<summary><strong>文件夹安装（DeepSeek Harness、npx skills 等）</strong></summary>

在克隆仓库根目录，用 Python 3.9+ 运行下面一条命令。输出目录必须为空或不存在，建议放在仓库外：

```sh
python scripts/export_profile.py lite --out ../mc-lite
python scripts/export_profile.py full --out ../mc-full
```

把所选版本导出的 `skills/` 下的技能文件夹复制到智能体的技能目录（dsh 项目用 `.agents/skills/`），或用 `npx skills@latest add ../mc-full -a universal` 安装 Full（Lite 改用 `../mc-lite`）。保留导出包的 `LICENSE` 和 `NOTICE`。递归安装整个仓库可能发现两个插件的技能。切换或更新时重新导出至新目录，只替换本仓库安装的技能；退回 Lite 时同时移除下表中的创作技能。

### 不支持技能的智能体

在项目的智能体说明文件里指向需要的技能，例如在 `AGENTS.md` 里写：“移植模组前，先读 `https://github.com/HarrytheCake/skills-minecraft/blob/main/skills/dev/mc-porting/SKILL.md`。”也可以直接把 `SKILL.md` 的内容贴进对话。

</details>

### 可选的配套技能

开发模组时，通用工程任务推荐搭配 [mattpocock/skills](https://github.com/mattpocock/skills)（MIT）。比如，用 `diagnosing-bugs` 定位回归问题，再用 `tdd` 先写一个能复现问题的失败测试，然后修复。还可以用 `domain-modeling` 统一项目术语，用 `writing-for-agents` 编写 `AGENTS.md`，用 `pr` 撰写拉取请求说明。

Lite 和 Full 都不包含这些技能。运行 `npx skills@latest add mattpocock/skills`，按需选择技能并勾选 `setup-matt-pocock-skills`，然后在智能体中为每个仓库运行一次 `/setup-matt-pocock-skills`。

## 验证情况

| 功能 | 已验证 | 尚未验证 |
|---|---|---|
| Claude Code | 本地市场安装、技能触发、从 Full 退回 Lite | 其他客户端的插件安装 |
| 文件夹导出 | Lite 和 Full 的文件清单、独立脚本 | 每个下游智能体的自动触发 |
| 启动器查找 | Windows 便携版 Prism 和官方启动器目录标记；用模拟数据验证自定义游戏目录和版本继承 | 官方启动器实机版本选择、其他 MultiMC 分支和非 Windows 默认目录 |
| Fabric 模板与发布 | 使用缓存依赖离线运行 Gradle `clean build`、校验 jar、用样例检查 Wrapper 版本和校验值、比对 GitHub 和 Modrinth 离线发布记录 | 生成 Wrapper、无缓存环境搭建、实机玩法与线上发布 |
| 开发客户端与移植工具 | 模拟前台进程、Java 自测程序、模拟 Windows 调用和虚构映射 | Minecraft 客户端 tick 回调、实机[窗口截图](skills/dev/mc-dev-client-test/WINSHOT.md)和移植后 Mixin 的实际注入效果 |
| 附属模组发布 | 用真实的 Create 6.0.10 jar 核对 NeoForge 附属模组元数据；Forge 与 NeoForge 测试样例 | 线上发布 |
| 方块贴图 | 生成和检查脚本的测试；作者根据渲染图打分 | 方块在游戏中的实际效果 |
| 录制 | 在 Windows 上用 [OBS 窗口采集（Window Capture）](creator/skills/beta/mc-recording/OBS.md) 实录 Minecraft 画面和游戏音频 | OBS 游戏采集（Game Capture）、ImmersiveCinematics 实机预览与游戏内原生镜头导出 |
| 短片制作 | 模拟录制、剪辑、字幕时间轴及黑屏、画面冻结和静音检测 | 编辑器预览与人工内容审核 |
| 封面 | 在模拟画面上排版中英文标题，生成 JPEG 大图和小样 | 图像生成服务与模型 |
| 旁白 | Windows 本地语音（en-US、zh-TW）、WAV 时间对齐与混音 | 发音听审、zh-CN 语音合成 |
| 社交平台 | [离线演练](tests/test_distribution.py)：两个账号分别预览和批准，模拟审核、失败重试和定时发布，均未重复提交 | 真实账号的上传和审核结果 |

详细范围见[验证记录](docs/PLAN.md)。在 [Issues](https://github.com/HarrytheCake/skills-minecraft/issues) 反馈问题时，请注明智能体、安装方式、游戏版本和加载器，并删除日志中的个人信息。

### 装与不装技能的费用和结果

**到目前为止的测试里，Lite 没有让强模型更省钱，也没有让它做对更多。** 六个小型模组任务，各做两次：一次装 Lite 0.22.0，一次不装技能。使用 Claude Code 和 Opus 5.6（high effort），每次都从全新的虚拟机开始（2026-12-24）：

| | 装了 Lite | 没有技能 |
|---|---:|---:|
| 完成的任务 | 6 / 6 | 6 / 6 |
| 按标价计算的费用 | $4.29 | $3.83 |
| 用时 | 36 分钟 | 38.5 分钟 |
| 输出 Token | 81,526 | 78,373 |
| 全部 Token（含缓存） | 280 万 | 217 万 |

任务包括：两个内置库版本冲突导致的服务器崩溃、Mixin 不生效的模组、让专用服务器崩溃的单人模组、从 1.20.4 移植到 1.21.1 的数据包、五种语言的翻译错误，以及可选的模组联动。评分规则在第一次运行前就已定好，结果在真实服务器上检查；翻译任务则由脚本检查并人工阅读。多出的费用约有 40% 来自每次请求都会带上的技能列表，0.22.2 把它缩短了三分之一。

同样的六个任务又用 medium effort 和 Lite 0.22.2 跑了一轮：两边都完成 6 / 6，装 Lite 为 $3.74，不装为 $3.12。两边用 medium effort 都比 high 便宜。

一个大任务：制作可以发布的 Create 附属模组，包含两种新的发电装置（high effort，Lite 0.22.2，2026-12-25）：

| | 装了 Lite | 没有技能 |
|---|---:|---:|
| 通过的检查 | 6 / 7 | 7 / 7 |
| 按标价计算的费用 | $6.01 | $4.46 |
| 用时 | 27 分钟 | 21 分钟 |

两个附属模组都能构建，也都能在真实服务器上产生应力（SU）。文档与实测一致，只有 Lite 那一份的 README 有一处写错：太阳能装置在雷暴中会完全停转，而不是以一半功率运行。加载技能约占 Lite 费用的 4%，其余差距来自额外的工作，主要是测试和文档。详见[测试记录](docs/PLAN.md#create-add-on-with-and-without-lite-0222-2026-12-25)。

更早的一组测试（Opus 5.5，只问这台电脑上有哪些模组开发工具）结果相反：装 Lite 为 $0.42、48 秒，不装为 $0.51、75 秒。每边只跑一次，差距可能只是运气。小任务的详情见[测试记录](docs/PLAN.md#six-small-tasks-with-and-without-lite-0220-2026-12-24)。

## 技能列表

技能采用开放的 **Agent Skills** 格式。技能正文为英文，支持自动选择技能的智能体通常也能用中文触发。项目特有的远程仓库、发布流程和规则请写在项目自己的智能体说明文件里。

### dev（开发）

| 技能 | 什么时候用 |
|---|---|
| [`mc-intake`](skills/dev/mc-intake/SKILL.md) | 智能体第一次接触某个 Minecraft 项目，或者请求里没说版本和加载器 |
| [`mc-porting`](skills/dev/mc-porting/SKILL.md) | 跨版本或加载器移植模组，使用[本地 Yarn 与 Mojang 映射检查 Mixin 字符串](skills/dev/mc-porting/MIXIN-STRINGS.md) |
| [`mc-dev-client-test`](skills/dev/mc-dev-client-test/SKILL.md) | 验证游戏内行为、[运行开发客户端](skills/dev/mc-dev-client-test/SMOKE.md)、截取游戏窗口，另行核对已安装 jar 本次客户端和专用服务器的测试证据 |
| [`mc-crash-diagnosis`](skills/dev/mc-crash-diagnosis/SKILL.md) | 游戏崩溃、Mixin 注入失败、模组加载不了，或者模组之间冲突 |
| [`mc-instance`](skills/dev/mc-instance/SKILL.md) | 核对 [Prism、MultiMC 和官方 Java 版启动器实例](skills/dev/mc-instance/LAUNCHERS.md)中的模组、配置和日志 |
| [`mc-licence-check`](skills/dev/mc-licence-check/SKILL.md) | 要发布、打包、移植或借用别人的模组、代码、美术素材或文本 |
| [`mc-library-choice`](skills/dev/mc-library-choice/SKILL.md) | 按需求选择加载器 API、前置库或整合包工具，核对当前可用性 |
| [`mc-resource-pack`](skills/dev/mc-resource-pack/SKILL.md) | 检查资源包或模组 jar 中缺失的贴图、模型、精灵图、声音和语言文件 |
| [`mc-datapack`](skills/dev/mc-datapack/SKILL.md) | 检查数据包格式、目录名、函数、标签、配方、战利品表和世界生成 |
| [`mc-mixin`](skills/dev/mc-mixin/SKILL.md) | 选择注入点、核对客户端和服务端配置，评审高风险注入 |
| [`mc-performance`](skills/dev/mc-performance/SKILL.md) | 复现卡顿，用 spark 或 JFR 分析，对照基线噪声比较帧时间 |
| [`mc-translation`](skills/dev/mc-translation/SKILL.md) | 检查翻译键、参数、回退文本，以及长字符串和中日韩文字的排版 |
| [`mc-mod-compat`](skills/dev/mc-mod-compat/SKILL.md) | 检查必需前置、缺失依赖以及 JEI、Jade 等可选联动的加载安全性 |
| [`mc-mod-ci`](skills/dev/mc-mod-ci/SKILL.md) | 自动构建模组，检查发布配置，发布到 GitHub、Modrinth 或 CurseForge |
| [`mc-quests`](skills/dev/mc-quests/SKILL.md) | 编辑 FTB 任务书，自动布局、三方合并并检查引用 |

### art（美术）

| 技能 | 什么时候用 |
|---|---|
| [`minecraft-style-art`](skills/art/minecraft-style-art/SKILL.md) | 制作原版或指定模组风格的模型和像素贴图。参考获准使用的同类物品设计原创物品图标，绘制[斜向工具、窄刃武器和弓的拉弓阶段](skills/art/minecraft-style-art/HELD-ITEMS.md)，绘制[机器、自然方块和建筑方块](skills/art/minecraft-style-art/BLOCKS.md)并预览整个方块，[选定两种材质、画好正面开口](skills/art/minecraft-style-art/BLOCKS.md#machines-and-devices)即可生成机器的六个面，用调色板和字符行逐像素绘制，并通过自动生成的预览图检查轮廓、配色、光照、杂点和平铺效果 |

本页开头的机器是其中三台[示例机器](skills/art/minecraft-style-art/examples)，由智能体使用本技能的脚本绘制，每台机器都是一个可以编辑的小型 JSON 文件。

- **一个文件生成一台机器。** 选好两种机身材质，画出开口，[`machine_block.py`](skills/art/minecraft-style-art/scripts/machine_block.py) 就会生成六个互相衔接的面和工作状态。需要更细的控制时，可以使用[图层和蒙版](skills/art/minecraft-style-art/BLOCKS.md#layers-and-masks)。
- **给现成的方块换色。** [`block_styles.py`](skills/art/minecraft-style-art/scripts/block_styles.py) 可以把附带的石头、泥土、大理石等开放许可方块，或你自己游戏里的方块，改成新的颜色。
- **不限于某一个模型。** 三个模型按同一份指南绘制了同一个电池箱。作者给 Claude Opus 5.6 打 8 分（满分 10 分），DeepSeek Flash 6.5 分，Claude Sonnet 5.6 5 分。每个模型只跑了一次，由一个人评分，而且评分时知道是哪个模型画的，所以仅供参考。详见[测试记录](docs/PLAN.md#blocks-from-scratch-2026-12-26)。

### beta（测试中）

两个版本都包含以下技能。它们仍在完善中，或也适用于 Minecraft 以外的项目。

| 技能 | 什么时候用 |
|---|---|
| [`mc-workflow`](skills/beta/mc-workflow/SKILL.md) | 协调发布准备、从中断处恢复，检查哪些产物需要重新构建 |
| [`mc-first-mod`](skills/beta/mc-first-mod/SKILL.md) | 带从没做过模组的人，把一个模糊的想法变成第一个能玩的模组 |
| [`mc-environment`](skills/beta/mc-environment/SKILL.md) | 查找标准安装和便携版实例，核对 Java 和 Gradle 版本要求，估算下载量与磁盘占用 |
| [`mc-scaffold`](skills/beta/mc-scaffold/SKILL.md) | 为附属模组选择兼容的前置版本并核对成品依赖，或生成独立的 Fabric Java 项目 |
| [`mc-release`](skills/beta/mc-release/SKILL.md) | 筹备首次发布，用已测试的单版本 Fabric jar，或连同已测试前置模组的 Forge / NeoForge 附属模组，核对 GitHub 或 Modrinth 发布记录快照和独立下载的文件 |
| [`mc-gui-design`](skills/beta/mc-gui-design/SKILL.md) | 在不同界面尺寸和语言下设计屏幕、菜单和 HUD |
| [`mc-sides`](skills/beta/mc-sides/SKILL.md) | 检查客户端专用代码、网络通信，以及模组和整合包的端标记 |
| [`mc-gametest`](skills/beta/mc-gametest/SKILL.md) | 按加载器选择 JUnit、无界面 GameTest 或客户端测试并接入 CI |
| [`mc-game-bridge`](skills/beta/mc-game-bridge/SKILL.md) | 借助可选的 [cake-minecraft-mcp](https://github.com/HarrytheCake/cake-minecraft-mcp) MCP 服务，在运行中的开发客户端里试用功能、点击界面或测试 KubeJS 脚本 |
| [`mc-datagen`](skills/beta/mc-datagen/SKILL.md) | 用代码生成模型、战利品表、配方、标签和语言文件，并让生成结果和代码保持一致 |
| [`mc-readme`](skills/beta/mc-readme/SKILL.md) | 编写项目 README 和模组发布页，添加 GitHub 徽章、自动更新兼容性表，检查本地链接及翻译 |
| [`mc-pack-ci`](skills/beta/mc-pack-ci/SKILL.md) | 导出 packwiz `.mrpack`，与正在使用的实例比对，避免漏掉游戏内修改的任务和配置，测试发布凭据并核对已发布的整合包 |
| [`mc-inspect`](skills/beta/mc-inspect/SKILL.md) | 只读检查游戏和加载器版本、前置模组元数据与 Java API 签名、本地 jar 中的物品参考、整合包 ID、配方、任务、贴图和多方块定义。[对比像素画风格，查看概念图缩小后会丢失哪些细节](skills/beta/mc-inspect/VISUAL.md)。 |
| [`game-balancing`](skills/beta/game-balancing/SKILL.md) | 在试玩前模拟进度、掉落率、难度和经济系统 |

### Full 专属：创作工具（beta）

| 技能 | 什么时候用 |
|---|---|
| [`mc-guide`](creator/skills/beta/mc-guide/SKILL.md) | 为特定版本编写玩家指南，核对前置条件、操作步骤和游戏内结果 |
| [`mc-cinematics`](creator/skills/beta/mc-cinematics/SKILL.md) | 录制前规划运镜，可通过 ImmersiveCinematics Editor 的 MCP 服务编辑展示片时间轴 |
| [`mc-recording`](creator/skills/beta/mc-recording/SKILL.md) | 录制 ImmersiveCinematics 无声预览，控制 Windows 上的 OBS 专用场景录制游戏画面和声音，或检查实验性镜头导出 |
| [`mc-video`](creator/skills/beta/mc-video/SKILL.md) | 剪辑录屏并生成 SRT 字幕；本地渲染 MP4 需另装 FFmpeg（含 libx264）和 ffprobe |
| [`mc-narration`](creator/skills/beta/mc-narration/SKILL.md) | 按预设切换 TTS 模型和命令行语音，试听单句，按剪辑时间轴编排旁白并混入获准使用的游戏声音 |
| [`mc-thumbnail`](creator/skills/beta/mc-thumbnail/SKILL.md) | 用截图或视频帧在本地排版，生成封面与手机尺寸小样，也可导入已授权的背景图 |
| [`mc-video-review`](creator/skills/beta/mc-video-review/SKILL.md) | 核对 MP4 成片、音轨、SRT 字幕、剪辑时间轴和封面，标出可疑片段供回放，另行人工核查隐私 |
| [`mc-social-publish`](creator/skills/beta/mc-social-publish/SKILL.md) | 编写 YouTube 和 B 站视频简介并逐个批准上传，或通过 AiToEarn MCP、Social-Auto-Upload 投稿 |

### 可选集成与致谢

Full 不连接账号也能使用。以下项目均未打包进插件，安装时不会自动启动。编辑器实机连接和真实投稿尚未验证。

- **运镜：** [SanZiNEO/ImmersiveCinematics](https://github.com/SanZiNEO/ImmersiveCinematics) 提供游戏内镜头，[SanZiNEO/ImmersiveCinematicsEditor](https://github.com/SanZiNEO/ImmersiveCinematicsEditor) 提供时间轴和本地 MCP 服务。[连接编辑器](creator/skills/beta/mc-cinematics/MCP.md) 后可编辑关键帧，录屏需另行完成。录制后由 [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) 渲染和检查视频。
- **录制和旁白：** [FFmpeg](https://github.com/FFmpeg/FFmpeg) 无需二次编码即可封装游戏预览，也可混合旁白。[Windows System.Speech](https://learn.microsoft.com/dotnet/api/system.speech.synthesis.speechsynthesizer) 为可选项，各平台均可使用编号音频片段。可选用 [OBS Studio](https://github.com/obsproject/obs-studio) 在 Windows 上采集游戏画面和声音，通过 [obs-websocket](https://github.com/obsproject/obs-websocket) 协议在本地控制录制。[固定帧率镜头导出](creator/skills/beta/mc-recording/NATIVE.md) 需要单独构建实验版模组。Windows 上的 OBS 窗口采集已通过实机验证，包括游戏音频。原生镜头导出尚未在游戏中验证。
- **语音预设：** 通过 FFmpeg Flite 或可信的本地命令行工具[切换模型或试听单句](creator/skills/beta/mc-narration/VOICES.md)。参数示例参考了 [nazdridoy/kokoro-tts](https://github.com/nazdridoy/kokoro-tts) 和 [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl)，未打包或实测其模型。
- **封面与成片检查：** [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) 用于标题排版、制作小样和扫描成片。可选背景的[候选方案对比](docs/THUMBNAILS.md) 参考了 [OpenMOSS/MOSS-Image](https://github.com/OpenMOSS/MOSS-Image) 的布局控制说明、[Comfy-Org 工作流模板](https://github.com/Comfy-Org/workflow_templates) 和 [ComfyUI](https://github.com/Comfy-Org/ComfyUI) 的节点实现，对比本地 Krea 2、MOSS 与云端 GPT Image。插件不安装图像生成器。
- **联网发布：** [yikart/AiToEarn](https://github.com/yikart/AiToEarn) 提供[分区 MCP 连接](creator/skills/beta/mc-social-publish/aitoearn.md)。本地脚本登记待处理任务，由已获授权的智能体核对渠道能力并提交。
- **双平台视频：** [编写中英文简介并逐个确认投稿](creator/skills/beta/mc-social-publish/VIDEO.md)。YouTube 使用官方数据 API，[B 站原生投稿脚本](creator/skills/beta/mc-social-publish/BILIBILI.md) 通过开放平台 OAuth 授权，支持自定义封面和审核状态查询。也可另选 [biliup](https://github.com/biliup/biliup) 命令行工具。已在 YouTube 和 biliup 实测并核对私密投稿的可见性。公开投稿和 B 站原生投稿尚未实测。
- **本地命令行：** [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) 提供[可选上传工具](creator/skills/beta/mc-social-publish/SAU.md)，此处仅支持立即公开发布 MP4 到抖音、小红书、快手和 YouTube。需另行核对账号和发布结果。此路径不支持 B 站。

## 参与贡献

修改插件清单后，先运行 `python scripts/readme_status.py` 预览，再加 `--write` 同步两种语言的自动生成区域。CI 会检查这些区域是否过期，以及本地链接是否有效。

```sh
python scripts/check_skills.py
python scripts/readme_status.py --check
python -m unittest discover -s tests
```

请先读 [`AGENTS.md`](AGENTS.md)（技能怎么写）和 [`SCOPE.md`](SCOPE.md)（什么内容可以收录），这两份文件是英文的。后续计划见 [`docs/PLAN.md`](docs/PLAN.md)。

## 许可证和致谢

[Create](https://github.com/Creators-of-Create/Create) 和 [Create Fabric](https://github.com/Fabricators-of-Create/Create) 的加载器元数据和 API 声明是[附属模组评测](docs/ZERO-SHOT.md)的参考。另用 [Create Central Kitchen](https://github.com/DragonsPlusMinecraft/CreateCentralKitchen) 和 [Create: New Age](https://gitlab.com/antarcticgardens/create-new-age) 的实际发行包只读核对附属模组的依赖声明。仓库不含这些模组的二进制文件或源码。

新项目模板采用 [FabricMC/fabric-loader](https://github.com/FabricMC/fabric-loader) 的入口接口、[FabricMC/fabric-loom](https://github.com/FabricMC/fabric-loom) 的 Minecraft 构建插件和 [gradle/gradle](https://github.com/gradle/gradle) 的 Wrapper。工具需另行安装，仓库不包含二进制文件。

状态徽章采用 [GitHub Actions](https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge) 和 [badges/shields](https://github.com/badges/shields)。`mc-readme` 按 [Modrinth 版本接口](https://docs.modrinth.com/api/operations/getprojectversions/) 读取发布记录。

插件布局参考了 [mattpocock/skills](https://github.com/mattpocock/skills)。项目初始问题和版本分组的思路来自 [sikadi233-hub/minecraft-dev](https://github.com/sikadi233-hub/minecraft-dev) 和 [mc-dev](https://github.com/sikadi233-hub/mc-dev)。投稿与正式发布的状态区分参考了 [biliup/biliup](https://github.com/biliup/biliup)，它也是可选的外部上传工具，本仓库未打包。

物品栏图标研究测试了 [Pixagram 的 Smart Downscaler](https://github.com/pixagram-blockchain/smart-downscaler)，并与普通缩放的效果作了比较。技能不依赖该工具，也未打包该工具。

[方块美术示例图](skills/art/minecraft-style-art/examples/CREDITS.md)采用 [malcolmriley/unused-textures](https://github.com/malcolmriley/unused-textures)（CC BY 4.0）和 [TechReborn](https://github.com/TechReborn/TechReborn)（MIT）的贴图。[九个可换色的基础方块](skills/art/minecraft-style-art/bases/CREDITS.md)来自 malcolmriley/unused-textures 和 [Tinkers' Construct](https://github.com/SlimeKnights/TinkersConstruct)（MIT）。编写方块指南时还研究了 [Mekanism](https://github.com/mekanism/Mekanism) 和 [Minetest Game](https://github.com/luanti-org/minetest_game) 的贴图，仓库不含这些贴图。

Apache-2.0（见 [`LICENSE`](LICENSE)）。外部素材的致谢写在 [`NOTICE`](NOTICE) 里。Minecraft 是 Mojang Synergies AB 的商标；本项目与 Mojang 和 Microsoft 没有关联。
