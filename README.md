# FragRelay（46-fragrelay）

**所属领域**：系统与存储  
**子方向**：畸形字节流对抗编解码 — 应急 Mesh 通信行业  
**帧机理**：分片突发 + 齐套位图重装（非 TLV、非 COBS/SLIP、非定宽 XOR 梳）

## 产品页面

登录 · 突发片投喂 · 拼包预览 · 正式报文册 · 残片冷库 · 空口时延板

## 一键起栈（交付）

```bash
docker compose up -d --build
```

浏览器访问：<http://localhost:15011>  
默认操作员：`mesh01` / `mesh01`  
SQLite 路径：环境变量 `FRAGRELAY_DB`（默认 `data/fragrelay.sqlite`）

## 本地开发

```bash
pip install -r requirements.txt
set FRAGRELAY_DB=data/fragrelay.sqlite   # Windows
python -m uvicorn backend.fragrelay.app:app --reload --port 15011
pytest
```

## 主链路

1. 操作员登录 Mesh 控制台  
2. 向网关投喂分片（序号 + 总片数 + 载荷 + 校验和）  
3. 位图累计齐套后在《正式报文册》升册（种子演示会话 `MSG-SEED-001`）  
4. 超时残片进入《残片冷库》；空口样本记入《空口时延板》

## 十五刀空桩

见根目录 `CUTS.md`；`POST /api/cuts/cut01` … `cut15` 默认返回 `pending`。

## 后端布局

`backend/fragrelay/`：`app.py`、`db.py`、`auth.py`、`seed.py`、`burst/`（`fragment.py`、`bitmap.py` + 15 cuts）、`mesh/`、`coldfrag/`、`airperf/`、`relay/`、`routes/`、`cut_registry.py`

## 端口与 compose

- 宿主机与容器均暴露 **15011**
- compose 将命名卷挂载到 `/app/data`，与 `FRAGRELAY_DB` 默认路径一致