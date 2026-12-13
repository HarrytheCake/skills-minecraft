# skills-minecraft：Minecraft 模组开发用的 AI 智能体技能

[English](README.md) | 简体中文

这是一套给 AI 编程智能体用的技能，帮你跨项目、跨加载器、跨版本开发 Minecraft 模组和整合包：支持 Fabric、NeoForge 和 Forge，版本从 1.20.1 到 26.x。技能里只放每个项目都通用的知识；各项目自己的远程仓库、发布流程和规则，写在项目自己的智能体说明文件（`AGENTS.md`、`CLAUDE.md` 等）里。

技能使用开放的 **Agent Skills** 格式：每个技能一个文件夹，里面一个 `SKILL.md`（开头是 `name` + `description` 元数据，后面是普通 Markdown）。因此不限模型，任何能读取技能的智能体都能用。每个智能体**只选一种**安装方式，装两种会让每个技能出现两次。

技能正文是英文写的。用中文提问一般也能触发对应技能，智能体通常会用你提问的语言回答。

## 选择版本

- **Lite**（`mc-modding`）：开发、测试和发布模组与整合包，包含游戏内美术、任务、平衡和自动发布。已装原插件的用户就是 Lite。
- **Full**：在 Lite 上加装 `mc-creator`，用于[玩家指南、镜头编排、视频剪辑和社交平台公告](#full-专属创作工具beta)。两个插件各装一次。要退回 Lite，只需在原安装范围内卸载 `mc-creator` 并重启智能体。两种版本都不会自动启动 MCP 服务器或连接社交账号。

安装时选版本，而不是在提示词中切换。完整克隆含两者。Beta 表示技能尚在完善，不代表仅限 Full。

## 安装

下面先装 Lite，需要 Full 时在同一范围内加装创作插件。已用 Claude Code 本地市场核对两个插件的技能清单；其他客户端的 Full 安装方式尚未验证，需要精确筛选时请用下方的导出脚本。

### Claude Code（插件，自动更新）

```
claude plugin marketplace add HarrytheCake/skills-minecraft
claude plugin install mc-modding@skills-minecraft
# 仅 Full：
claude plugin install mc-creator@skills-minecraft
```

加 `--scope project`（写进项目共享设置）或 `--scope local`（只对当前这份代码生效），就只在一个项目里启用。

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
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/beta   # 可选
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

### 文件夹安装（DeepSeek Harness、npx skills 等）

在克隆仓库根目录，用 Python 3.9+ 运行下面一条命令。输出目录必须为空或不存在，建议放在仓库外：

```sh
python scripts/export_profile.py lite --out ../mc-lite
python scripts/export_profile.py full --out ../mc-full
```

把所选版本导出的 `skills/` 下的技能文件夹复制到智能体的技能目录（dsh 项目用 `.agents/skills/`），或用 `npx skills@latest add ../mc-full -a universal` 安装 Full（Lite 改用 `../mc-lite`）。保留导出包的 `LICENSE` 和 `NOTICE`。递归安装整个仓库可能发现两个插件的技能。切换或更新时重新导出至新目录，只替换本仓库安装的技能；退回 Lite 时同时移除下表中的创作技能。

### 不支持技能的智能体

在项目的智能体说明文件里指向需要的技能，例如在 `AGENTS.md` 里写：“移植模组前，先读 `https://github.com/HarrytheCake/skills-minecraft/blob/main/skills/dev/mc-porting/SKILL.md`。”也可以直接把 `SKILL.md` 的内容贴进对话。

## 技能列表

任务对得上时，智能体会自己调用技能；你也可以按名字直接调用（支持的智能体里用 `/<技能名>`）。

### dev（开发）

| 技能 | 什么时候用 |
|---|---|
| [`mc-intake`](skills/dev/mc-intake/SKILL.md) | 智能体第一次接触某个 Minecraft 项目，或者请求里没说版本和加载器 |
| [`mc-porting`](skills/dev/mc-porting/SKILL.md) | 把模组移植到别的 Minecraft 版本或加载器，或者代码换了版本就出错 |
| [`mc-dev-client-test`](skills/dev/mc-dev-client-test/SKILL.md) | 在运行中的开发客户端里检查模组：冒烟测试、自测模式、截图 |
| [`mc-crash-diagnosis`](skills/dev/mc-crash-diagnosis/SKILL.md) | 游戏崩溃、Mixin 注入失败、模组加载不了，或者模组之间冲突 |
| [`mc-instance`](skills/dev/mc-instance/SKILL.md) | 查看或修改 Prism Launcher 实例：模组、配置、日志 |
| [`mc-licence-check`](skills/dev/mc-licence-check/SKILL.md) | 要发布、打包、移植或借用别人的模组、代码、美术素材或文本 |
| [`mc-library-choice`](skills/dev/mc-library-choice/SKILL.md) | 按项目规模为模组或整合包挑选前置库和 API：只用加载器自带的 API，还是用配置、界面、物品/流体/能量传输、多方块、渲染等库，做 Create/AE2/格雷科技附属，或用 KubeJS/ProbeJS/packwiz；附按需求分类的库目录和实时查询脚本 |
| [`mc-resource-pack`](skills/dev/mc-resource-pack/SKILL.md) | 制作、移植或修复资源包或模组的 `assets/`：包格式、模型、物品模型定义、GUI 精灵图、声音、语言文件；贴图显示紫黑格或模型丢失；附带可检查资源包、zip 和模组 jar 的检查脚本 |
| [`mc-datapack`](skills/dev/mc-datapack/SKILL.md) | 制作、移植或修复数据包或模组的 `data/`：函数、标签、配方、战利品表、世界生成、1.21 的文件夹改名；使用同一个检查脚本 |
| [`mc-mixin`](skills/dev/mc-mixin/SKILL.md) | 编写或评审 Mixin：先找 API、选最轻的注入方式（先用 MixinExtras，`@Redirect`/`@Overwrite` 最后才用）、失败时要报错、注入其他模组、按端分好配置；附官方文档链接和检查配置与高风险注入的脚本 |
| [`mc-performance`](skills/dev/mc-performance/SKILL.md) | 卡顿、掉帧、FPS 或 TPS 低：可重复的测试场景、基准多次测量、用 spark/JFR 分析、渲染和 tick 代码的常见修复，以及考虑误差的帧时间对比 |
| [`mc-translation`](skills/dev/mc-translation/SKILL.md) | 玩家能看到的文字及其翻译：键名规范、`Component.translatable` 的参数、回退到 en_us、适应长文本和中日韩文字的布局、译者协作；附检查所有语言文件的脚本 |
| [`mc-mod-compat`](skills/dev/mc-mod-compat/SKILL.md) | 与其他模组联动但不强制依赖：声明依赖、只编译不打包、隔离联动代码、插件入口（Mod Menu、JEI、REI、EMI、Jade）；附检查未声明和不安全引用的脚本 |

### art（美术）

| 技能 | 什么时候用 |
|---|---|
| [`minecraft-style-art`](skills/art/minecraft-style-art/SKILL.md) | 制作或评审原版风格的模型和像素贴图，附带贴图检查脚本（尺寸、动画、调色板、噪点、光照方向；生成放大预览和 3×3 平铺墙）；另有格雷科技、通用机械、应用能源 2、机械动力、通用科技和通用魔法的风格文件，均从模组本身测量得出，含多方块结构 |

### beta（测试中）

初稿，以及不是专为 Minecraft 写的通用游戏开发技能。能用，不过以后可能会改、会加入 Minecraft 专属内容，或者移到别的分类。

| 技能 | 什么时候用 |
|---|---|
| [`mc-gui-design`](skills/beta/mc-gui-design/SKILL.md) | 设计或评审模组的界面、菜单和 HUD：按缩放后的网格布局、原版面板和精灵图尺寸、适应各种语言长度的文字、在每档界面尺寸下检查 |
| [`mc-sides`](skills/beta/mc-sides/SKILL.md) | 处理客户端和服务端的区别：不让客户端代码在专用服务器上加载、声明模组运行在哪一端、一端没装模组时的网络通信、整合包里的端标记；附检查脚本，对比 jar、packwiz/`.mrpack` 的标记和 Modrinth 上填写的端信息 |
| [`mc-gametest`](skills/beta/mc-gametest/SKILL.md) | 自动化测试：逻辑用 JUnit、在无界面世界里跑 GameTest、Fabric 客户端测试、接入 CI；各加载器和版本用哪套 API |
| [`mc-datagen`](skills/beta/mc-datagen/SKILL.md) | 用代码生成模型、战利品表、配方、标签和语言文件，并让生成结果和代码保持一致 |
| [`mc-mod-ci`](skills/beta/mc-mod-ci/SKILL.md) | 自动构建和发布模组：GitHub Actions、每个版本一次的 GitHub Release、发布到 Modrinth/CurseForge、密钥管理；附工作流模板和发布配置检查脚本 |
| [`mc-pack-ci`](skills/beta/mc-pack-ci/SKILL.md) | 用 packwiz 自动发布整合包：更新渠道、导出 `.mrpack`、GitHub Release、上传 Modrinth（含可测试令牌的空跑），发布后核对结果 |
| [`mc-inspect`](skills/beta/mc-inspect/SKILL.md) | 动手前先摸清整合包：模组、真实的物品和流体 ID 及名称、标签、配方（某物品由什么合成、又用在哪里）、现有 FTB 任务及其失效引用；测量某个模组的贴图风格和以文件定义的多方块结构，并可脱敏后交给外部代理描述；只读，可查询，可检查报告是否过期 |
| [`mc-quests`](skills/beta/mc-quests/SKILL.md) | 通过 JSON 工作副本编写或修改 FTB 任务书（1.20.1 和 1.21.1 两条版本线）：三方合并，绝不覆盖手动或游戏内的修改；新任务自动排版（学习本章节或其他整合包的布局）；检查失效依赖和未知物品 |
| [`game-balancing`](skills/beta/game-balancing/SKILL.md) | 平衡数值、难度、经济系统、掉落率或对局，附带 Python 工具包（胜率、Elo、蒙特卡洛模拟、漏洞策略搜索、玩家测试） |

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

请先读 [`AGENTS.md`](AGENTS.md)（技能怎么写）和 [`SCOPE.md`](SCOPE.md)（什么内容可以收录），这两份文件是英文的。`python scripts/check_skills.py` 会检查格式，每次推送 CI 都会运行它。后续计划见 [`docs/PLAN.md`](docs/PLAN.md)。

## 许可证和致谢

插件布局参考了 [mattpocock/skills](https://github.com/mattpocock/skills)。项目初始问题和版本分组的思路来自 [sikadi233-hub/minecraft-dev](https://github.com/sikadi233-hub/minecraft-dev) 和 [mc-dev](https://github.com/sikadi233-hub/mc-dev)。投稿与正式发布的状态区分参考了 [biliup/biliup](https://github.com/biliup/biliup)，本仓库未打包该工具。

Apache-2.0（见 [`LICENSE`](LICENSE)）。外部素材的致谢写在 [`NOTICE`](NOTICE) 里，其中包括美术技能所依据的 Blockbench Wiki《Minecraft Style Guide》（作者 MasterianoX，参考了 B 站用户“爱喝咖啡的当麻”的中文翻译）。Minecraft 是 Mojang Synergies AB 的商标；本项目与 Mojang 和 Microsoft 没有关联。
