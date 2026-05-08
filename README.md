<div align="center">

# 🔬 ResearchNexus

**轻量级本地 AI 研究工作台 | Lightweight Local AI Research Workstation**

[简体中文](#简体中文) | [繁體中文](#繁體中文) | [English](#english)

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0-orange.svg)]()

</div>

---

<a id="简体中文"></a>

## 🎉 项目介绍

**ResearchNexus** 是一款面向研究者和开发者的**轻量级本地 AI 研究工作台**。它将多源搜索聚合、智能内容提取、知识图谱构建与研究项目管理融为一体，帮助你在**不依赖任何第三方库**的前提下，高效完成从信息检索到知识沉淀的全流程工作。

无论你是学术论文研究者、开源项目调研者，还是需要快速梳理技术方案的工程师，ResearchNexus 都能成为你得心应手的**本地研究助手**。

> 💡 **核心理念**：零依赖、纯标准库、开箱即用，让你的研究工作流既强大又轻便。

---

## ✨ 核心特性

| 模块 | 说明 |
|:---|:---|
| 🔍 **多源搜索聚合** | 同时检索 DuckDuckGo Web 搜索、arXiv 论文搜索、GitHub 代码搜索，一次查询覆盖全网 |
| 📑 **智能内容提取** | HTML 内容提取、文本清洗、TF-IDF 关键词提取、自动摘要生成 |
| 🕸️ **知识图谱构建** | 实体识别、关系推断、图遍历，将碎片信息编织成结构化知识网络 |
| 📁 **研究项目管理** | 项目 CRUD、来源管理、笔记管理、进度追踪，让研究过程井然有序 |
| 📊 **多格式报告导出** | 支持 Markdown、HTML、JSON 三种格式，满足不同场景的输出需求 |
| 📦 **零第三方依赖** | 纯 Python 标准库实现，无需 `pip install` 任何额外包 |
| 🐍 **Python 3.8+ 兼容** | 覆盖 Python 3.8 至 3.12 全系列版本 |

---

## 🚀 快速开始

### 环境要求

- **Python** >= 3.8
- **操作系统**：Windows / macOS / Linux
- **网络**：搜索功能需要联网（DuckDuckGo、arXiv、GitHub API）

### 安装步骤

**方式一：通过 pip 直接安装（推荐）**

```bash
pip install git+https://github.com/gitstq/ResearchNexus.git
```

**方式二：克隆仓库后本地运行**

```bash
git clone https://github.com/gitstq/ResearchNexus.git
cd ResearchNexus
python -m research_nexus
```

### 启动验证

安装完成后，运行以下命令验证是否成功：

```bash
research-nexus --help
```

如果看到帮助信息输出，说明安装成功！🎉

---

## 📖 详细使用指南

### 🔍 多源搜索

**基础搜索** — 同时在 Web、arXiv、GitHub 三个源中检索：

```bash
research-nexus search "transformer attention mechanism"
```

**指定搜索源** — 仅在特定源中检索：

```bash
research-nexus search --sources arxiv,github "large language model"
```

> 💡 可选的搜索源：`web`（DuckDuckGo）、`arxiv`（arXiv 论文）、`github`（GitHub 代码）

### 📑 内容提取

从指定 URL 提取网页内容，自动完成文本清洗与关键词提取：

```bash
research-nexus extract https://example.com/article
```

### 📁 项目管理

**创建研究项目：**

```bash
research-nexus project create "LLM调研"
```

**列出所有项目：**

```bash
research-nexus project list
```

**为项目添加来源：**

```bash
research-nexus project add "LLM调研" --title "Attention Is All You Need" --url "https://arxiv.org/abs/1706.03762"
```

**添加研究笔记：**

```bash
research-nexus project note "LLM调研" --content "Transformer架构的核心是自注意力机制，完全替代了RNN和CNN..."
```

**生成研究报告：**

```bash
# Markdown 格式
research-nexus project report "LLM调研" --format md

# HTML 格式
research-nexus project report "LLM调研" --format html

# JSON 格式
research-nexus project report "LLM调研" --format json
```

### 🕸️ 知识图谱

查看项目对应的知识图谱，展示实体关系与知识脉络：

```bash
research-nexus knowledge graph "LLM调研"
```

### ⚙️ 配置管理

查看和修改全局配置：

```bash
research-nexus config
```

---

## 💡 设计思路与迭代规划

### 设计哲学

ResearchNexus 的设计遵循以下核心原则：

1. **零依赖优先** — 全部基于 Python 标准库实现，降低环境配置成本，提升可移植性
2. **模块化架构** — 搜索、提取、知识图谱、项目管理各自独立，可单独使用也可组合协作
3. **本地优先** — 所有数据存储在本地，保障隐私安全，无需注册账号或云服务
4. **简洁易用** — CLI 交互设计简洁直观，学习成本极低

### 项目结构

```
research_nexus/
├── cli.py               # CLI 命令解析
├── config.py            # 配置管理
├── search/              # 🔍 搜索引擎模块
│   ├── web_search.py    #   DuckDuckGo 搜索
│   ├── arxiv_search.py  #   arXiv 论文搜索
│   ├── github_search.py #   GitHub 搜索
│   └── aggregator.py    #   搜索聚合器
├── extractor/           # 📑 内容提取模块
│   ├── html_extractor.py #   HTML 提取
│   ├── text_processor.py #   文本处理
│   └── summary.py       #   摘要生成
├── knowledge/           # 🕸️ 知识图谱模块
│   ├── entity.py        #   实体识别
│   ├── graph.py         #   图谱构建
│   └── storage.py       #   存储管理
├── project/             # 📁 项目管理模块
│   ├── manager.py       #   项目管理
│   └── report.py        #   报告生成
└── utils/               # 🛠️ 工具模块
```

### 迭代规划

- **v1.1** — 增加搜索结果缓存、去重与排序优化
- **v1.2** — 引入插件系统，支持自定义搜索源与提取器
- **v2.0** — 添加 Web UI 界面，提供可视化知识图谱浏览
- **v2.1** — 支持协作功能，多人共享研究项目

---

## 📦 打包与部署指南

### 从源码构建分发包

```bash
git clone https://github.com/gitstq/ResearchNexus.git
cd ResearchNexus
python setup.py sdist bdist_wheel
```

构建产物位于 `dist/` 目录下。

### 上传至 PyPI

```bash
pip install twine
twine upload dist/*
```

### Docker 部署（可选）

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-deps -e .
ENTRYPOINT ["research-nexus"]
```

```bash
docker build -t research-nexus .
docker run -it research-nexus search "quantum computing"
```

---

## 🤝 贡献指南

我们欢迎并感谢每一位贡献者！参与贡献的步骤如下：

1. **Fork** 本仓库到你的 GitHub 账号
2. **Clone** 你 fork 后的仓库到本地

   ```bash
   git clone https://github.com/你的用户名/ResearchNexus.git
   ```

3. **创建特性分支**

   ```bash
   git checkout -b feature/your-feature-name
   ```

4. **开发与测试** — 确保代码通过所有测试

   ```bash
   python -m pytest
   ```

5. **提交变更**

   ```bash
   git commit -m "feat: 添加你的功能描述"
   ```

6. **推送到远程仓库**

   ```bash
   git push origin feature/your-feature-name
   ```

7. **提交 Pull Request** — 在 GitHub 上发起 PR，描述你的改动内容

> ⚠️ **注意事项**：请遵循项目的代码风格规范，保持零第三方依赖的原则，提交前确保所有现有测试通过。

---

## 📄 开源协议

本项目基于 **[MIT License](LICENSE)** 开源。

```
MIT License

Copyright (c) 2026 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

详见 [LICENSE](LICENSE) 文件获取完整协议内容。

---

<div align="center">

**用最轻量的工具，做最有深度的研究。** 🔬

Made with ❤️ by [gitstq](https://github.com/gitstq)

</div>

---
---

<a id="繁體中文"></a>

## 🎉 專案介紹

**ResearchNexus** 是一款面向研究者和開發者的**輕量級本地 AI 研究工作台**。它將多源搜尋聚合、智慧內容提取、知識圖譜建構與研究專案管理融為一體，協助你在**不依賴任何第三方函式庫**的前提下，高效完成從資訊檢索到知識沉澱的全流程工作。

無論你是學術論文研究者、開源專案調研者，還是需要快速梳理技術方案的工程師，ResearchNexus 都能成為你得心應手的**本地研究助手**。

> 💡 **核心理念**：零依賴、純標準庫、開箱即用，讓你的研究工作流既強大又輕便。

---

## ✨ 核心特性

| 模組 | 說明 |
|:---|:---|
| 🔍 **多源搜尋聚合** | 同時檢索 DuckDuckGo Web 搜尋、arXiv 論文搜尋、GitHub 程式碼搜尋，一次查詢覆蓋全網 |
| 📑 **智慧內容提取** | HTML 內容提取、文字清洗、TF-IDF 關鍵詞提取、自動摘要生成 |
| 🕸️ **知識圖譜建構** | 實體識別、關係推斷、圖遍歷，將碎片資訊編織成結構化知識網路 |
| 📁 **研究專案管理** | 專案 CRUD、來源管理、筆記管理、進度追蹤，讓研究過程井然有序 |
| 📊 **多格式報告匯出** | 支援 Markdown、HTML、JSON 三種格式，滿足不同場景的輸出需求 |
| 📦 **零第三方依賴** | 純 Python 標準庫實現，無需 `pip install` 任何額外套件 |
| 🐍 **Python 3.8+ 相容** | 覆蓋 Python 3.8 至 3.12 全系列版本 |

---

## 🚀 快速開始

### 環境要求

- **Python** >= 3.8
- **作業系統**：Windows / macOS / Linux
- **網路**：搜尋功能需要連線（DuckDuckGo、arXiv、GitHub API）

### 安裝步驟

**方式一：透過 pip 直接安裝（推薦）**

```bash
pip install git+https://github.com/gitstq/ResearchNexus.git
```

**方式二：克隆倉庫後本地執行**

```bash
git clone https://github.com/gitstq/ResearchNexus.git
cd ResearchNexus
python -m research_nexus
```

### 啟動驗證

安裝完成後，執行以下指令驗證是否成功：

```bash
research-nexus --help
```

如果看到說明資訊輸出，表示安裝成功！🎉

---

## 📖 詳細使用指南

### 🔍 多源搜尋

**基礎搜尋** — 同時在 Web、arXiv、GitHub 三個來源中檢索：

```bash
research-nexus search "transformer attention mechanism"
```

**指定搜尋來源** — 僅在特定來源中檢索：

```bash
research-nexus search --sources arxiv,github "large language model"
```

> 💡 可選的搜尋來源：`web`（DuckDuckGo）、`arxiv`（arXiv 論文）、`github`（GitHub 程式碼）

### 📑 內容提取

從指定 URL 提取網頁內容，自動完成文字清洗與關鍵詞提取：

```bash
research-nexus extract https://example.com/article
```

### 📁 專案管理

**建立研究專案：**

```bash
research-nexus project create "LLM調研"
```

**列出所有專案：**

```bash
research-nexus project list
```

**為專案新增來源：**

```bash
research-nexus project add "LLM調研" --title "Attention Is All You Need" --url "https://arxiv.org/abs/1706.03762"
```

**新增研究筆記：**

```bash
research-nexus project note "LLM調研" --content "Transformer架構的核心是自注意力機制，完全替代了RNN和CNN..."
```

**產生研究報告：**

```bash
# Markdown 格式
research-nexus project report "LLM調研" --format md

# HTML 格式
research-nexus project report "LLM調研" --format html

# JSON 格式
research-nexus project report "LLM調研" --format json
```

### 🕸️ 知識圖譜

查看專案對應的知識圖譜，展示實體關係與知識脈絡：

```bash
research-nexus knowledge graph "LLM調研"
```

### ⚙️ 設定管理

查看與修改全域設定：

```bash
research-nexus config
```

---

## 💡 設計思路與迭代規劃

### 設計哲學

ResearchNexus 的設計遵循以下核心原則：

1. **零依賴優先** — 全部基於 Python 標準庫實現，降低環境配置成本，提升可攜性
2. **模組化架構** — 搜尋、提取、知識圖譜、專案管理各自獨立，可單獨使用也可組合協作
3. **本地優先** — 所有資料儲存在本地，保障隱私安全，無需註冊帳號或雲端服務
4. **簡潔易用** — CLI 互動設計簡潔直觀，學習成本極低

### 專案結構

```
research_nexus/
├── cli.py               # CLI 指令解析
├── config.py            # 設定管理
├── search/              # 🔍 搜尋引擎模組
│   ├── web_search.py    #   DuckDuckGo 搜尋
│   ├── arxiv_search.py  #   arXiv 論文搜尋
│   ├── github_search.py #   GitHub 搜尋
│   └── aggregator.py    #   搜尋聚合器
├── extractor/           # 📑 內容提取模組
│   ├── html_extractor.py #   HTML 提取
│   ├── text_processor.py #   文字處理
│   └── summary.py       #   摘要生成
├── knowledge/           # 🕸️ 知識圖譜模組
│   ├── entity.py        #   實體識別
│   ├── graph.py         #   圖譜建構
│   └── storage.py       #   儲存管理
├── project/             # 📁 專案管理模組
│   ├── manager.py       #   專案管理
│   └── report.py        #   報告生成
└── utils/               # 🛠️ 工具模組
```

### 迭代規劃

- **v1.1** — 增加搜尋結果快取、去重與排序最佳化
- **v1.2** — 引入外掛系統，支援自訂搜尋來源與提取器
- **v2.0** — 新增 Web UI 介面，提供視覺化知識圖譜瀏覽
- **v2.1** — 支援協作功能，多人共享研究專案

---

## 📦 打包與部署指南

### 從原始碼建構分發套件

```bash
git clone https://github.com/gitstq/ResearchNexus.git
cd ResearchNexus
python setup.py sdist bdist_wheel
```

建構產物位於 `dist/` 目錄下。

### 上傳至 PyPI

```bash
pip install twine
twine upload dist/*
```

### Docker 部署（可選）

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-deps -e .
ENTRYPOINT ["research-nexus"]
```

```bash
docker build -t research-nexus .
docker run -it research-nexus search "quantum computing"
```

---

## 🤝 貢獻指南

我們歡迎並感謝每一位貢獻者！參與貢獻的步驟如下：

1. **Fork** 本倉庫到你的 GitHub 帳號
2. **Clone** 你 fork 後的倉庫到本地

   ```bash
   git clone https://github.com/你的使用者名稱/ResearchNexus.git
   ```

3. **建立特性分支**

   ```bash
   git checkout -b feature/your-feature-name
   ```

4. **開發與測試** — 確保程式碼通過所有測試

   ```bash
   python -m pytest
   ```

5. **提交變更**

   ```bash
   git commit -m "feat: 新增你的功能描述"
   ```

6. **推送到遠端倉庫**

   ```bash
   git push origin feature/your-feature-name
   ```

7. **提交 Pull Request** — 在 GitHub 上發起 PR，描述你的變更內容

> ⚠️ **注意事項**：請遵循專案的程式碼風格規範，保持零第三方依賴的原則，提交前確保所有現有測試通過。

---

## 📄 開源協議

本專案基於 **[MIT License](LICENSE)** 開源。

```
MIT License

Copyright (c) 2026 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

詳見 [LICENSE](LICENSE) 檔案取得完整協議內容。

---

<div align="center">

**用最輕量的工具，做最有深度的研究。** 🔬

Made with ❤️ by [gitstq](https://github.com/gitstq)

</div>

---
---

<a id="english"></a>

## 🎉 Introduction

**ResearchNexus** is a **lightweight local AI research workstation** designed for researchers and developers. It integrates multi-source search aggregation, intelligent content extraction, knowledge graph construction, and research project management into a single tool, enabling you to efficiently complete the entire workflow from information retrieval to knowledge consolidation — **without any third-party dependencies**.

Whether you are an academic researcher, an open-source project investigator, or an engineer who needs to quickly map out technical solutions, ResearchNexus serves as your **go-to local research assistant**.

> 💡 **Core Philosophy**: Zero dependencies, pure standard library, ready to use out of the box — making your research workflow both powerful and lightweight.

---

## ✨ Key Features

| Module | Description |
|:---|:---|
| 🔍 **Multi-Source Search Aggregation** | Search across DuckDuckGo Web, arXiv papers, and GitHub code simultaneously with a single query |
| 📑 **Intelligent Content Extraction** | HTML content extraction, text cleaning, TF-IDF keyword extraction, and automatic summarization |
| 🕸️ **Knowledge Graph Construction** | Entity recognition, relation inference, and graph traversal to weave fragmented information into a structured knowledge network |
| 📁 **Research Project Management** | Full project CRUD, source management, note-taking, and progress tracking to keep your research organized |
| 📊 **Multi-Format Report Export** | Export reports in Markdown, HTML, or JSON to suit different output scenarios |
| 📦 **Zero Third-Party Dependencies** | Built entirely with the Python standard library — no extra packages to install |
| 🐍 **Python 3.8+ Compatible** | Supports Python 3.8 through 3.12 |

---

## 🚀 Quick Start

### Prerequisites

- **Python** >= 3.8
- **Operating System**: Windows / macOS / Linux
- **Network**: Search features require internet access (DuckDuckGo, arXiv, GitHub API)

### Installation

**Option 1: Install via pip (Recommended)**

```bash
pip install git+https://github.com/gitstq/ResearchNexus.git
```

**Option 2: Clone and run locally**

```bash
git clone https://github.com/gitstq/ResearchNexus.git
cd ResearchNexus
python -m research_nexus
```

### Verify Installation

After installation, run the following command to verify everything is working:

```bash
research-nexus --help
```

If you see the help output, you're all set! 🎉

---

## 📖 Detailed Usage Guide

### 🔍 Multi-Source Search

**Basic search** — Query across Web, arXiv, and GitHub simultaneously:

```bash
research-nexus search "transformer attention mechanism"
```

**Search specific sources** — Restrict the query to selected sources:

```bash
research-nexus search --sources arxiv,github "large language model"
```

> 💡 Available sources: `web` (DuckDuckGo), `arxiv` (arXiv papers), `github` (GitHub code)

### 📑 Content Extraction

Extract web content from a URL with automatic text cleaning and keyword extraction:

```bash
research-nexus extract https://example.com/article
```

### 📁 Project Management

**Create a research project:**

```bash
research-nexus project create "LLM Survey"
```

**List all projects:**

```bash
research-nexus project list
```

**Add a source to a project:**

```bash
research-nexus project add "LLM Survey" --title "Attention Is All You Need" --url "https://arxiv.org/abs/1706.03762"
```

**Add a research note:**

```bash
research-nexus project note "LLM Survey" --content "The core of the Transformer architecture is the self-attention mechanism, which entirely replaces RNNs and CNNs..."
```

**Generate a research report:**

```bash
# Markdown format
research-nexus project report "LLM Survey" --format md

# HTML format
research-nexus project report "LLM Survey" --format html

# JSON format
research-nexus project report "LLM Survey" --format json
```

### 🕸️ Knowledge Graph

View the knowledge graph for a project, displaying entity relationships and knowledge connections:

```bash
research-nexus knowledge graph "LLM Survey"
```

### ⚙️ Configuration

View and modify global configuration settings:

```bash
research-nexus config
```

---

## 💡 Design Philosophy & Roadmap

### Design Principles

ResearchNexus is built on the following core principles:

1. **Zero Dependencies First** — Built entirely on the Python standard library to minimize setup costs and maximize portability
2. **Modular Architecture** — Search, extraction, knowledge graph, and project management are independent modules that can be used individually or combined
3. **Local First** — All data is stored locally, ensuring privacy and security without requiring accounts or cloud services
4. **Simplicity** — The CLI is designed to be intuitive and straightforward with minimal learning curve

### Project Structure

```
research_nexus/
├── cli.py               # CLI command parsing
├── config.py            # Configuration management
├── search/              # 🔍 Search engine module
│   ├── web_search.py    #   DuckDuckGo search
│   ├── arxiv_search.py  #   arXiv paper search
│   ├── github_search.py #   GitHub search
│   └── aggregator.py    #   Search aggregator
├── extractor/           # 📑 Content extraction module
│   ├── html_extractor.py #   HTML extraction
│   ├── text_processor.py #   Text processing
│   └── summary.py       #   Summarization
├── knowledge/           # 🕸️ Knowledge graph module
│   ├── entity.py        #   Entity recognition
│   ├── graph.py         #   Graph construction
│   └── storage.py       #   Storage management
├── project/             # 📁 Project management module
│   ├── manager.py       #   Project management
│   └── report.py        #   Report generation
└── utils/               # 🛠️ Utilities
```

### Roadmap

- **v1.1** — Search result caching, deduplication, and ranking optimization
- **v1.2** — Plugin system for custom search sources and extractors
- **v2.0** — Web UI with visual knowledge graph browsing
- **v2.1** — Collaboration features for shared research projects

---

## 📦 Packaging & Deployment Guide

### Build Distribution Packages from Source

```bash
git clone https://github.com/gitstq/ResearchNexus.git
cd ResearchNexus
python setup.py sdist bdist_wheel
```

Build artifacts can be found in the `dist/` directory.

### Upload to PyPI

```bash
pip install twine
twine upload dist/*
```

### Docker Deployment (Optional)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-deps -e .
ENTRYPOINT ["research-nexus"]
```

```bash
docker build -t research-nexus .
docker run -it research-nexus search "quantum computing"
```

---

## 🤝 Contributing

We welcome and appreciate every contributor! Here's how to get started:

1. **Fork** this repository to your GitHub account
2. **Clone** your forked repository locally

   ```bash
   git clone https://github.com/your-username/ResearchNexus.git
   ```

3. **Create a feature branch**

   ```bash
   git checkout -b feature/your-feature-name
   ```

4. **Develop and test** — Make sure all tests pass

   ```bash
   python -m pytest
   ```

5. **Commit your changes**

   ```bash
   git commit -m "feat: add your feature description"
   ```

6. **Push to your remote repository**

   ```bash
   git push origin feature/your-feature-name
   ```

7. **Open a Pull Request** — Submit a PR on GitHub describing your changes

> ⚠️ **Please note**: Follow the project's code style conventions, maintain the zero-dependency principle, and ensure all existing tests pass before submitting.

---

## 📄 License

This project is licensed under the **[MIT License](LICENSE)**.

```
MIT License

Copyright (c) 2026 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

See the [LICENSE](LICENSE) file for the full license text.

---

<div align="center">

**Lightweight tools for in-depth research.** 🔬

Made with ❤️ by [gitstq](https://github.com/gitstq)

</div>
