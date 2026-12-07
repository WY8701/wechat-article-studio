# 好文章一键输出（wechat-article-studio）

把公众号软文从选题到可发布成品一次做完的 WorkBuddy skill。

**六段工作流**：策划 → 检索核验 → 成稿 → 去AI味 → 配图 → 排版交付。每段有质量门禁，未经确认不进入下一段。

## 产出

- `文章名_成品.html`——公众号 677px 排版，可直接复制进公众号编辑器
- `文章名.md`——纯文字原稿
- `配图/`——封面 + 文中图；`illustrations/<slug>/` 保存 outline 与 prompt，可复现

## 安装

把本目录整个放到 `~/.workbuddy-ai/skills/wechat-article-studio/`，即：

```
~/.workbuddy-ai/skills/wechat-article-studio/
├── SKILL.md
├── README.md
├── references/
│   ├── quality-formula.md
│   ├── image-contract.md
│   └── research-humanize.md
└── scripts/
    └── baoyu-image-gen.py
```

可选：把 `scripts/baoyu-image-gen.py` 注册成 PATH 里的 `baoyu-image-gen` 命令（若已装 baoyu-skills 可跳过，直接用它们的后端）。

## 依赖

| 能力 | 依赖 | 必需 |
|---|---|---|
| 检索核验 | `multi-search-engine` skill，或宿主自带 WebSearch | 是 |
| 去AI味 | `humanizer` skill | 是 |
| 生图 | `noova-generation` skill + 有效 API Key | 是 |
| 插图规划 | `baoyu-article-illustrator` skill | 否（可手工规划配图位） |

## 触发

直接说：**"好文章一键输出，写一篇关于 X 的公众号文章"**。

也可说"写篇文章""公众号稿""配图并排版""去AI味"。

## 质量规则（摘要）

- 核心判断与文章结构先给用户确认，不直接成稿
- 数据必须有可核验来源；检索不到就不写数字
- 案例标注"演示推演、非真实用户案例"
- 真实界面截图位不生成，保留空白
- 生图比例由用户选定，脚本不自行决定
- 图片逐张质检中文渲染，不过则重生成单张
- 命令报错即停、原样回报、不重试

详见 `references/quality-formula.md` 与 `references/image-contract.md`。

## License

MIT
