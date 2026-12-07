# 生图契约、比例映射与质检

## 模型与参数（运行时先核对，不硬编码）

默认模型：`GPT Image 2.5 sunburst`（当前 2 积分/次）
默认 `quality=high`；`imageSize=1K` 为契约单值参数，自动采用。

每次生成前先跑一次运行时查询确认模型仍在线、参数未变：

```bash
python <noova-generation>/scripts/noova_media.py form --code "GPT Image 2.5 sunburst" --json
```

若默认模型不在线或不可用：给出按价格升序的在线候选清单交用户选，**不自动替换**。

## 比例映射（baoyu --ar → NooVa aspect_ratio）

来自运行时契约，展示用 label、传参用 value：

| baoyu --ar | NooVa value | 用途 |
|---|---|---|
| 21:9 | `1456x624` | 公众号封面（最接近 2.35:1） |
| 2.35:1 | `1456x624` | 电影宽幅封面 |
| 16:9 | `1280x720` | 文中图默认 |
| 4:3 | `1152x864` | 信息量大的对比图 |
| 3:2 | `1536x1024` | 阶梯图 |
| 1:1 | `1024x1024` | 方形卡片 |
| 3:4 | `864x1152` | 竖版卡片 |

**比例不得自行决定**：提示词未写比例时，用问答板让用户选。

## 计费与时间口径

- 提交：`--timeout 300 --no-wait`，先拿 `task_id`
- 轮询：`wait --id <id> --type image --max-wait 300 --json`
- 超时 ≠ 失败：任务通常仍在跑，用任务 ID 续等，不宣告失败
- 报错即停：原样回报，不重试、不换参数重跑
- 耗时：记录提交时刻、完成时刻，用实际秒数；典型区间 30 秒–5 分钟
- 扣费：以余额差值为准（账户余额前后各查一次），不引用报价当账单

## 后端适配层

`baoyu-image-gen` 是随本 skill 附带的 NooVa 适配层：`scripts/baoyu-image-gen.py`（安装时把它放到 PATH 中名为 `baoyu-image-gen` 的可执行入口；Windows 用同目录的 shell wrapper，见 README）。适配层会自动在 `~/.workbuddy-ai/skills/noova-generation/scripts/noova_media.py` 定位 NooVa 脚本，无需硬编码用户名。
接口：`--promptfiles <file> --image <abs> --ar <ratio> [--ref <file>] --json`
输出：单行 JSON `{"status":"ok","path":...,"bytes":N,"elapsed_seconds":N,...}`

若适配层不可用，直接用 `noova-generation` 的 `image` 子命令，流程相同。

## 质检清单（每张图必做，不靠缩略图目检）

1. **中文渲染**：放大核对所有可见文字——乱码、错字、畸形字、多余色块
2. **风格一致**：全套图同一风格（如 ink-notes 黑白手绘），不混搭
3. **内容对应**：图中标签与正文数据/术语一致，不出现编造数字
4. **构图**：主体不被裁切，留白充足，信息层级清晰
5. **截图位**：真实界面截图位保持空白，未被生成图替代

任一项不通过 → 改 prompt 文件、换输出路径，重新生成单张；保留失败版本供对比。

## 落盘顺序（baoyu-article-illustrator 硬要求）

```
illustrations/<slug>/
├── outline.md              # 类型、密度、风格、色板、每张图的位置与用途
├── prompts/
│   ├── 01-xxx.md           # 每张图完整 prompt，YAML frontmatter
│   └── 02-xxx.md
├── 01-xxx.png
└── 02-xxx.png
```

**所有 prompt 文件落盘并核对后，才允许提交任何生成任务。**
