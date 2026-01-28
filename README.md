# GitHub Star 分类优化助手

这是一个基于 LLM (Large Language Model) 的智能工具，用于自动整理和分类您的 GitHub Star 仓库。它通过两轮处理机制，首先进行初步分类，然后对分类结果进行归纳和优化，最终生成一份清晰、统一的分类列表。

## ✨ 核心功能

*   **双重分类机制 (Two-Pass Classification)**:
    *   **Pass 1**: 根据仓库描述和 README 片段进行初步分类。
    *   **Pass 2**: 汇总第一轮的所有分类，提取并优化分类体系，再次检查每个仓库，确保分类的准确性和一致性。
*   **高并发处理**: 内置多线程支持 (`ThreadPoolExecutor`)，大幅提升处理速度，支持自定义并发数。
*   **API Key 轮询与高可用**:
    *   支持配置多个 API Key 自动轮询，并在遇到 Rate Limit (429) 或认证错误 (401) 时自动切换和退避。
    *   智能错误处理，确保任务不因个别网络波动而中断。
*   **详细日志系统**: 提供控制台实时输出和 `classifier.log` 文件记录，方便追踪进度和排查问题。
*   **高度可配置**: 所有关键参数（模型、API 地址、并发数、Prompt 等）均可通过环境变量配置。

## 🛠️ 环境准备

*   Python 3.8+
*   有效的 LLM API Key (支持 OpenAI 格式的调用)

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境

将 `.env.example` 复制为 `.env` 并根据您的实际情况修改配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入您的 API Key 和其他配置：

```ini
# API 配置 (支持多个 Key，用逗号分隔)
API_KEYS="sk-xxxx1,sk-xxxx2"
API_BASE_URL="https://your-api-endpoint/v1"

# 模型配置
MODEL_NAME="claude-3-5-sonnet-20240620"
TEMPERATURE=0.3

# 线程配置 (根据您的 API限流情况调整)
MAX_WORKERS=5

# 文件路径
INPUT_CSV="your_starred_repos.csv"
```

### 3. 准备数据

确保您的根目录下有需要分类的 CSV 文件（默认名为 `your_starred_repos.csv`，可在 `.env` 中修改）。
CSV 文件应至少包含以下字段（脚本会自动读取）：
*   `Repository Name`
*   `Description`
*   `Readme Content`
*   `URL`

### 4. 运行脚本

```bash
python classifier.py
```

## 📂 输出文件

脚本运行完成后，将生成以下文件：

1.  **repo_categories_pass1.csv**: 第一轮分类的中间结果。
2.  **output.csv**: 最终优化后的分类结果，包含 `Category` (分类), `Repository Name` (仓库名), `URL` (链接) 三列。
3.  **classifier.log**: 运行过程中的详细日志。

## ⚙️ 高级配置说明

| 变量名 | 说明 | 默认值 |
| :--- | :--- | :--- |
| `API_KEYS` | API 密钥列表，逗号分隔 | (必须) |
| `API_BASE_URL` | LLM API 基础地址 | `https://ark.cn-beijing.volces.com/api/v3` |
| `MODEL_NAME` | 使用的模型名称 | `doubao-seed-1-8-251228` |
| `MAX_WORKERS` | 并发线程数 | `20` |
| `DEBUG_MODE` | 调试模式 (True/False)，仅处理前几条数据 | `False` |
| `DEBUG_LIMIT` | 调试模式下的处理条数 | `2` |

## 🧩 项目结构

*   `classifier.py`: 主程序入口，包含核心分类逻辑。
*   `config.py`: 配置加载模块，处理环境变量。
*   `requirements.txt`: 项目依赖列表。
*   `.env.example`: 环境变量配置模版。

---
**Note**: 本工具依赖 LLM 的理解能力，分类结果的质量取决于所选模型的能力和 API 的稳定性。
