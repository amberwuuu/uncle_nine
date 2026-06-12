# Uncle Nine Backend - POC Phase

九叔後端 API - Phase 1 POC 實作

## 目前實作功能

### ✅ 已完成
- [x] FastAPI 專案架構
- [x] 文本前處理 Pipeline
  - 提取並移除 URL、@mention、#hashtag
  - 移除 emoji 和特殊符號
  - 簡體轉繁體（OpenCC）
  - 全形轉半形
  - 空白字符正規化
- [x] OpenAI Embedding 整合
- [x] POST /api/articles endpoint
  - 接收文章內容
  - 執行前處理
  - 生成 embedding
  - 相似度比對（cosine similarity）
  - 回傳相似文章列表
- [x] 測試用網軍文案範例
- [x] 單元測試（前處理器）

### 🚧 待實作（後續）
- [ ] PostgreSQL + pgvector 整合
- [ ] Redis 快取
- [ ] 叢集演算法
- [ ] CIB 可疑分數計算
- [ ] 帳號位置信號分析
- [ ] GET /api/clusters
- [ ] GET /api/accounts
- [ ] GET /api/stats

## 快速開始

### 1. 安裝依賴

```bash
cd backend
pip install -r requirements.txt
```

### 2. 設定環境變數

複製 `.env.example` 到 `.env` 並填入你的 OpenAI API Key:

```bash
cp ../.env.example ../.env
```

編輯 `.env`:
```
OPENAI_API_KEY=sk-your-api-key-here
```

### 3. 運行 API Server

```bash
# 開發模式（自動重載）
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API 會在 http://localhost:8000 運行

### 4. 查看 API 文件

開啟瀏覽器訪問：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 5. 測試 API

使用提供的測試腳本：

```bash
# 確保 API Server 已運行
python test_api.py
```

或使用 curl:

```bash
curl -X POST "http://localhost:8000/api/articles" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "民進黨執政8年💩台灣經濟倒退嚕！看看物價飆漲📈年輕人買不起房🏠",
    "author_username": "test_user"
  }'
```

## 運行測試

```bash
# 運行所有測試
pytest

# 運行特定測試文件
pytest tests/test_preprocessor.py -v

# 顯示詳細輸出
pytest -v -s
```

## 專案結構

```
backend/
├── app/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置管理
│   ├── api/
│   │   ├── articles.py      # POST /api/articles
│   │   └── schemas.py       # Pydantic models
│   └── services/
│       ├── preprocessor.py  # 文本前處理
│       └── embedder.py      # Embedding 服務
├── tests/
│   ├── test_samples.py      # 測試用網軍文案
│   └── test_preprocessor.py # 前處理器測試
├── requirements.txt
└── test_api.py             # API 整合測試腳本
```

## API 使用範例

### 提交文章

**請求:**
```json
POST /api/articles
{
  "content": "文章內容...",
  "author_username": "user123"
}
```

**回應:**
```json
{
  "article_id": "uuid",
  "raw_content": "原始內容...",
  "cleaned_content": "清洗後內容...",
  "metadata": {
    "urls": ["https://..."],
    "mentions": ["user1", "user2"],
    "hashtags": ["tag1", "tag2"]
  },
  "cluster_id": null,
  "similar_articles": [
    {
      "article_id": "uuid2",
      "similarity_score": 0.92,
      "content": "相似文章內容...",
      "author_username": "user456",
      "posted_at": "2024-01-01T00:00:00"
    }
  ],
  "suspicion_score": 0.75,
  "message": "找到 3 篇相似文章，可能為 CIB 行為"
}
```

## 前處理 Pipeline 說明

### Step 1: 清洗
1. 提取 URL、@mention、#hashtag（儲存到 metadata）
2. 移除 URL
3. 移除 emoji
4. 移除 @mention 和 #hashtag
5. 移除特殊符號（保留中英文、數字和基本標點）

### Step 2: 正規化
1. 簡體轉繁體（OpenCC）
2. 全形轉半形
3. 統一空白字符（多個空格/換行合併為單一空格）

### 範例

**原文:**
```
民进党執政8年💩台湾经济倒退噜！看看物价飙涨📈年轻人买不起房🏠賴清德還有脸说经济成长？笑死人了😂#下架民進黨
```

**清洗後:**
```
民進黨執政8年台灣經濟倒退嚕看看物價飆漲年輕人買不起房賴清德還有臉說經濟成長笑死人了
```

**Metadata:**
```json
{
  "urls": [],
  "mentions": [],
  "hashtags": ["下架民進黨"]
}
```

## 注意事項

- **POC 階段**: 目前使用記憶體存儲，重啟後資料會遺失
- **OpenAI API**: 需要有效的 API Key 和足夠的額度
- **相似度閾值**: 預設 0.85，可在 `.env` 調整 `SIMILARITY_THRESHOLD`
- **標點符號**: 目前保留基本標點，可根據實驗結果決定是否移除

## Troubleshooting

### OpenAI API 錯誤
確認 `.env` 中的 `OPENAI_API_KEY` 正確且有效

### 簡繁轉換問題
確保已安裝 `opencc-python-reimplemented`:
```bash
pip install opencc-python-reimplemented
```

### Import 錯誤
確保在 `backend` 目錄下執行命令
