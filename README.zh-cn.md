# 轻小说工作区

[English](README.md) · 简体中文 · [繁體中文](README.zh-tw.md)

在本地导入轻小说、按阅读进度搜索原文，并生成带出处引用的分析。

## 目录

- [入门](#入门)
  - [使用 AI 助手快速开始](#使用-ai-助手快速开始)
  - [工作流技能](#工作流技能)
- [阅读与分析](#阅读与分析)
- [命令行参考](#命令行参考)
  - [可选的命令行环境](#可选的命令行环境)
  - [输出语言](#输出语言)
  - [独立命令](#独立命令)
- [可选服务](#可选服务)
- [项目参考](#项目参考)

## 入门

### 使用 AI 助手快速开始

1. 为小说选择小写 ID，例如 `example-novel`。每部小说使用一个独立目录。
2. 在 Codex 中打开此工作区，请它添加 `example-novel` 并将源文件导入第 `1` 卷。告知文件路径、书名和分卷顺序。
3. 如果想自行整理文件，请先让 Codex 创建小说目录，再按格式和卷号放入 `original/`。整理完成后，请 Codex 导入。

   ```text
   novels/
   └── example-novel/
       └── original/
           ├── epub/1/volume-1.epub
           ├── html/1.5/bonus.html
           └── txt/2/volume-2.txt
   ```

4. 告诉 Codex 读到哪里，再请它在当前阅读范围内搜索台词或解读段落。

目录布局可参考[空白示例目录](novels/.example)。添加小说时，工具会创建元数据、阅读进度文件和输出目录。

### 工作流技能

工作流说明位于 [.agents/skills](.agents/skills)。可以从技能选择器中选用、输入带 `$` 的技能名称，也可以直接描述任务。

| 技能 | 示例请求 | 用途 |
| --- | --- | --- |
| `$novel-import` | 导入 example-novel 第 1 卷 | 复制或扫描本地原始文件 |
| `$novel-download` | 预览获准访问的轻小说文库目录 | 预览、下载指定分卷或继续下载 |
| `$novel-process` | 重新处理 example-novel | 生成标准章节 TXT 并更新索引 |
| `$novel-search` | 查找提到某个角色的段落 | 检索段落和引用编号 |
| `$novel-analyse` | 分析这段对话是谁在说话 | 分析段落、角色、关系和时间线，或生成摘要 |
| `$novel-progress` | 将第 1 卷标为已读 | 查看或更新防剧透范围 |
| `$novel-export` | 将第 1 卷导出为 EPUB | 生成分卷 TXT 或 EPUB |
| `$novel-validate` | 检查 example-novel | 检查源文件、索引、导出文件和知识记录 |

## 阅读与分析

新小说的阅读范围为空。可以标记已读分卷，也可以指定当前章节及最后读完的段落。段落设为 `0` 时不包含当前章节。设置章节时省略段落表示整章已读。只设置当前卷而未指定章节时，只开放已读分卷。源文件变化后，重新确认进度即可访问更新后的章节。如需在某次请求中查看未读内容，可加上 `--allow-spoilers`。

搜索支持短语和 `沙季`、`約束` 等短词，可以按分卷、章节或阅读范围筛选。引用格式为 `[小说ID|卷ID|章节ID|P001]`。运行 `analysis-guide --workflow passage` 获取通用分析指引和标题。需要保存时，使用 `save-knowledge` 保存带引用的 Markdown。记录包含证据哈希，便于验证时识别过期引用。

## 命令行参考

### 可选的命令行环境

需要 Python 3.11 或更新版本。在工作区根目录的 PowerShell 中运行。

```powershell
python -m venv .venv
$Python = ".\.venv\Scripts\python.exe"
& $Python -m pip install -r requirements.txt
& $Python -m scripts.cli init
& $Python -m scripts.cli list
```

`init` 会显示 SQLite FTS5 是否支持三元组分词。缺少该功能时，新索引使用子串搜索。更换 SQLite 版本后可重建索引。

### 输出语言

编辑 `config.json` 中的 `language` 对象。

```json
{
  "preferred": "zh-TW",
  "fallback": "en",
  "preserveOriginalText": true
}
```

- `preferred` 用于 Codex 和 Gemini 的回答以及分析标题。可设为简体中文 `zh-CN`、繁体中文 `zh-TW`、英语 `eng` 或 `en`，以及日语 `ja`。语言代码不区分大小写。
- `fallback` 是无法使用首选语言时采用的备用语言。
- `preserveOriginalText` 必须为 `true`。小说段落、引用和导出保留原文。

命令名称和诊断消息使用英语。

### 独立命令

```powershell
& $Python -m scripts.cli add --novel example-novel --title "示例小说"
& $Python -m scripts.cli import --novel example-novel --source "C:\Books\volume-1.epub" --volume 1
& $Python -m scripts.cli status --novel example-novel
& $Python -m scripts.cli progress --novel example-novel --completed 1
& $Python -m scripts.cli search --novel example-novel --query "約束" --volume 1
& $Python -m scripts.cli process --novel example-novel
& $Python -m scripts.cli index --novel example-novel --rebuild
& $Python -m scripts.cli export --novel example-novel --format epub --volume 1
& $Python -m scripts.cli validate --novel example-novel
```

省略 `--source` 时，`import` 会扫描已整理的 `original/`。每个 EPUB 对应一卷，每个保存的 HTML 对应一章。可用 `--volume-order` 和 `--chapter-order` 指定顺序。如果 TXT 的章节边界不明确，可在文件只有一章时使用 `--single-chapter`，也可以拆分副本或调整 `processing.chapterHeadingPattern`。使用 `--format txt` 可导出合并后的分卷文本。使用 `index --rebuild` 可通过标准章节文件重建索引。

## 可选服务

**Gemini。** 将 `.env.example` 复制为 `.env`，并填写 `GEMINI_API_KEY`。启用 `llm.enabled`，用 `llm models --allow-network` 查询可用模型，再设置 `llm.model`。可用 `llm test --allow-network` 测试。若要向 Gemini 发送选定段落，启用 `llm.allowCloudContent`，并在 `chat --novel example-novel` 或 `ask --novel example-novel --question "谁在说话？"` 中加上 `--allow-cloud`。聊天支持 `/help`、`/search`、`/progress` 和 `/status`。工具遵守阅读范围，只在范围相同时复用历史。本地请求限制无法保证零费用。 [Google AI Studio](https://aistudio.google.com/apikey)

**轻小说文库（Wenku8）。** 确认网站允许此类访问后，启用 `download.enabled`。运行 `download --novel example-novel preview --source NOVEL_ID --allow-network --confirm-source-policy` 预览目录。使用 `fetch --source NOVEL_ID --volumes 1` 并附上相同的授权参数下载指定卷。用 `status` 查看缓存，用带授权参数的 `resume` 继续下载。完成后运行 `process`。下载器检查站点规则、限制请求频率、遵守 `Retry-After`，并利用已验证的缓存续传。

## 项目参考

| 路径 | 内容 |
| --- | --- |
| `novels/.example/` | 纳入版本控制的空目录示例 |
| `novels/<id>/original/` | 私有源文件副本 |
| `novels/<id>/processed/` | 标准章节 TXT 和清单 |
| `novels/<id>/index/` 和 `cache/` | 可重建的搜索索引和下载缓存 |
| `novels/<id>/exports/` | 可选的分卷 TXT 和 EPUB |
| `novels/<id>/knowledge/`、`analysis/`、`conversations/` | 私有知识记录、分析及可选 Gemini 历史 |
| `scripts/`、`prompts/`、`templates/` | 命令行工具、AI 提示和文档模板 |
| `tests/` | 合成测试数据和离线测试 |

Git 会忽略小说数据、凭据和生成文件。`.example` 下只保留目录占位文件。发布前检查暂存文件，并单独备份私有小说目录。

安装 `requirements-dev.txt` 后运行 `& $Python -m pytest` 进行验证。测试使用合成段落和模拟网络响应。Gemini 和轻小说文库的实际联网访问需单独授权验证。可导入无 DRM 的 EPUB2 和 EPUB3。若要导出带插图的 EPUB，请启用 `processing.includeIllustrations`，并在本地保留受支持的位图插图。
