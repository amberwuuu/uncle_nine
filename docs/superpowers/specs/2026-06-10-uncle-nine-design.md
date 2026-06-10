# Uncle Nine 九叔 — CIB Detection System Design

## Overview

九叔是一個偵測社群媒體上「協同性造假行為」（Coordinated Inauthentic Behavior, CIB）的工具，初期鎖定 Threads 平台。核心功能是判斷文章是否為大量複製的網軍文，**不做事實查核**，只看「行為」。

專案名稱致敬林正英主演的經典殭屍片——網軍集體複製貼上就像殭屍出籠，九叔負責扔糯米、貼桃木劍。

## Phased Delivery

### Phase 1: POC — 文章比對引擎 + Dashboard（本文件範圍）

手動提交文章，驗證語意比對的可行性與誤判率。偵測文章是否被短時間大量複製，記錄發文者帳號與位置信號。

### Phase 2: Threads Bot

開放使用者在 Threads @ 九叔，即時回覆該文章的 CIB 可疑程度。

### Phase 3: 主動監控 + 規模化

半自動關鍵字產生、Celery 多佇列、SimHash 快篩層、帳號風險評分、Scraper Failover。

---

## Phase 1 POC 設計

### 核心價值命題

> 給我一篇文章，我能告訴你：它有沒有被大量複製、被誰複製、這些帳號有多可疑。

### 技術棧

| 層級 | 技術 | 原因 |
|------|------|------|
| 後端 API | Python + FastAPI | async 支援、NLP 生態系完整 |
| 背景排程 | FastAPI BackgroundTasks | POC 不需要 Celery 的複雜度 |
| 主資料庫 | PostgreSQL + pgvector | 關聯式資料 + 向量相似度搜尋合一 |
| 快取 | Redis | API rate limit 計數、熱資料快取 |
| Embedding | OpenAI Embedding API（初期）| 快速驗證效果，確認後換自架開源模型 |
| 前端 | React | 考慮後續擴展性 |
| 部署 | Hetzner VPS (CPX11) | €4.5/月，全部服務跑一台 |
| 容器化 | Docker Compose | 一鍵啟動所有服務 |

### 系統架構

```
使用者
  │
  ├─ 手動貼入文章（Web 表單）
  │
  ▼
┌─────────────────────────────────────┐
│  FastAPI Server                     │
│                                     │
│  POST /api/articles                 │
│    → 文本前處理                     │
│    → Embedding API call             │
│    → pgvector 相似度搜尋            │
│    → 叢集歸類                       │
│    → 回傳分析結果                   │
│                                     │
│  GET  /api/clusters                 │
│  GET  /api/clusters/:id             │
│  GET  /api/accounts                 │
│  GET  /api/stats                    │
│                                     │
└──────────┬──────────────────────────┘
           │
  ┌────────┴────────┐
  │                 │
PostgreSQL        Redis
+ pgvector        rate limit
                  cache
  │
  ▼
React Dashboard
├─ 叢集列表（按可疑程度排序）
├─ 叢集詳情（所有相似文章 + 文字差異對比）
├─ 發文者列表（帳號、位置信號、發文數量）
└─ 系統統計（文章總數、叢集數、偵測率）
```

### 資料模型

#### posts（文章）

| 欄位 | 類型 | 說明 |
|------|------|------|
| id | UUID | 主鍵 |
| threads_post_id | VARCHAR | Threads 原始文章 ID（可為空，手動提交時無） |
| raw_content | TEXT | 原始文章內容 |
| cleaned_content | TEXT | 前處理後的文章內容 |
| embedding | VECTOR(1536) | 文章的語意向量（維度依模型而定） |
| author_account_id | FK → accounts | 發文者帳號 |
| posted_at | TIMESTAMP | 原始發文時間（手動提交時可選填，未填則為 null） |
| submitted_at | TIMESTAMP | 提交到系統的時間 |
| source | ENUM | 'manual' / 'api_search' / 'bot_mention' |
| cluster_id | FK → clusters | 所屬叢集（可為空） |
| metadata | JSONB | 原始 hashtags, mentions, URLs 等 |

#### accounts（帳號）

| 欄位 | 類型 | 說明 |
|------|------|------|
| id | UUID | 主鍵 |
| threads_user_id | VARCHAR | Threads 帳號 ID |
| username | VARCHAR | 帳號名稱 |
| profile_location | VARCHAR | 帳號自填位置（可為空） |
| language_signals | JSONB | 用詞特徵（簡體字比例、中國用語出現次數） |
| posting_hours | JSONB | 發文時間分佈（24 小時直方圖） |
| follower_count | INTEGER | 粉絲數 |
| following_count | INTEGER | 追蹤數 |
| account_created_at | TIMESTAMP | 帳號建立時間（如 API 可取得） |
| total_posts_in_db | INTEGER | 系統內的發文數量 |
| first_seen_at | TIMESTAMP | 首次在系統中出現的時間 |

#### clusters（叢集）

| 欄位 | 類型 | 說明 |
|------|------|------|
| id | UUID | 主鍵 |
| representative_content | TEXT | 代表性文章內容（叢集中最早的文章） |
| post_count | INTEGER | 叢集內文章數量 |
| unique_authors | INTEGER | 不同帳號數量 |
| first_seen_at | TIMESTAMP | 叢集內最早的文章時間 |
| last_seen_at | TIMESTAMP | 叢集內最晚的文章時間 |
| burst_duration_hours | FLOAT | 爆發持續時間（last - first） |
| suspicion_score | FLOAT | CIB 可疑分數（0-1） |
| status | ENUM | 'active' / 'expired' / 'dismissed' |

### 文本前處理 Pipeline

```
原始文章
  │
  ▼ Step 1: 清洗
  ├─ 提取並記錄 URL（存入 metadata）
  ├─ 移除 URL、emoji、特殊符號
  ├─ 提取並記錄 @mention 和 #hashtag（存入 metadata）
  │
  ▼ Step 2: 正規化
  ├─ 繁簡轉換（OpenCC, 統一為繁體）
  ├─ 全形 → 半形
  └─ 統一標點符號
  │
  ▼ Step 3: Embedding
  清洗後全文 → OpenAI Embedding API → VECTOR(1536)
```

### 叢集演算法

採用 **增量式叢集（Incremental Clustering）**：

1. 新文章進入系統，產生 embedding
2. 用 pgvector 做 cosine similarity 搜尋，找出所有相似度 > threshold 的現有文章
3. 如果找到相似文章：
   - 如果相似文章已有 cluster → 加入該 cluster
   - 如果相似文章無 cluster → 建立新 cluster，兩篇都加入
4. 如果沒找到 → 文章獨立存在，不歸入任何 cluster
5. 每次 cluster 更新時，重新計算 suspicion_score

**相似度閾值**：初始設為 0.85，POC 階段需要用真實資料實驗調整。Dashboard 上應顯示 similarity score，方便人工判斷閾值是否合理。

### CIB 可疑分數計算

`suspicion_score` 綜合以下信號：

| 信號 | 權重 | 說明 |
|------|------|------|
| post_count | 高 | 叢集內文章數量越多越可疑 |
| unique_authors | 高 | 不同帳號越多越可疑（排除同一人重複發文） |
| burst_duration | 中 | 短時間爆發比長期慢速更可疑 |
| avg_similarity | 中 | 平均相似度越高（越像模板）越可疑 |
| author_signals | 低 | 帳號位置信號的異常程度 |

POC 階段先用簡單的加權公式，觀察實際效果後再調整。

### 發文者位置信號

三種位置推斷方式，都記錄但不做硬性判定：

**1. 帳號自填位置（profile_location）**
- 直接從 Threads API 取得
- 不可靠但可作為參考

**2. 用詞特徵分析（language_signals）**
- 偵測簡體字使用比例
- 偵測中國大陸用語：視頻/點贊/軟件/網絡/信息 vs 影片/按讚/軟體/網路/資訊
- 儲存為 JSONB：`{"simplified_ratio": 0.15, "cn_terms": ["視頻", "點贊"], "cn_term_count": 3}`

**3. 發文時間分佈（posting_hours）**
- 記錄每篇文章的發文小時（UTC+8）
- 儲存為 24 小時直方圖：`{"0": 2, "1": 5, "2": 8, ...}`
- 異常指標：凌晨 2-5 點 (UTC+8) 活躍度高

### API 設計

```
POST /api/articles
  Body: { content: string, source_url?: string, author_username?: string }
  Response: { article_id, cluster_id?, similar_articles[], suspicion_score? }

GET /api/clusters
  Query: ?sort=suspicion_score&status=active&limit=20
  Response: { clusters: [{ id, representative_content, post_count, unique_authors, suspicion_score, burst_duration_hours }] }

GET /api/clusters/:id
  Response: { cluster, articles: [{ content, similarity_score, author, posted_at }] }

GET /api/accounts
  Query: ?sort=total_posts&limit=20
  Response: { accounts: [{ username, total_posts_in_db, profile_location, language_signals, clusters_involved }] }

GET /api/stats
  Response: { total_articles, total_clusters, active_clusters, total_accounts, articles_today }
```

### React Dashboard 頁面

**1. Overview（首頁）**
- 系統統計卡片（文章總數、叢集數、今日新增）
- 最新偵測到的可疑叢集列表

**2. Clusters（叢集列表）**
- 按可疑分數排序的叢集卡片
- 每張卡片顯示：代表性文章摘要、文章數、帳號數、爆發時長、可疑分數
- 篩選：active / expired / dismissed

**3. Cluster Detail（叢集詳情）**
- 代表性文章全文
- 所有相似文章列表（含相似度分數）
- 文字差異對比（highlight 不同的地方）
- 發文時間軸（timeline）
- 關聯帳號列表

**4. Accounts（帳號列表）**
- 按系統內出現次數排序
- 顯示：用戶名、發文數、參與叢集數、位置信號
- 點開可看該帳號在系統內的所有文章

**5. Submit（提交文章）**
- 文字輸入框（貼上文章內容）
- 可選填：來源 URL、作者帳號
- 提交後即時顯示分析結果

### 專案目錄結構

```
uncle_nine/
├── docker-compose.yml
├── .env.example
│
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # 環境變數、設定
│   │   ├── models/
│   │   │   ├── post.py          # Post SQLAlchemy model
│   │   │   ├── account.py       # Account model
│   │   │   └── cluster.py       # Cluster model
│   │   ├── api/
│   │   │   ├── articles.py      # POST /api/articles
│   │   │   ├── clusters.py      # GET /api/clusters
│   │   │   ├── accounts.py      # GET /api/accounts
│   │   │   └── stats.py         # GET /api/stats
│   │   ├── services/
│   │   │   ├── preprocessor.py  # 文本前處理 pipeline
│   │   │   ├── embedder.py      # Embedding API 呼叫
│   │   │   ├── clusterer.py     # 增量式叢集演算法
│   │   │   ├── scorer.py        # CIB 可疑分數計算
│   │   │   └── location.py      # 位置信號分析
│   │   └── db/
│   │       ├── database.py      # DB 連線管理
│   │       └── migrations/      # Alembic migrations
│   ├── requirements.txt
│   ├── Dockerfile
│   └── tests/
│       ├── test_preprocessor.py
│       ├── test_clusterer.py
│       └── test_scorer.py
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── pages/
│   │   │   ├── Overview.tsx
│   │   │   ├── Clusters.tsx
│   │   │   ├── ClusterDetail.tsx
│   │   │   ├── Accounts.tsx
│   │   │   └── Submit.tsx
│   │   └── components/
│   │       ├── ClusterCard.tsx
│   │       ├── ArticleDiff.tsx
│   │       ├── Timeline.tsx
│   │       └── AccountCard.tsx
│   ├── package.json
│   └── Dockerfile
│
└── scripts/
    └── seed_test_data.py        # 測試用假資料產生器
```

### Docker Compose 服務

```yaml
services:
  backend:    # FastAPI, port 8000
  frontend:   # React dev server, port 3000
  postgres:   # PostgreSQL + pgvector, port 5432
  redis:      # Redis, port 6379
```

### POC 成功標準

1. 手動貼入一篇已知的網軍文 → 系統能從資料庫找出相似文章
2. 相似度分數合理（真正相似 > 0.85，不相關 < 0.6）
3. Dashboard 能看到叢集列表，點開能看到所有相似文章和文字差異
4. 發文者帳號和位置信號被正確記錄和展示
5. 叢集的 burst_duration 能反映「短時間大量複製」的特徵

### 已知限制與未來改進

| 限制 | 原因 | Phase 2/3 改進方向 |
|------|------|---------------------|
| 只能手動提交 | POC 驗證核心演算法 | Phase 2: Threads Bot @mention |
| 無法主動發現新網軍文 | 沒有 firehose API | Phase 3: 關鍵字監控 + Scraper |
| 可能誤判合法病毒傳播 | 純行為偵測的天然限制 | 收集誤判案例，訓練分類器 |
| Embedding 成本 | 使用 OpenAI API | 驗證後換自架開源模型 |
| 單機部署 | POC 規模 | 需要時再拆微服務 |

### 未來 Phase 2 擴展點

架構預留的擴展接口：

- `POST /webhook/threads` — 接收 Threads @mention webhook
- `source` 欄位支援 `'bot_mention'` — 區分文章來源
- `accounts` 表已包含位置信號欄位 — Bot 回覆時可直接引用
- API 設計已 RESTful — 前端和 Bot 共用同一套 API
