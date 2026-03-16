# 🍠 小红书热点搜索 Agent

基于 React + FastAPI + LangChain 构建的小红书热点搜索工具。

## 功能

- 🔍 搜索小红书热门笔记
- 📊 按点赞数筛选
- 🤖 AI Agent 自然语言交互（需配置 API Key）
- 🎨 漂亮的 React 前端界面

## 项目结构

```
xhs-agent/
├── backend/           # 后端
│   ├── crawler.py     # 小红书爬虫
│   ├── agent.py       # LangChain AI Agent
│   ├── api.py         # FastAPI 接口
│   └── .env           # 环境变量配置（需自己创建）
│
└── frontend/          # React 前端
    └── src/
        ├── App.tsx    # 主界面
        └── App.css    # 样式
```

## 安装步骤

### 1. 克隆项目

```bash
git clone <你的仓库地址>
cd xhs-agent
```

### 2. 安装后端依赖

```bash
cd backend

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Mac/Linux
# venv\Scripts\activate   # Windows

# 安装依赖
pip install playwright langchain langchain-anthropic langgraph python-dotenv fastapi uvicorn -i https://pypi.tuna.tsinghua.edu.cn/simple

# 安装浏览器
playwright install chromium
```

### 3. 配置 API Key（可选，AI 对话功能需要）

在 `backend/` 目录下创建 `.env` 文件：

```
ANTHROPIC_API_KEY=你的API_Key
ANTHROPIC_BASE_URL=你的API_Base_URL
```

### 4. 安装前端依赖

```bash
cd ../frontend
npm install
```

## 运行

### 启动后端（终端 1）

```bash
cd backend
source venv/bin/activate
python api.py
```

### 启动前端（终端 2）

```bash
cd frontend
npm start
```

然后访问 http://localhost:3000

## 首次使用

1. 首次搜索时会打开浏览器，需要手动登录小红书
2. 登录后回到终端按回车
3. 登录状态会自动保存，之后不需要重复登录

## 注意事项

- 爬虫功能不需要 API Key
- AI Agent 对话功能需要配置 API Key
- 请勿频繁爬取，避免被封禁

## 技术栈

- **前端**: React + TypeScript
- **后端**: FastAPI + Python
- **爬虫**: Playwright
- **AI**: LangChain + Claude

---

Made with ❤️
