# product-arena · Skills 赛道 第二期（2026-11-30）

中国地质大学（北京）参赛作品，共 10 个 Skill 包。一题一包，目录名以题号开头，彼此独立，可从本仓任意目录单独取用。

| 目录 | 题目 | Skill 名 |
| --- | --- | --- |
| `01-写作01-学术论文写作` | 学术论文写作 | `manuscript-imrad-builder` |
| `02-阅读02-科研图表解析` | 科研图表解析 | `figure-data-extractor` |
| `03-写作05-文献证据驱动写作` | 文献证据驱动写作 | `evidence-driven-writer` |
| `04-写作10-结果与讨论章节写作` | 结果与讨论章节写作 | `results-discussion-writer` |
| `05-写作12-学术翻译与双语写作` | 学术翻译与双语写作 | `glossary-locked-bilingual` |
| `06-写作14-基金申请书写作` | 基金申请书写作 | `grant-proposal-writer` |
| `07-写作15-开题报告与研究计划书` | 开题报告与研究计划书 | `thesis-proposal-planner` |
| `08-写作17-科研成果转化写作` | 科研成果转化写作 | `research-translation-writer` |
| `09-写作19-思维导图` | 思维导图 | `evidence-mindmap-builder` |
| `10-阅读01-文献文档解析` | 文献文档解析 | `scholar-pdf-structurer` |

## 单个包的结构

```
NN-题目/
├── SKILL.md                  执行入口：用途、触发、输入、输出、步骤、验收门槛、边界
├── README.md                 该包的说明与适用范围
├── environment/
│   └── resources.yaml        资源声明：所需运行时、依赖、外部访问
├── scripts/
│   └── selfcheck.py          产物自检：核对清单齐全、非空、JSON 可解析、无占位词
└── examples/
    ├── case.example.json     输入示例
    └── expected.example.json 输出示例
```

`SKILL.md` 是唯一执行入口，正文即完整操作流程，不依赖外部脚本或额外工具。运行时输入为 `/input/case.json` 与 `/input/task.md`，交付物写入 `/app/output`，并附 `result.json` 说明产出清单。

## 仓库链接文件

十个包的根目录各有一份 `GITHUB_URL.txt`：第一行是本包在本仓中的目录链接，第二行是包内执行入口的相对路径。用途是让评审在未登录状态下也能直接定位到对应作品。

## 自检

包内 `scripts/selfcheck.py` 仅用 Python 标准库，执行后会输出缺失项与空文件提示：

```
python scripts/selfcheck.py /app/output
```

全部通过时退出码为 0，存在缺项时为 2。

## 许可

本仓仅用于玻尔 product-arena Skills 赛道作品展示与评审，未附开源许可。
