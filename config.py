import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Configuration
# List of API keys for rotation
# Split by comma and strip whitespace
API_KEYS = [key.strip() for key in os.getenv("API_KEYS", "").split(",") if key.strip()]

# API Base URL configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://101.132.188.184:3000/v1")
# Model Configuration
MODEL_NAME = os.getenv("MODEL_NAME", "claude-haiku-4-5-20251001")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.3"))

# Threading Configuration
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "2"))

# File Paths
INPUT_CSV = os.getenv("INPUT_CSV", "black-zero358_starred_repos.csv")
OUTPUT_PASS1 = os.getenv("OUTPUT_PASS1", "repo_categories_pass1.csv")
OUTPUT_FINAL = os.getenv("OUTPUT_FINAL", "output.csv")

# Debug Configuration
DEBUG_MODE = os.getenv("DEBUG_MODE", "False").lower() == "true"
DEBUG_LIMIT = int(os.getenv("DEBUG_LIMIT", "2"))


# Category optimization settings
SYSTEM_PROMPT_TEMPLATE = """您是一位能对 GitHub 仓库进行分类的助手。

仓库名称：{name}

描述：{description}

README 代码片段：{readme}

请将此仓库归类到一个简洁的技术类别中（例如，“Web 框架”、“机器学习”、“系统优化工具”、“网络优化工具”）。

仅返回类别名称。"""

PASS2_SYSTEM_PROMPT_TEMPLATE = """您是一位能对 GitHub 仓库进行分类的助手。

仓库名称：{name}

描述：{description}

README 片段：{readme}

现有分类：{categories}

请对本仓库进行分类。如果现有分类合适，请优先选择其中一个。

如果没有合适的分类，请提供一个简洁明了的新技术分类。

仅返回分类名称。"""
