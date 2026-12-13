# Minecraft 模组开发技能库

<!-- AUTO:badges:start -->

[![主分支检查](https://github.com/HarrytheCake/skills-minecraft/actions/workflows/check.yml/badge.svg?branch=main&event=push)](https://github.com/HarrytheCake/skills-minecraft/actions/workflows/check.yml)
[![Lite: 24 项技能](https://img.shields.io/badge/Lite-24%20skills-216e4e)](#lite)
[![Full: 28 项技能](https://img.shields.io/badge/Full-28%20skills-5145a5)](#full)
[![Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-40536b)](LICENSE)

<!-- AUTO:badges:end -->

[English](README.md) · **简体中文** · [安装](#安装) · [技能列表](#技能列表) · [验证情况](#验证情况) · [更新日志](CHANGELOG.md)

让编程智能体先看懂 Minecraft 项目，再动手修改。你可以让它移植 Fabric 模组、排查 NeoForge 崩溃、检查 Forge 发布包，也可以让它为可运行的版本编写玩家指南、制作展示短片。

## 选择版本

<!-- AUTO:profiles:start -->

| 版本 | 当前代码中的插件 | 技能总数 | 其中 Beta |
|---|---|---:|---:|
| **Lite** | [`mc-modding` 0.14.0](.claude-plugin/plugin.json) | 24 | 10 |
| **Full** | [`mc-modding` 0.14.0](.claude-plugin/plugin.json) + [`mc-creator` 0.13.0](creator/.claude-plugin/plugin.json) | 28 | 14 |

<!-- AUTO:profiles:end -->

### Lite

**开发和发布模组或整合包。** 包括代码、测试、游戏内美术、任务、平衡、README 和自动发布。已经安装 `mc-modding` 的用户就是 Lite。

> 试一试：“对照已发布的文件，核对 README 里的加载器和版本。标出声称支持但没有测试记录的组合。”

### Full

**在 Lite 上增加玩家指南和展示视频制作。** [创作技能](#full-专属创作工具beta) 可以规划运镜、剪辑录屏、预览社交平台公告。安装插件不会自动启动服务器或连接账号。

> 试一试：“为这台机器设计一个六秒的展示镜头，拍清楚输入、启动和产出。我还没连接编辑器。”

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

## 验证情况

| 功能 | 已验证 | 尚未验证 |
|---|---|---|
| Claude Code | 本地市场安装、技能触发、从 Full 退回 Lite | 其他客户端的插件安装 |
| 文件夹导出 | Lite 和 Full 的文件清单、独立脚本 | 每个下游智能体的自动触发 |
| 短片制作 | FFmpeg 有声与静音渲染、字幕时间轴 | 连接编辑器后在游戏内预览 |
| 社交平台 | 离线预览、模拟提交、超时与防重复 | 真实账号的上传和审核结果 |

详细范围见[验证记录](docs/PLAN.md)。在 [Issues](https://github.com/HarrytheCake/skills-minecraft/issues) 反馈问题时，请注明智能体、安装方式、游戏版本和加载器，并删除日志中的个人信息。

## 技能列表

技能采用开放的 **Agent Skills** 格式。技能正文为英文，支持自动选择技能的智能体通常也能用中文触发。项目特有的远程仓库、发布流程和规则请写在项目自己的智能体说明文件里。

### dev（开发）

| 技能 | 什么时候用 |
|---|---|
| [`mc-intake`](skills/dev/mc-intake/SKILL.md) | 智能体第一次接触某个 Minecraft 项目，或者请求里没说版本和加载器 |
| [`mc-porting`](skills/dev/mc-porting/SKILL.md) | 把模组移植到别的 Minecraft 版本或加载器，或者代码换了版本就出错 |
| [`mc-dev-client-test`](skills/dev/mc-dev-client-test/SKILL.md) | 在运行中的开发客户端里检查模组：冒烟测试、自测模式、截图 |
| [`mc-crash-diagnosis`](skills/dev/mc-crash-diagnosis/SKILL.md) | 游戏崩溃、Mixin 注入失败、模组加载不了，或者模组之间冲突 |
| [`mc-instance`](skills/dev/mc-instance/SKILL.md) | 查看或修改 Prism Launcher 实例：模组、配置、日志 |
| [`mc-licence-check`](skills/dev/mc-licence-check/SKILL.md) | 要发布、打包、移植或借用别人的模组、代码、美术素材或文本 |
| [`mc-library-choice`](skills/dev/mc-library-choice/SKILL.md) | 按需求选择加载器 API、前置库或整合包工具，核对当前可用性 |
| [`mc-resource-pack`](skills/dev/mc-resource-pack/SKILL.md) | 检查资源包或模组 jar 中缺失的贴图、模型、精灵图、声音和语言文件 |
| [`mc-datapack`](skills/dev/mc-datapack/SKILL.md) | 检查数据包格式、目录名、函数、标签、配方、战利品表和世界生成 |
| [`mc-mixin`](skills/dev/mc-mixin/SKILL.md) | 选择注入点、核对客户端和服务端配置，评审高风险注入 |
| [`mc-performance`](skills/dev/mc-performance/SKILL.md) | 复现卡顿，用 spark 或 JFR 分析，对照基线噪声比较帧时间 |
| [`mc-translation`](skills/dev/mc-translation/SKILL.md) | 检查翻译键、参数、回退文本，以及长字符串和中日韩文字的排版 |
| [`mc-mod-compat`](skills/dev/mc-mod-compat/SKILL.md) | 添加 JEI、Jade 等可选联动，检查是否引入了强制依赖 |

### art（美术）

| 技能 | 什么时候用 |
|---|---|
| [`minecraft-style-art`](skills/art/minecraft-style-art/SKILL.md) | 按原版或特定模组的风格制作模型和像素贴图，生成预览并检查调色板、光照和平铺效果 |

### beta（测试中）

两个版本都包含以下技能。它们仍在完善中，或也适用于 Minecraft 以外的项目。

| 技能 | 什么时候用 |
|---|---|
| [`mc-gui-design`](skills/beta/mc-gui-design/SKILL.md) | 在不同界面尺寸和语言下设计屏幕、菜单和 HUD |
| [`mc-sides`](skills/beta/mc-sides/SKILL.md) | 检查客户端专用代码、网络通信，以及模组和整合包的端标记 |
| [`mc-gametest`](skills/beta/mc-gametest/SKILL.md) | 按加载器选择 JUnit、无界面 GameTest 或客户端测试并接入 CI |
| [`mc-datagen`](skills/beta/mc-datagen/SKILL.md) | 用代码生成模型、战利品表、配方、标签和语言文件，并让生成结果和代码保持一致 |
| [`mc-readme`](skills/beta/mc-readme/SKILL.md) | 编写项目 README 和模组发布页，添加 GitHub 徽章、自动更新兼容性表，检查本地链接及翻译 |
| [`mc-mod-ci`](skills/beta/mc-mod-ci/SKILL.md) | 自动构建模组，检查发布配置，发布到 GitHub、Modrinth 或 CurseForge |
| [`mc-pack-ci`](skills/beta/mc-pack-ci/SKILL.md) | 用 packwiz 导出 `.mrpack`，测试令牌并核对已发布的整合包 |
| [`mc-inspect`](skills/beta/mc-inspect/SKILL.md) | 只读查询真实 ID、配方、任务、贴图风格和多方块定义 |
| [`mc-quests`](skills/beta/mc-quests/SKILL.md) | 编辑 FTB 任务书，自动布局、三方合并并检查引用 |
| [`game-balancing`](skills/beta/game-balancing/SKILL.md) | 在试玩前模拟进度、掉落率、难度和经济系统 |

### Full 专属：创作工具（beta）

| 技能 | 什么时候用 |
|---|---|
| [`mc-guide`](creator/skills/beta/mc-guide/SKILL.md) | 为特定版本编写玩家指南，核对前置条件、操作步骤和游戏内结果 |
| [`mc-cinematics`](creator/skills/beta/mc-cinematics/SKILL.md) | 录制前规划运镜，可通过 ImmersiveCinematics Editor 的 MCP 服务编辑展示片时间轴 |
| [`mc-video`](creator/skills/beta/mc-video/SKILL.md) | 剪辑录屏并生成 SRT 字幕；本地渲染 MP4 需另装 FFmpeg（含 libx264）和 ffprobe |
| [`mc-social-publish`](creator/skills/beta/mc-social-publish/SKILL.md) | 按目标账号离线预览，明确批准后通过 AiToEarn MCP 交给智能体发布，或用 Social-Auto-Upload 投稿 |

### 可选集成与致谢

Full 不连接账号也能使用。以下项目均未打包进插件，安装时不会自动启动。编辑器实机连接和真实投稿尚未验证。

- **运镜：** [SanZiNEO/ImmersiveCinematics](https://github.com/SanZiNEO/ImmersiveCinematics) 提供游戏内镜头，[SanZiNEO/ImmersiveCinematicsEditor](https://github.com/SanZiNEO/ImmersiveCinematicsEditor) 提供时间轴和本地 MCP 服务。[连接编辑器](creator/skills/beta/mc-cinematics/MCP.md) 后可编辑关键帧，录屏需另行完成。录制后由 [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) 渲染和检查视频。
- **联网发布：** [yikart/AiToEarn](https://github.com/yikart/AiToEarn) 提供[分区 MCP 连接](creator/skills/beta/mc-social-publish/aitoearn.md)。本地脚本登记待处理任务，由已获授权的智能体核对渠道能力并提交。
- **本地命令行：** [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) 提供[可选上传工具](creator/skills/beta/mc-social-publish/SAU.md)，此处仅支持立即公开发布 MP4 到抖音、小红书、快手和 YouTube。需另行核对账号和发布结果。未集成 B 站上传工具。

## 参与贡献

修改插件清单后，先运行 `python scripts/readme_status.py` 预览，再加 `--write` 同步两种语言的自动生成区域。CI 会检查这些区域是否过期，以及本地链接是否有效。

```sh
python scripts/check_skills.py
python scripts/readme_status.py --check
python -m unittest discover -s tests
```

请先读 [`AGENTS.md`](AGENTS.md)（技能怎么写）和 [`SCOPE.md`](SCOPE.md)（什么内容可以收录），这两份文件是英文的。后续计划见 [`docs/PLAN.md`](docs/PLAN.md)。

## 许可证和致谢

状态徽章采用 [GitHub Actions](https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge) 和 [badges/shields](https://github.com/badges/shields)。`mc-readme` 按 [Modrinth 版本接口](https://docs.modrinth.com/api/operations/getprojectversions/) 读取发布记录。

插件布局参考了 [mattpocock/skills](https://github.com/mattpocock/skills)。项目初始问题和版本分组的思路来自 [sikadi233-hub/minecraft-dev](https://github.com/sikadi233-hub/minecraft-dev) 和 [mc-dev](https://github.com/sikadi233-hub/mc-dev)。投稿与正式发布的状态区分参考了 [biliup/biliup](https://github.com/biliup/biliup)，本仓库未打包该工具。

Apache-2.0（见 [`LICENSE`](LICENSE)）。外部素材的致谢写在 [`NOTICE`](NOTICE) 里，其中包括美术技能所依据的 Blockbench Wiki《Minecraft Style Guide》（作者 MasterianoX，参考了 B 站用户“爱喝咖啡的当麻”的中文翻译）。Minecraft 是 Mojang Synergies AB 的商标；本项目与 Mojang 和 Microsoft 没有关联。
