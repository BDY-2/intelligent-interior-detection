"""
Autodetect MCP Server — 汽车内饰多任务质检
============================================
为 Nexent Agent 提供检测数据 CRUD + 多领域分析接口。

数据库: D:/Autodetect/intelligent-interior-detection-master/data/detection.db
启动:   python mcp_server.py [--port 5070] [--db-path <path>]
MCP URL: http://0.0.0.0:{port}/mcp
服务名: autodetect-mcp

工具列表:
  ── 通用 CRUD（11 个）──
  query_records       - 多条件筛选
  get_record          - 按 ID 查单条
  create_record       - 新增检测记录
  update_record       - 修改 + 复核
  delete_record       - 软删除
  restore_record      - 恢复
  get_stats           - KPI 概览
  get_daily_trend     - 每日趋势
  get_vehicle_stats   - 车型统计
  list_batches        - 批次列表
  list_vehicles       - 车型/工位列表
  ── 双针装饰线（5 个）──
  save_stitch_record  - 保存双针结果
  query_stitch_records- 查询双针记录
  analyze_stitch      - 双针偏移分析
  get_stitch_stats    - 双针批次统计
  query_stitch_standards - 双针质量标准
  ── 单针偏移（5 个）──
  save_single_stitch_record
  query_single_stitch_records
  analyze_single_stitch
  get_single_stitch_stats
  query_single_stitch_standards
  ── 孔径分析（5 个）──
  save_hole_record
  query_hole_records
  analyze_hole
  get_hole_stats
  query_hole_standards
"""

import json
import os
import sys
import argparse
import random
from datetime import datetime, timedelta, date

from mcp.server.fastmcp import FastMCP

# ── 将现有项目 src 加入搜索路径 ──────────────────────────────
PROJECT_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "intelligent-interior-detection-master")
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from database.db_manager import DatabaseManager

# ── 知识库路径 ──────────────────────────────────────────
KNOWLEDGE_DIR = os.path.join(PROJECT_ROOT, "knowledge")


def _load_knowledge(vehicle: str = "通用") -> dict:
    """从 knowledge/ 文件夹加载指定车型的标准 JSON。
    找不到该车型时 fallback 到 通用.json。
    """
    # 先找精确匹配
    knowledge_file = os.path.join(KNOWLEDGE_DIR, f"{vehicle}.json")
    if not os.path.exists(knowledge_file):
        # 模糊匹配
        for fname in os.listdir(KNOWLEDGE_DIR):
            if fname.endswith(".json") and vehicle in fname:
                knowledge_file = os.path.join(KNOWLEDGE_DIR, fname)
                break
    # fallback 通用
    if not os.path.exists(knowledge_file):
        knowledge_file = os.path.join(KNOWLEDGE_DIR, "通用.json")
    if not os.path.exists(knowledge_file):
        return {"vehicle": vehicle, "standards": {}}
    with open(knowledge_file, "r", encoding="utf-8") as f:
        return json.load(f)


def _get_task_standard(vehicle: str, task_type: str):
    """获取指定车型 + 任务类型的标准 dict"""
    kb = _load_knowledge(vehicle)
    return kb.get("standards", {}).get(task_type, {})


def _list_knowledge_files() -> list:
    """列出所有知识库文件"""
    if not os.path.isdir(KNOWLEDGE_DIR):
        return []
    files = []
    for fname in sorted(os.listdir(KNOWLEDGE_DIR)):
        if fname.endswith(".json"):
            fpath = os.path.join(KNOWLEDGE_DIR, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                files.append({
                    "filename": fname,
                    "vehicle": data.get("vehicle", fname.replace(".json", "")),
                    "description": data.get("description", ""),
                    "task_types": list(data.get("standards", {}).keys()),
                })
            except Exception:
                files.append({"filename": fname, "vehicle": fname.replace(".json", ""), "error": "解析失败"})
    return files


def _save_knowledge_file(vehicle: str, data: dict) -> bool:
    """保存知识库 JSON 文件"""
    os.makedirs(KNOWLEDGE_DIR, exist_ok=True)
    fpath = os.path.join(KNOWLEDGE_DIR, f"{vehicle}.json")
    with open(fpath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return True


def _delete_knowledge_file(vehicle: str) -> bool:
    """删除知识库文件"""
    fpath = os.path.join(KNOWLEDGE_DIR, f"{vehicle}.json")
    if os.path.exists(fpath):
        os.remove(fpath)
        return True
    return False


# ── 全局常量（双针装饰线行业规范） ──────────────────────────
STANDARD_D_MM = 4.0
TOLERANCE_MM = 1.0
NUM_SAMPLE_ROWS = 56

WORKSTATIONS = [
    "1号工位-前靠背", "2号工位-后靠背", "3号工位-坐垫",
    "4号工位-前扶手", "5号工位-后扶手", "6号工位-头枕",
]

DEFECT_CAUSES = {
    "d1偏大(单侧偏外)": {
        "causes": ["左侧缝线张力过小", "左侧针位向外偏移", "左侧送布牙磨损"],
        "fixes": ["调大左侧面线张力至 1700-2100cN", "用标准样块校准左侧针位",
                  "检查左侧送布牙，磨损则更换"],
    },
    "d1偏小(单侧偏内)": {
        "causes": ["左侧缝线张力过大", "左侧针位向内偏移", "布料弹性回缩"],
        "fixes": ["调小左侧面线张力", "检查左侧定位挡块", "对弹性面料增加衬布"],
    },
    "d2偏大(单侧偏外)": {
        "causes": ["右侧缝线张力过小", "右侧针位向外偏移", "右侧送布牙磨损"],
        "fixes": ["调大右侧面线张力至 1700-2100cN", "用标准样块校准右侧针位",
                  "检查右侧送布牙"],
    },
    "d2偏小(单侧偏内)": {
        "causes": ["右侧缝线张力过大", "右侧针位向内偏移"],
        "fixes": ["调小右侧面线张力", "检查右侧定位挡块"],
    },
    "双侧同向偏移": {
        "causes": ["双针间距未校准", "针板整体偏移", "缝纫机安装松动"],
        "fixes": ["用标准样块重新校准双针中心距（公差≤±0.5mm）",
                  "检查针板固定螺丝，重新打定位销",
                  "检查缝纫机底座安装"],
    },
    "双侧异向偏移": {
        "causes": ["布料送布时整体偏移", "操作员上料未对齐", "压脚压力不足"],
        "fixes": ["调整送布机构同步性", "加强操作员培训，增加辅助定位激光线",
                  "调大压脚压力至标准值"],
    },
    "间歇性偏移": {
        "causes": ["送布机构不稳定", "张力调节器松动", "操作员操作不一致"],
        "fixes": ["检查送布机构传动部件", "紧固张力调节器并打标记",
                  "统一操作规范，增加防错工装"],
    },
}


# ============================================================
# 全局常量 — 单针偏移
# ============================================================
SINGLE_STITCH_STANDARD_D_MM = 4.0
SINGLE_STITCH_TOLERANCE_MM = 1.0
SINGLE_STITCH_SAMPLE_ROWS = 56

SINGLE_STITCH_DEFECT_CAUSES = {
    "偏外": {
        "causes": ["缝线张力过小", "针位向外偏移", "送布牙磨损"],
        "fixes": ["调大缝线张力至 1700-2100cN", "用标准样块校准针位",
                  "检查送布牙，磨损则更换"],
    },
    "偏内": {
        "causes": ["缝线张力过大", "针位向内偏移", "布料弹性回缩"],
        "fixes": ["调小缝线张力", "检查定位挡块", "对弹性面料增加衬布"],
    },
    "间歇性偏移": {
        "causes": ["送布机构不稳定", "张力调节器松动", "操作员操作不一致"],
        "fixes": ["检查送布机构传动部件", "紧固张力调节器并打标记",
                  "统一操作规范，增加防错工装"],
    },
}

# ============================================================
# 全局常量 — 孔径分析
# ============================================================
HOLE_STANDARD_D_MM = 10.0
HOLE_TOLERANCE_MM = 0.8
HOLE_SAMPLE_ANGLES = 8  # 测量 8 个方向上的直径

HOLE_DEFECT_CAUSES = {
    "孔径偏大": {
        "causes": ["模具磨损", "冲压力不足", "材料回弹过大"],
        "fixes": ["检查模具尺寸，超差则更换", "调整冲压力至标准值",
                  "检查材料批次，验证回弹率"],
    },
    "孔径偏小": {
        "causes": ["模具积垢", "材料收缩", "冲压速度过快"],
        "fixes": ["清洁模具表面", "检查材料收缩率",
                  "降低冲压速度或增加保压时间"],
    },
    "椭圆度超标": {
        "causes": ["模具不对中", "冲头偏磨", "上下模间隙不均"],
        "fixes": ["重新校准上下模对中度", "检查冲头磨损，研磨或更换",
                  "调整模具间隙至设计公差"],
    },
    "位置偏移": {
        "causes": ["定位销磨损", "板材定位不准", "送料机构偏移"],
        "fixes": ["更换定位销", "校准板材定位基准",
                  "检查送料机构同步性"],
    },
}


def _classify_defect(r_or_d1, d2=None):
    """根据 d1/d2 偏移方向分类缺陷类型"""
    if d2 is not None:
        d1, d2_val = r_or_d1, d2
    else:
        d1 = r_or_d1.get("d1_mean_mm", r_or_d1.get("d1", {}).get("mean_mm", STANDARD_D_MM))
        d2_val = r_or_d1.get("d2_mean_mm", r_or_d1.get("d2", {}).get("mean_mm", STANDARD_D_MM))
    lo, hi = STANDARD_D_MM - TOLERANCE_MM, STANDARD_D_MM + TOLERANCE_MM
    d1_ok = lo <= d1 <= hi
    d2_ok = lo <= d2_val <= hi

    if d1_ok and d2_ok:
        return "正常"
    if not d1_ok and not d2_ok:
        if (d1 > hi and d2_val > hi) or (d1 < lo and d2_val < lo):
            return "双侧同向偏移"
        else:
            return "双侧异向偏移"
    if not d1_ok:
        return "d1偏大(单侧偏外)" if d1 > hi else "d1偏小(单侧偏内)"
    return "d2偏大(单侧偏外)" if d2_val > hi else "d2偏小(单侧偏内)"


def _classify_single_stitch(d_mm):
    """单针偏移缺陷分类"""
    lo = SINGLE_STITCH_STANDARD_D_MM - SINGLE_STITCH_TOLERANCE_MM
    hi = SINGLE_STITCH_STANDARD_D_MM + SINGLE_STITCH_TOLERANCE_MM
    if lo <= d_mm <= hi:
        return "正常"
    if d_mm > hi:
        return "偏外"
    if d_mm < lo:
        return "偏内"
    return "间歇性偏移"


def _classify_hole(d_mean, d_std, d_mean_ok, ovality_ok):
    """孔径缺陷分类"""
    if d_mean_ok and ovality_ok:
        return "正常"
    if not d_mean_ok and not ovality_ok:
        return "孔径偏大" if d_mean > HOLE_STANDARD_D_MM + HOLE_TOLERANCE_MM else "孔径偏小"
    if not d_mean_ok:
        return "孔径偏大" if d_mean > HOLE_STANDARD_D_MM + HOLE_TOLERANCE_MM else "孔径偏小"
    return "椭圆度超标"


# ═══════════════════════════════════════════════════════════════
# MCP Server 初始化
# ═══════════════════════════════════════════════════════════════

def parse_args():
    p = argparse.ArgumentParser(description="Autodetect MCP Server")
    p.add_argument("--port", type=int, default=5070, help="监听端口 (默认 5070)")
    p.add_argument("--db-path", type=str, default=None,
                   help="数据库文件路径 (默认: 项目 data/detection.db)")
    return p.parse_args()


args = parse_args()

# 数据库路径
if args.db_path:
    DB_PATH = args.db_path
else:
    DATA_DIR = os.path.join(PROJECT_ROOT, "data")
    os.makedirs(DATA_DIR, exist_ok=True)
    DB_PATH = os.path.join(DATA_DIR, "detection.db")

db = DatabaseManager(DB_PATH)
mcp = FastMCP("autodetect-mcp", host="0.0.0.0", port=args.port)

# ── 确保 stitch_inspection 表存在 ──────────────────────────
STITCH_SCHEMA = """
CREATE TABLE IF NOT EXISTS stitch_inspection (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    image_id        TEXT    NOT NULL,
    batch_number    TEXT    NOT NULL,
    workstation     TEXT    NOT NULL DEFAULT '',
    verdict         TEXT    NOT NULL CHECK(verdict IN ('OK', 'NG')),
    severity        TEXT    NOT NULL CHECK(severity IN ('合格', '轻微', '中度', '严重')),
    defect_type     TEXT    NOT NULL DEFAULT '',
    max_deviation_mm REAL   NOT NULL,
    d1_mean_mm      REAL    NOT NULL,
    d1_std_mm       REAL    NOT NULL DEFAULT 0,
    d1_min_mm       REAL    NOT NULL DEFAULT 0,
    d1_max_mm       REAL    NOT NULL DEFAULT 0,
    d1_bad_points   INTEGER NOT NULL DEFAULT 0,
    d1_total_points INTEGER NOT NULL DEFAULT 56,
    d2_mean_mm      REAL    NOT NULL,
    d2_std_mm       REAL    NOT NULL DEFAULT 0,
    d2_min_mm       REAL    NOT NULL DEFAULT 0,
    d2_max_mm       REAL    NOT NULL DEFAULT 0,
    d2_bad_points   INTEGER NOT NULL DEFAULT 0,
    d2_total_points INTEGER NOT NULL DEFAULT 56,
    angle_deg       REAL    NOT NULL DEFAULT 0,
    causes          TEXT    NOT NULL DEFAULT '[]',
    fixes           TEXT    NOT NULL DEFAULT '[]',
    created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_stitch_batch
    ON stitch_inspection(batch_number);
CREATE INDEX IF NOT EXISTS idx_stitch_workstation
    ON stitch_inspection(workstation);
CREATE INDEX IF NOT EXISTS idx_stitch_verdict
    ON stitch_inspection(verdict);
CREATE INDEX IF NOT EXISTS idx_stitch_severity
    ON stitch_inspection(severity);
CREATE INDEX IF NOT EXISTS idx_stitch_created
    ON stitch_inspection(created_at);
"""
# executescript 支持多语句，通过底层连接执行
conn = db.get_connection()
conn.executescript(STITCH_SCHEMA)
conn.commit()

# ── 确保 single_stitch_inspection 表存在 ─────────────────────
SINGLE_STITCH_SCHEMA = """
CREATE TABLE IF NOT EXISTS single_stitch_inspection (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    image_id        TEXT    NOT NULL,
    batch_number    TEXT    NOT NULL,
    workstation     TEXT    NOT NULL DEFAULT '',
    verdict         TEXT    NOT NULL CHECK(verdict IN ('OK', 'NG')),
    severity        TEXT    NOT NULL CHECK(severity IN ('合格', '轻微', '中度', '严重')),
    defect_type     TEXT    NOT NULL DEFAULT '',
    max_deviation_mm REAL   NOT NULL,
    d_mean_mm       REAL    NOT NULL,
    d_std_mm        REAL    NOT NULL DEFAULT 0,
    d_min_mm        REAL    NOT NULL DEFAULT 0,
    d_max_mm        REAL    NOT NULL DEFAULT 0,
    bad_points      INTEGER NOT NULL DEFAULT 0,
    total_points    INTEGER NOT NULL DEFAULT 56,
    angle_deg       REAL    NOT NULL DEFAULT 0,
    causes          TEXT    NOT NULL DEFAULT '[]',
    fixes           TEXT    NOT NULL DEFAULT '[]',
    created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_single_stitch_batch
    ON single_stitch_inspection(batch_number);
CREATE INDEX IF NOT EXISTS idx_single_stitch_workstation
    ON single_stitch_inspection(workstation);
CREATE INDEX IF NOT EXISTS idx_single_stitch_verdict
    ON single_stitch_inspection(verdict);
CREATE INDEX IF NOT EXISTS idx_single_stitch_severity
    ON single_stitch_inspection(severity);
CREATE INDEX IF NOT EXISTS idx_single_stitch_created
    ON single_stitch_inspection(created_at);
"""
conn.executescript(SINGLE_STITCH_SCHEMA)
conn.commit()

# ── 确保 hole_inspection 表存在 ──────────────────────────────
HOLE_SCHEMA = """
CREATE TABLE IF NOT EXISTS hole_inspection (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    image_id        TEXT    NOT NULL,
    batch_number    TEXT    NOT NULL,
    workstation     TEXT    NOT NULL DEFAULT '',
    verdict         TEXT    NOT NULL CHECK(verdict IN ('OK', 'NG')),
    severity        TEXT    NOT NULL CHECK(severity IN ('合格', '轻微', '中度', '严重')),
    defect_type     TEXT    NOT NULL DEFAULT '',
    max_deviation_mm REAL   NOT NULL,
    d_mean_mm       REAL    NOT NULL,
    d_std_mm        REAL    NOT NULL DEFAULT 0,
    d_min_mm        REAL    NOT NULL DEFAULT 0,
    d_max_mm        REAL    NOT NULL DEFAULT 0,
    ovality_mm      REAL    NOT NULL DEFAULT 0,
    sample_angles   INTEGER NOT NULL DEFAULT 8,
    position_x_mm   REAL    NOT NULL DEFAULT 0,
    position_y_mm   REAL    NOT NULL DEFAULT 0,
    causes          TEXT    NOT NULL DEFAULT '[]',
    fixes           TEXT    NOT NULL DEFAULT '[]',
    created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_hole_batch
    ON hole_inspection(batch_number);
CREATE INDEX IF NOT EXISTS idx_hole_workstation
    ON hole_inspection(workstation);
CREATE INDEX IF NOT EXISTS idx_hole_verdict
    ON hole_inspection(verdict);
CREATE INDEX IF NOT EXISTS idx_hole_severity
    ON hole_inspection(severity);
CREATE INDEX IF NOT EXISTS idx_hole_created
    ON hole_inspection(created_at);
"""
conn.executescript(HOLE_SCHEMA)
conn.commit()


# ═══════════════════════════════════════════════════════════════
# MCP 工具: 检测记录 CRUD
# ═══════════════════════════════════════════════════════════════

@mcp.tool()
def query_records(
    batch_number: str = "",
    vehicle: str = "",
    content: str = "",
    workstation: str = "",
    task_type: str = "",
    class_id: str = "",
    start_date: str = "",
    end_date: str = "",
    search_text: str = "",
    limit: int = 100,
    offset: int = 0,
) -> str:
    """
    多条件筛选查询检测记录。支持按任务类型、批次号、车型、加工内容、工位、
    检测结果、日期范围、关键词进行组合筛选。返回记录列表 + 总数。

    Args:
        batch_number: 批次号 (如 2026-07-08)
        vehicle: 车型 (如 F520M)
        content: 加工内容 (如 前靠背面套)
        workstation: 工位名称
        task_type: 任务类型 (双针装饰线/单针偏移/孔径分析/分类检测)
        class_id: 检测结果，0=不合格, 1=合格, 空=全部
        start_date: 起始日期 (YYYY-MM-DD)
        end_date: 截止日期 (YYYY-MM-DD)
        search_text: 关键词模糊搜索 (图片路径/标签/备注)
        limit: 每页条数，默认 100
        offset: 偏移量，默认 0
    """
    conditions = ["r.is_deleted = 0"]
    params = []

    if batch_number:
        conditions.append("r.batch_number = ?")
        params.append(batch_number)
    if vehicle:
        conditions.append("r.vehicle = ?")
        params.append(vehicle)
    if content:
        conditions.append("r.content = ?")
        params.append(content)
    if workstation:
        conditions.append("r.workstation = ?")
        params.append(workstation)
    if task_type:
        conditions.append("r.task_type = ?")
        params.append(task_type)
    if class_id != "":
        conditions.append("r.class_id = ?")
        params.append(int(class_id))
    if start_date:
        conditions.append("r.created_at >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("r.created_at <= ?")
        params.append(end_date + " 23:59:59")
    if search_text:
        conditions.append(
            "(r.image_path LIKE ? OR r.label_text LIKE ? OR r.remark LIKE ?)"
        )
        like = f"%{search_text}%"
        params.extend([like, like, like])

    where = " AND ".join(conditions)
    total = db.fetch_one(f"SELECT COUNT(*) AS cnt FROM detection_records r WHERE {where}", tuple(params))
    total_cnt = total["cnt"] if total else 0

    sql = f"""SELECT r.*, u.username AS operator_name, u.display_name AS operator_display
               FROM detection_records r
               LEFT JOIN users u ON r.operator_id = u.id
              WHERE {where}
              ORDER BY r.created_at DESC
              LIMIT ? OFFSET ?"""
    params.extend([limit, offset])
    rows = db.fetch_all(sql, tuple(params))

    return json.dumps({
        "total": total_cnt,
        "limit": limit,
        "offset": offset,
        "count": len(rows),
        "records": rows,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def get_record(record_id: int) -> str:
    """
    按 ID 查询单条检测记录详情。

    Args:
        record_id: 记录 ID
    """
    row = db.fetch_one(
        """SELECT r.*, u.username AS operator_name, u.display_name AS operator_display
            FROM detection_records r
            LEFT JOIN users u ON r.operator_id = u.id
           WHERE r.id = ?""",
        (record_id,),
    )
    if not row:
        return json.dumps({"error": f"记录 {record_id} 不存在"}, ensure_ascii=False)
    return json.dumps(row, ensure_ascii=False, indent=2)


@mcp.tool()
def create_record(
    vehicle: str,
    content: str,
    class_id: int,
    confidence: float,
    task_type: str = "",
    image_path: str = "",
    workstation: str = "",
    class_name: str = "",
    label_text: str = "",
    inference_time_ms: float = 0,
    batch_number: str = "",
    operator_id: int = 1,
    remark: str = "",
) -> str:
    """
    新增一条检测记录。

    Args:
        vehicle: 车型 (必填，如 F520M)
        content: 加工内容 (必填，如 前靠背面套)
        class_id: 检测结果 (必填，0=不合格, 1=合格)
        confidence: 置信度 (必填，0.0~1.0)
        task_type: 任务类型 (双针装饰线/单针偏移/孔径分析/分类检测，默认"分类检测")
        image_path: 检测图片路径
        workstation: 工位名称
        class_name: 类别名称
        label_text: 标签文本
        inference_time_ms: 推理耗时(毫秒)
        batch_number: 批次号 (留空则自动取当天日期)
        operator_id: 操作员 ID (默认 1)
        remark: 备注
    """
    if not batch_number:
        batch_number = date.today().isoformat()
    if not task_type:
        task_type = "未分类"

    cursor = db.execute(
        """INSERT INTO detection_records
           (vehicle, content, workstation, image_path, class_id, class_name, label_text,
            confidence, inference_time_ms, batch_number, operator_id, remark, task_type)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (vehicle, content, workstation, image_path, class_id, class_name, label_text,
         confidence, inference_time_ms, batch_number, operator_id, remark, task_type),
    )
    db.commit()
    new_id = cursor.lastrowid

    return json.dumps({
        "success": True,
        "id": new_id,
        "task_type": task_type,
        "batch_number": batch_number,
        "message": f"[{task_type}] 记录 #{new_id} 创建成功",
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def update_record(
    record_id: int,
    vehicle: str = "",
    content: str = "",
    class_id: str = "",
    class_name: str = "",
    task_type: str = "",
    remark: str = "",
    reviewer: str = "admin",
) -> str:
    """
    修改检测记录。只更新传入的字段，未传入的保持不变。
    自动记录复核信息（复核人 + 复核时间）。

    Args:
        record_id: 记录 ID (必填)
        vehicle: 新车型
        content: 新加工内容
        class_id: 新检测结果 (0 或 1)
        class_name: 新类别名称
        task_type: 新任务类型
        remark: 新备注
        reviewer: 复核人名称 (默认 admin)
    """
    old = db.fetch_one("SELECT * FROM detection_records WHERE id = ?", (record_id,))
    if not old:
        return json.dumps({"error": f"记录 {record_id} 不存在"}, ensure_ascii=False)
    if old["is_deleted"]:
        return json.dumps({"error": "记录已删除，请先恢复"}, ensure_ascii=False)

    allowed = {
        "vehicle": vehicle, "content": content, "class_id": class_id,
        "class_name": class_name, "task_type": task_type, "remark": remark,
    }
    updates = []
    params = []
    diff = {}
    for key, val in allowed.items():
        if val != "":  # 空字符串表示不更新
            if key == "class_id":
                val = int(val)
            diff[key] = {"old": old[key], "new": val}
            updates.append(f"{key} = ?")
            params.append(val)

    if not updates:
        return json.dumps({"success": True, "message": "没有需要更新的字段"}, ensure_ascii=False)

    updates.append("reviewed_by = ?")
    params.append(reviewer)
    updates.append("reviewed_at = datetime('now', 'localtime')")
    params.append(record_id)

    db.execute(
        f"UPDATE detection_records SET {', '.join(updates)} WHERE id = ?",
        tuple(params),
    )
    db.commit()

    return json.dumps({
        "success": True,
        "record_id": record_id,
        "changes": diff,
        "reviewer": reviewer,
        "message": f"记录 #{record_id} 更新成功",
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def delete_record(record_id: int) -> str:
    """
    软删除检测记录（数据不丢失，可恢复）。

    Args:
        record_id: 记录 ID
    """
    old = db.fetch_one("SELECT id, is_deleted, image_path, batch_number FROM detection_records WHERE id = ?", (record_id,))
    if not old:
        return json.dumps({"error": f"记录 {record_id} 不存在"}, ensure_ascii=False)
    if old["is_deleted"]:
        return json.dumps({"error": "记录已经处于删除状态"}, ensure_ascii=False)

    db.execute("UPDATE detection_records SET is_deleted = 1 WHERE id = ?", (record_id,))
    db.commit()

    return json.dumps({
        "success": True,
        "record_id": record_id,
        "image_path": old["image_path"],
        "batch_number": old["batch_number"],
        "message": f"记录 #{record_id} 已软删除（可恢复）",
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def restore_record(record_id: int) -> str:
    """
    恢复已软删除的检测记录。

    Args:
        record_id: 记录 ID
    """
    old = db.fetch_one("SELECT id, is_deleted FROM detection_records WHERE id = ?", (record_id,))
    if not old:
        return json.dumps({"error": f"记录 {record_id} 不存在"}, ensure_ascii=False)
    if not old["is_deleted"]:
        return json.dumps({"error": "记录未被删除，无需恢复"}, ensure_ascii=False)

    db.execute("UPDATE detection_records SET is_deleted = 0 WHERE id = ?", (record_id,))
    db.commit()

    return json.dumps({
        "success": True,
        "record_id": record_id,
        "message": f"记录 #{record_id} 已恢复",
    }, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════
# MCP 工具: 统计分析
# ═══════════════════════════════════════════════════════════════

@mcp.tool()
def get_stats(start_date: str = "", end_date: str = "") -> str:
    """
    获取 KPI 统计概览：汇总所有回归检测表的 OK/NG，按任务类型拆分。

    数据来源：stitch_inspection + single_stitch_inspection + hole_inspection
    每张表自带 verdict 字段（OK/NG），无需查 detection_records。

    Args:
        start_date: 起始日期 (YYYY-MM-DD)
        end_date: 截止日期 (YYYY-MM-DD)
    """
    date_filter = ""
    date_params = []
    if start_date:
        date_filter = " AND created_at >= ?"
        date_params.append(start_date)
    if end_date:
        date_filter += " AND created_at <= ?"
        date_params.append(end_date + " 23:59:59")

    task_breakdown = []
    grand_total = grand_ok = grand_ng = 0

    for task_name, table in [
        ("双针装饰线", "stitch_inspection"),
        ("单针偏移", "single_stitch_inspection"),
        ("孔径分析", "hole_inspection"),
    ]:
        row = db.fetch_one(
            f"""SELECT COUNT(*) AS total,
                SUM(CASE WHEN verdict = 'OK' THEN 1 ELSE 0 END) AS ok,
                SUM(CASE WHEN verdict = 'NG' THEN 1 ELSE 0 END) AS ng
            FROM {table} WHERE 1=1{date_filter}""",
            tuple(date_params),
        )
        total = row["total"] or 0
        ok = row["ok"] or 0
        ng = row["ng"] or 0
        grand_total += total
        grand_ok += ok
        grand_ng += ng
        task_breakdown.append({
            "task_type": task_name,
            "total": total,
            "pass": ok,
            "fail": ng,
            "pass_rate_pct": round(ok / total * 100, 1) if total > 0 else 0,
        })

    pass_rate = round(grand_ok / grand_total * 100, 1) if grand_total > 0 else 0

    return json.dumps({
        "total": grand_total,
        "pass": grand_ok,
        "fail": grand_ng,
        "pass_rate_pct": pass_rate,
        "date_range": f"{start_date or '不限'} ~ {end_date or '不限'}",
        "by_task_type": task_breakdown,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def get_daily_trend(start_date: str = "", end_date: str = "") -> str:
    """
    获取每日检测趋势：按批次号(日期)聚合三张回归表的 OK/NG。

    数据来源：stitch_inspection + single_stitch_inspection + hole_inspection
    与 get_stats 口径一致。

    Args:
        start_date: 起始日期 (YYYY-MM-DD)
        end_date: 截止日期 (YYYY-MM-DD)
    """
    conditions = ["1=1"]
    params = []
    if start_date:
        conditions.append("created_at >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("created_at <= ?")
        params.append(end_date + " 23:59:59")

    where = " AND ".join(conditions)

    # UNION ALL 三张回归表，外层过滤 + 聚合
    union_sql = f"""
        SELECT batch_number AS date,
               COUNT(*) AS total,
               SUM(CASE WHEN verdict = 'OK' THEN 1 ELSE 0 END) AS pass,
               SUM(CASE WHEN verdict = 'NG' THEN 1 ELSE 0 END) AS fail
        FROM (
            SELECT batch_number, verdict, created_at FROM stitch_inspection
            UNION ALL
            SELECT batch_number, verdict, created_at FROM single_stitch_inspection
            UNION ALL
            SELECT batch_number, verdict, created_at FROM hole_inspection
        ) AS all_inspections
        WHERE {where}
        GROUP BY batch_number ORDER BY batch_number ASC
    """
    rows = db.fetch_all(union_sql, tuple(params))

    # 补算合格率
    for r in rows:
        total = r["total"]
        r["pass_rate"] = round(r["pass"] / total * 100, 1) if total > 0 else 0

    # 趋势判断
    rates = [r["pass_rate"] for r in rows if r["pass_rate"] is not None]
    if len(rates) >= 3:
        if rates[-1] < rates[0] - 5:
            trend = "⚠️ 恶化"
        elif rates[-1] > rates[0] + 3:
            trend = "✅ 改善"
        else:
            trend = "→ 稳定"
    else:
        trend = "数据不足"

    return json.dumps({
        "days": len(rows),
        "trend": trend,
        "daily": rows,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def get_vehicle_stats(start_date: str = "", end_date: str = "") -> str:
    """
    多维度统计检测结果分布。

    按车型(来自 detection_records) + 工位(来自三张回归表)分别统计。

    Args:
        start_date: 起始日期 (YYYY-MM-DD)
        end_date: 截止日期 (YYYY-MM-DD)
    """
    conditions = ["is_deleted = 0"]
    cond_reg = ["1=1"]
    params, params_reg = [], []
    if start_date:
        conditions.append("created_at >= ?")
        cond_reg.append("created_at >= ?")
        params.append(start_date)
        params_reg.append(start_date)
    if end_date:
        conditions.append("created_at <= ?")
        cond_reg.append("created_at <= ?")
        params.append(end_date + " 23:59:59")
        params_reg.append(end_date + " 23:59:59")

    where = " AND ".join(conditions)
    where_reg = " AND ".join(cond_reg)

    # 车型统计（来自 detection_records）
    vehicle_rows = db.fetch_all(
        f"""SELECT vehicle, COUNT(*) AS total,
                SUM(CASE WHEN class_id = 1 THEN 1 ELSE 0 END) AS pass,
                SUM(CASE WHEN class_id = 0 THEN 1 ELSE 0 END) AS fail
            FROM detection_records WHERE {where}
            GROUP BY vehicle ORDER BY total DESC""",
        tuple(params),
    )

    # 工位统计（来自三张回归表 UNION ALL）
    ws_sql = f"""
        SELECT workstation, COUNT(*) AS total,
               SUM(CASE WHEN verdict = 'OK' THEN 1 ELSE 0 END) AS pass,
               SUM(CASE WHEN verdict = 'NG' THEN 1 ELSE 0 END) AS fail
        FROM (
            SELECT workstation, verdict, created_at FROM stitch_inspection
            UNION ALL
            SELECT workstation, verdict, created_at FROM single_stitch_inspection
            UNION ALL
            SELECT workstation, verdict, created_at FROM hole_inspection
        ) AS all_inspections
        WHERE {where_reg}
        GROUP BY workstation ORDER BY total DESC
    """
    ws_rows = db.fetch_all(ws_sql, tuple(params_reg))

    return json.dumps({
        "by_vehicle": vehicle_rows,
        "by_workstation": ws_rows,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def list_batches() -> str:
    """
    列出所有批次及摘要（从三张回归表 UNION ALL 聚合）。

    每批次包含：批次号、检测总数、OK/NG 数、合格率。
    """
    rows = db.fetch_all("""
        SELECT batch_number,
               COUNT(*) AS total,
               SUM(CASE WHEN verdict = 'OK' THEN 1 ELSE 0 END) AS pass,
               SUM(CASE WHEN verdict = 'NG' THEN 1 ELSE 0 END) AS fail,
               MIN(created_at) AS first_at,
               MAX(created_at) AS last_at
        FROM (
            SELECT batch_number, verdict, created_at FROM stitch_inspection
            UNION ALL
            SELECT batch_number, verdict, created_at FROM single_stitch_inspection
            UNION ALL
            SELECT batch_number, verdict, created_at FROM hole_inspection
        )
        GROUP BY batch_number
        ORDER BY batch_number DESC
    """)
    # 补算合格率
    for r in rows:
        total = r["total"]
        r["pass_rate"] = round(r["pass"] / total * 100, 1) if total > 0 else 0

    return json.dumps({
        "total_batches": len(rows),
        "batches": rows,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def list_vehicles() -> str:
    """
    列出所有出现过的车型、加工内容、工位、任务类型（用于填充筛选下拉框）。

    车型/内容/任务类型 来自 detection_records，
    工位 来自 detection_records + 三张回归表 UNION。
    """
    vehicles = db.fetch_all(
        "SELECT DISTINCT vehicle FROM detection_records WHERE is_deleted = 0 ORDER BY vehicle DESC"
    )
    contents = db.fetch_all(
        "SELECT DISTINCT content FROM detection_records WHERE is_deleted = 0 ORDER BY content DESC"
    )
    task_types = db.fetch_all(
        "SELECT DISTINCT task_type FROM detection_records WHERE is_deleted = 0 AND task_type != '' ORDER BY task_type DESC"
    )
    dr_workstations = db.fetch_all(
        "SELECT DISTINCT workstation FROM detection_records WHERE is_deleted = 0 AND workstation != '' ORDER BY workstation DESC"
    )
    # 回归表中的工位
    reg_ws = db.fetch_all(
        """SELECT DISTINCT workstation FROM (
            SELECT workstation FROM stitch_inspection WHERE workstation != ''
            UNION
            SELECT workstation FROM single_stitch_inspection WHERE workstation != ''
            UNION
            SELECT workstation FROM hole_inspection WHERE workstation != ''
        ) ORDER BY workstation DESC"""
    )

    # 合并去重
    all_ws = set()
    for r in dr_workstations + reg_ws:
        all_ws.add(list(r.values())[0])

    return json.dumps({
        "vehicles": [list(r.values())[0] for r in vehicles],
        "contents": [list(r.values())[0] for r in contents],
        "task_types": [list(r.values())[0] for r in task_types],
        "workstations": sorted(all_ws, reverse=True),
    }, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════
# MCP 工具: 双针装饰线专用
# ═══════════════════════════════════════════════════════════════

@mcp.tool()
def query_standards(vehicle: str = "通用") -> str:
    """查询双针装饰线质量标准。指定车型返回对应标准。

    Args:
        vehicle: 车型 (如 F520M, X5M, 默认 通用)
    """
    std = _get_task_standard(vehicle, "双针装饰线")
    sv = std.get("standard_value", STANDARD_D_MM)
    tol = std.get("tolerance", TOLERANCE_MM)
    mild = std.get("severity_mild") or tol
    mod = std.get("severity_moderate") or 1.5
    sev = std.get("severity_severe") or 3.0
    red = std.get("redline") or 1.0

    return json.dumps({
        "vehicle": vehicle,
        "task_type": "双针装饰线",
        "spec": {
            "standard_distance": f"{sv} mm",
            "tolerance": f"±{tol} mm",
        },
        "severity_grading": [
            {"level": "合格", "condition": f"偏差 ≤ {tol}mm", "action": "正常放行"},
            {"level": "轻微", "condition": f"偏差 {tol}~{mild}mm", "action": "跟踪观察"},
            {"level": "中度", "condition": f"偏差 {mild}~{mod}mm", "action": "当班必须调整"},
            {"level": "严重", "condition": f"偏差 >{mod}mm", "action": "建议立即停机"},
        ],
        "safety_redlines": [
            f"双针线距 <{red}mm → 立即停机",
            "同一工位连续 3 批 NG率>20% → 停产排查",
        ],
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def analyze_stitch(d1_mean: float, d2_mean: float, workstation: str = "",
                   angle_deg: float = 0, vehicle: str = "通用") -> str:
    """对单个双针检测样本进行偏移分析。支持按车型使用对应标准。

    Args:
        d1_mean: 左侧装饰线到贴合缝的平均距离 (mm)
        d2_mean: 右侧装饰线到贴合缝的平均距离 (mm)
        workstation: 工位名称
        angle_deg: 缝线角度
        vehicle: 车型 (默认 通用)
    """
    std = _get_task_standard(vehicle, "双针装饰线")
    sv = std.get("standard_value", STANDARD_D_MM)
    tol = std.get("tolerance", TOLERANCE_MM)
    mod = std.get("severity_moderate") or 1.5
    sev = std.get("severity_severe") or 3.0
    red = std.get("redline") or 1.0

    lo, hi = sv - tol, sv + tol
    d1_ok = lo <= d1_mean <= hi
    d2_ok = lo <= d2_mean <= hi
    verdict = "OK" if (d1_ok and d2_ok) else "NG"

    max_dev = max(abs(d1_mean - sv), abs(d2_mean - sv))

    if verdict == "OK":
        severity = "合格"
    elif max_dev > sev:
        severity = "严重"
    elif max_dev > mod:
        severity = "中度"
    else:
        severity = "轻微"

    defect_type = _classify_defect(d1_mean, d2_mean)
    # 用本地标准重算分类
    lo2, hi2 = sv - tol, sv + tol
    d1_o, d2_o = lo2 <= d1_mean <= hi2, lo2 <= d2_mean <= hi2
    if d1_o and d2_o:
        defect_type = "正常"
    elif not d1_o and not d2_o:
        defect_type = "双侧同向偏移" if (d1_mean > hi2) == (d2_mean > hi2) else "双侧异向偏移"
    elif not d1_o:
        defect_type = "d1偏大(单侧偏外)" if d1_mean > hi2 else "d1偏小(单侧偏内)"
    else:
        defect_type = "d2偏大(单侧偏外)" if d2_mean > hi2 else "d2偏小(单侧偏内)"

    info = DEFECT_CAUSES.get(defect_type, DEFECT_CAUSES["间歇性偏移"])

    redlines = []
    if min(d1_mean, d2_mean) < red:
        redlines.append(f"🔴 双针线距 <{red}mm → 建议立即停机！")
    if max_dev > sev * 2:
        redlines.append("🔴 偏移量严重超标 → 检查设备是否故障")

    location = f"【{workstation}】" if workstation else ""

    return json.dumps({
        "input": {"d1_mean_mm": d1_mean, "d2_mean_mm": d2_mean,
                  "workstation": workstation, "angle_deg": angle_deg, "vehicle": vehicle},
        "verdict": verdict, "severity": severity,
        "max_deviation_mm": round(max_dev, 3),
        "defect_type": defect_type,
        "root_causes": info["causes"],
        "suggested_fixes": info["fixes"],
        "redlines": redlines,
        "summary": f"{location}判定: {verdict} | 严重度: {severity} | "
                   f"类型: {defect_type} | 最大偏差: {max_dev:.2f}mm",
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def save_stitch_record(
    image_id: str,
    d1_mean_mm: float,
    d2_mean_mm: float,
    workstation: str = "",
    d1_std_mm: float = 0,
    d1_min_mm: float = 0,
    d1_max_mm: float = 0,
    d1_bad_points: int = 0,
    d2_std_mm: float = 0,
    d2_min_mm: float = 0,
    d2_max_mm: float = 0,
    d2_bad_points: int = 0,
    angle_deg: float = 0,
    batch_number: str = "",
) -> str:
    """
    将双针检测结果保存到 stitch_inspection 表。

    自动计算 verdict/severity/defect_type/causes/fixes。

    Args:
        image_id: 图片标识 (必填)
        d1_mean_mm: d1 平均距离 mm (必填)
        d2_mean_mm: d2 平均距离 mm (必填)
        workstation: 工位名称
        d1_std_mm: d1 标准差
        d1_min_mm: d1 最小值
        d1_max_mm: d1 最大值
        d1_bad_points: d1 超标采样点数
        d2_std_mm: d2 标准差
        d2_min_mm: d2 最小值
        d2_max_mm: d2 最大值
        d2_bad_points: d2 超标采样点数
        angle_deg: 缝线角度
        batch_number: 批次号 (留空自动取当天日期)
    """
    if not batch_number:
        batch_number = date.today().isoformat()

    lo, hi = STANDARD_D_MM - TOLERANCE_MM, STANDARD_D_MM + TOLERANCE_MM
    d1_ok = lo <= d1_mean_mm <= hi
    d2_ok = lo <= d2_mean_mm <= hi
    verdict = "OK" if (d1_ok and d2_ok) else "NG"
    max_dev = max(abs(d1_mean_mm - STANDARD_D_MM), abs(d2_mean_mm - STANDARD_D_MM))

    if verdict == "OK":
        severity = "合格"
    elif max_dev > 3.0:
        severity = "严重"
    elif max_dev > 1.5:
        severity = "中度"
    else:
        severity = "轻微"

    defect_type = _classify_defect(d1_mean_mm, d2_mean_mm)
    info = DEFECT_CAUSES.get(defect_type, DEFECT_CAUSES["间歇性偏移"])

    db.execute(
        """INSERT INTO stitch_inspection
           (image_id, batch_number, workstation, verdict, severity, defect_type,
            max_deviation_mm, d1_mean_mm, d1_std_mm, d1_min_mm, d1_max_mm,
            d1_bad_points, d2_mean_mm, d2_std_mm, d2_min_mm, d2_max_mm,
            d2_bad_points, angle_deg, causes, fixes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (image_id, batch_number, workstation, verdict, severity, defect_type,
         round(max_dev, 3), round(d1_mean_mm, 3), round(d1_std_mm, 3),
         round(d1_min_mm, 3), round(d1_max_mm, 3), d1_bad_points,
         round(d2_mean_mm, 3), round(d2_std_mm, 3), round(d2_min_mm, 3),
         round(d2_max_mm, 3), d2_bad_points, round(angle_deg, 1),
         json.dumps(info["causes"], ensure_ascii=False),
         json.dumps(info["fixes"], ensure_ascii=False)),
    )
    db.commit()

    return json.dumps({
        "success": True,
        "image_id": image_id,
        "verdict": verdict,
        "severity": severity,
        "defect_type": defect_type,
        "batch_number": batch_number,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def query_stitch_records(
    batch_number: str = "",
    workstation: str = "",
    verdict: str = "",
    severity: str = "",
    limit: int = 50,
    offset: int = 0,
) -> str:
    """
    查询双针检测历史记录。支持按批次、工位、判定、严重度筛选。

    Args:
        batch_number: 批次号
        workstation: 工位名称
        verdict: OK 或 NG
        severity: 合格/轻微/中度/严重
        limit: 每页条数
        offset: 偏移量
    """
    conditions = ["1=1"]
    params = []
    if batch_number:
        conditions.append("batch_number = ?")
        params.append(batch_number)
    if workstation:
        conditions.append("workstation = ?")
        params.append(workstation)
    if verdict:
        conditions.append("verdict = ?")
        params.append(verdict)
    if severity:
        conditions.append("severity = ?")
        params.append(severity)

    where = " AND ".join(conditions)
    total = db.fetch_one(f"SELECT COUNT(*) AS cnt FROM stitch_inspection WHERE {where}", tuple(params))

    rows = db.fetch_all(
        f"SELECT * FROM stitch_inspection WHERE {where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
        tuple(params + [limit, offset]),
    )
    return json.dumps({
        "total": total["cnt"] if total else 0,
        "limit": limit,
        "offset": offset,
        "count": len(rows),
        "records": rows,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def get_stitch_stats(batch_number: str = "") -> str:
    """
    获取双针检测批次统计。

    按批次聚合：总数、OK数、NG数、严重度分布、工位分布、缺陷类型分布。

    Args:
        batch_number: 批次号，留空返回所有批次
    """
    if batch_number:
        rows = db.fetch_all(
            """SELECT verdict, severity, defect_type, workstation, COUNT(*) as cnt
               FROM stitch_inspection WHERE batch_number = ?
               GROUP BY verdict, severity, defect_type, workstation""",
            (batch_number,)
        )
        total = db.fetch_one(
            "SELECT COUNT(*) as cnt FROM stitch_inspection WHERE batch_number = ?",
            (batch_number,)
        )
    else:
        rows = db.fetch_all(
            """SELECT batch_number, verdict, severity, defect_type, workstation, COUNT(*) as cnt
               FROM stitch_inspection
               GROUP BY batch_number, verdict, severity, defect_type, workstation"""
        )
        total = db.fetch_one("SELECT COUNT(*) as cnt FROM stitch_inspection")

    # 聚合统计
    summary = {"total": total["cnt"] if total else 0, "ok": 0, "ng": 0,
               "severe": 0, "medium": 0, "mild": 0,
               "workstations": {}, "defect_types": {}}
    for r in rows:
        cnt = r["cnt"]
        if r.get("verdict") == "OK":
            summary["ok"] += cnt
        else:
            summary["ng"] += cnt
        sev = r.get("severity", "")
        if sev == "严重":
            summary["severe"] += cnt
        elif sev == "中度":
            summary["medium"] += cnt
        elif sev == "轻微":
            summary["mild"] += cnt
        ws = r.get("workstation", "未知")
        summary["workstations"][ws] = summary["workstations"].get(ws, 0) + cnt
        dt = r.get("defect_type", "未知")
        summary["defect_types"][dt] = summary["defect_types"].get(dt, 0) + cnt

    total_val = summary["total"]
    summary["ng_rate_pct"] = round(summary["ng"] / total_val * 100, 1) if total_val > 0 else 0

    return json.dumps({
        "batch_number": batch_number or "全部",
        "summary": summary,
        "raw_breakdown": rows,
    }, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════
# MCP 工具: 单针偏移
# ═══════════════════════════════════════════════════════════════

@mcp.tool()
def query_single_stitch_standards(vehicle: str = "通用") -> str:
    """查询单针装饰线质量标准。

    Args:
        vehicle: 车型 (默认 通用)
    """
    std = _get_task_standard(vehicle, "单针偏移")
    sv = std.get("standard_value", SINGLE_STITCH_STANDARD_D_MM)
    tol = std.get("tolerance", SINGLE_STITCH_TOLERANCE_MM)
    mod = std.get("severity_moderate") or 1.5
    sev = std.get("severity_severe") or 3.0

    return json.dumps({
        "vehicle": vehicle, "task_type": "单针偏移",
        "spec": {"standard_distance": f"{sv} mm", "tolerance": f"±{tol} mm"},
        "severity_grading": [
            {"level": "合格", "condition": f"偏差 ≤ {tol}mm", "action": "正常放行"},
            {"level": "轻微", "condition": f"偏差 {tol}~{mod}mm", "action": "跟踪观察"},
            {"level": "中度", "condition": f"偏差 {mod}~{sev}mm", "action": "当班必须调整"},
            {"level": "严重", "condition": f"偏差 >{sev}mm", "action": "建议立即停机"},
        ],
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def analyze_single_stitch(d_mean: float, workstation: str = "",
                          angle_deg: float = 0, vehicle: str = "通用") -> str:
    """对单个单针检测样本进行偏移分析。

    Args:
        d_mean: 装饰线到贴合缝的平均距离 (mm)
        workstation: 工位名称
        angle_deg: 缝线角度
        vehicle: 车型 (默认 通用)
    """
    std = _get_task_standard(vehicle, "单针偏移")
    sv = std.get("standard_value", SINGLE_STITCH_STANDARD_D_MM)
    tol = std.get("tolerance", SINGLE_STITCH_TOLERANCE_MM)
    mod = std.get("severity_moderate") or 1.5
    sev = std.get("severity_severe") or 3.0
    red = std.get("redline") or 1.0

    lo, hi = sv - tol, sv + tol
    ok = lo <= d_mean <= hi
    verdict = "OK" if ok else "NG"
    max_dev = abs(d_mean - sv)

    if verdict == "OK":
        severity = "合格"
    elif max_dev > sev:
        severity = "严重"
    elif max_dev > mod:
        severity = "中度"
    else:
        severity = "轻微"

    defect_type = _classify_single_stitch(d_mean)
    info = SINGLE_STITCH_DEFECT_CAUSES.get(defect_type, SINGLE_STITCH_DEFECT_CAUSES["间歇性偏移"])

    redlines = []
    if d_mean < red:
        redlines.append(f"🔴 装饰线距贴合缝 <{red}mm → 建议立即停机！")

    location = f"【{workstation}】" if workstation else ""
    return json.dumps({
        "input": {"d_mean_mm": d_mean, "workstation": workstation, "angle_deg": angle_deg, "vehicle": vehicle},
        "verdict": verdict, "severity": severity,
        "max_deviation_mm": round(max_dev, 3),
        "defect_type": defect_type,
        "root_causes": info["causes"], "suggested_fixes": info["fixes"],
        "redlines": redlines,
        "summary": f"{location}判定: {verdict} | 严重度: {severity} | 类型: {defect_type} | 偏差: {max_dev:.2f}mm",
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def save_single_stitch_record(
    image_id: str,
    d_mean_mm: float,
    workstation: str = "",
    d_std_mm: float = 0,
    d_min_mm: float = 0,
    d_max_mm: float = 0,
    bad_points: int = 0,
    angle_deg: float = 0,
    batch_number: str = "",
) -> str:
    """
    将单针检测结果保存到 single_stitch_inspection 表。

    自动计算 verdict/severity/defect_type/causes/fixes。

    Args:
        image_id: 图片标识 (必填)
        d_mean_mm: d 平均距离 mm (必填)
        workstation: 工位名称
        d_std_mm: d 标准差
        d_min_mm: d 最小值
        d_max_mm: d 最大值
        bad_points: 超标采样点数
        angle_deg: 缝线角度
        batch_number: 批次号 (留空自动取当天日期)
    """
    if not batch_number:
        batch_number = date.today().isoformat()

    std = SINGLE_STITCH_STANDARD_D_MM
    tol = SINGLE_STITCH_TOLERANCE_MM
    lo, hi = std - tol, std + tol
    ok = lo <= d_mean_mm <= hi
    verdict = "OK" if ok else "NG"
    max_dev = abs(d_mean_mm - std)

    if verdict == "OK":
        severity = "合格"
    elif max_dev > 3.0:
        severity = "严重"
    elif max_dev > 1.5:
        severity = "中度"
    else:
        severity = "轻微"

    defect_type = _classify_single_stitch(d_mean_mm)
    info = SINGLE_STITCH_DEFECT_CAUSES.get(defect_type,
                SINGLE_STITCH_DEFECT_CAUSES["间歇性偏移"])

    db.execute(
        """INSERT INTO single_stitch_inspection
           (image_id, batch_number, workstation, verdict, severity, defect_type,
            max_deviation_mm, d_mean_mm, d_std_mm, d_min_mm, d_max_mm,
            bad_points, angle_deg, causes, fixes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (image_id, batch_number, workstation, verdict, severity, defect_type,
         round(max_dev, 3), round(d_mean_mm, 3), round(d_std_mm, 3),
         round(d_min_mm, 3), round(d_max_mm, 3), bad_points,
         round(angle_deg, 1),
         json.dumps(info["causes"], ensure_ascii=False),
         json.dumps(info["fixes"], ensure_ascii=False)),
    )
    db.commit()

    return json.dumps({
        "success": True, "image_id": image_id,
        "verdict": verdict, "severity": severity,
        "defect_type": defect_type, "batch_number": batch_number,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def query_single_stitch_records(
    batch_number: str = "",
    workstation: str = "",
    verdict: str = "",
    severity: str = "",
    limit: int = 50,
    offset: int = 0,
) -> str:
    """
    查询单针检测历史记录。支持按批次、工位、判定、严重度筛选。

    Args:
        batch_number: 批次号
        workstation: 工位名称
        verdict: OK 或 NG
        severity: 合格/轻微/中度/严重
        limit: 每页条数
        offset: 偏移量
    """
    conditions = ["1=1"]
    params = []
    if batch_number:
        conditions.append("batch_number = ?")
        params.append(batch_number)
    if workstation:
        conditions.append("workstation = ?")
        params.append(workstation)
    if verdict:
        conditions.append("verdict = ?")
        params.append(verdict)
    if severity:
        conditions.append("severity = ?")
        params.append(severity)

    where = " AND ".join(conditions)
    total = db.fetch_one(f"SELECT COUNT(*) AS cnt FROM single_stitch_inspection WHERE {where}", tuple(params))
    rows = db.fetch_all(
        f"SELECT * FROM single_stitch_inspection WHERE {where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
        tuple(params + [limit, offset]),
    )
    return json.dumps({
        "total": total["cnt"] if total else 0,
        "limit": limit, "offset": offset, "count": len(rows),
        "records": rows,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def get_single_stitch_stats(batch_number: str = "") -> str:
    """
    获取单针检测批次统计。

    按批次聚合：总数、OK/NG数、严重度分布、工位分布、缺陷类型分布。

    Args:
        batch_number: 批次号，留空返回所有批次
    """
    if batch_number:
        rows = db.fetch_all(
            """SELECT verdict, severity, defect_type, workstation, COUNT(*) as cnt
               FROM single_stitch_inspection WHERE batch_number = ?
               GROUP BY verdict, severity, defect_type, workstation""",
            (batch_number,),
        )
        total = db.fetch_one(
            "SELECT COUNT(*) as cnt FROM single_stitch_inspection WHERE batch_number = ?",
            (batch_number,),
        )
    else:
        rows = db.fetch_all(
            """SELECT batch_number, verdict, severity, defect_type, workstation, COUNT(*) as cnt
               FROM single_stitch_inspection
               GROUP BY batch_number, verdict, severity, defect_type, workstation"""
        )
        total = db.fetch_one("SELECT COUNT(*) as cnt FROM single_stitch_inspection")

    summary = {"total": total["cnt"] if total else 0, "ok": 0, "ng": 0,
               "severe": 0, "medium": 0, "mild": 0,
               "workstations": {}, "defect_types": {}}
    for r in rows:
        cnt = r["cnt"]
        if r.get("verdict") == "OK":
            summary["ok"] += cnt
        else:
            summary["ng"] += cnt
        sev = r.get("severity", "")
        if sev == "严重":
            summary["severe"] += cnt
        elif sev == "中度":
            summary["medium"] += cnt
        elif sev == "轻微":
            summary["mild"] += cnt
        summary["workstations"][r.get("workstation", "未知")] = summary["workstations"].get(r.get("workstation", "未知"), 0) + cnt
        summary["defect_types"][r.get("defect_type", "未知")] = summary["defect_types"].get(r.get("defect_type", "未知"), 0) + cnt

    total_val = summary["total"]
    summary["ng_rate_pct"] = round(summary["ng"] / total_val * 100, 1) if total_val > 0 else 0

    return json.dumps({
        "batch_number": batch_number or "全部",
        "summary": summary,
        "raw_breakdown": rows,
    }, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════
# MCP 工具: 孔径分析
# ═══════════════════════════════════════════════════════════════

@mcp.tool()
def query_hole_standards(vehicle: str = "通用") -> str:
    """查询孔径质量标准。

    Args:
        vehicle: 车型 (默认 通用)
    """
    std = _get_task_standard(vehicle, "孔径分析")
    sv = std.get("standard_value", HOLE_STANDARD_D_MM)
    tol = std.get("tolerance", HOLE_TOLERANCE_MM)
    mod = std.get("severity_moderate") or 1.5
    sev = std.get("severity_severe") or 3.0
    oval_limit = std.get("ovality_limit", 0.3)

    return json.dumps({
        "vehicle": vehicle, "task_type": "孔径分析",
        "spec": {
            "standard_diameter": f"{sv} mm", "tolerance": f"±{tol} mm",
            "ovality_limit": f"椭圆度 ≤ {oval_limit}mm",
        },
        "severity_grading": [
            {"level": "合格", "condition": f"偏差 ≤ {tol}mm 且椭圆度 ≤{oval_limit}mm", "action": "正常放行"},
            {"level": "轻微", "condition": f"偏差 {tol}~{mod}mm", "action": "跟踪观察"},
            {"level": "中度", "condition": f"偏差 {mod}~{sev}mm", "action": "当班调整模具"},
            {"level": "严重", "condition": f"偏差 >{sev}mm", "action": "立即停机换模"},
        ],
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def analyze_hole(d_mean: float, d_std: float = 0, ovality_mm: float = 0,
                 workstation: str = "", position_x_mm: float = 0,
                 position_y_mm: float = 0, vehicle: str = "通用") -> str:
    """对单个孔径检测样本进行分析。

    Args:
        d_mean: 平均直径 (mm)
        d_std: 直径标准差
        ovality_mm: 椭圆度
        workstation: 工位名称
        position_x_mm: 孔位 X 坐标
        position_y_mm: 孔位 Y 坐标
        vehicle: 车型 (默认 通用)
    """
    std = _get_task_standard(vehicle, "孔径分析")
    sv = std.get("standard_value", HOLE_STANDARD_D_MM)
    tol = std.get("tolerance", HOLE_TOLERANCE_MM)
    oval_limit = std.get("ovality_limit", 0.3)
    mod = std.get("severity_moderate") or 1.5
    sev = std.get("severity_severe") or 3.0
    red = std.get("redline") or 5.0

    lo, hi = sv - tol, sv + tol
    d_mean_ok = lo <= d_mean <= hi
    ovality_ok = ovality_mm <= oval_limit
    verdict = "OK" if (d_mean_ok and ovality_ok) else "NG"
    max_dev = max(abs(d_mean - sv), ovality_mm * 2)

    if verdict == "OK":
        severity = "合格"
    elif max_dev > sev:
        severity = "严重"
    elif max_dev > mod:
        severity = "中度"
    else:
        severity = "轻微"

    defect_type = _classify_hole(d_mean, d_std, d_mean_ok, ovality_ok)
    info = HOLE_DEFECT_CAUSES.get(defect_type, {"causes": ["未知原因"], "fixes": ["请人工检查模具和设备"]})

    redlines = []
    if abs(d_mean - sv) > red:
        redlines.append(f"🔴 孔径偏差 >{red}mm → 立即停机换模！")
    if ovality_mm > 1.5:
        redlines.append("🔴 椭圆度 >1.5mm → 模具可能已损坏！")

    location = f"【{workstation}】" if workstation else ""
    return json.dumps({
        "input": {"d_mean_mm": d_mean, "d_std_mm": d_std, "ovality_mm": ovality_mm,
                  "workstation": workstation, "vehicle": vehicle},
        "verdict": verdict, "severity": severity, "max_deviation_mm": round(max_dev, 3),
        "defect_type": defect_type,
        "root_causes": info["causes"], "suggested_fixes": info["fixes"],
        "redlines": redlines,
        "summary": f"{location}判定: {verdict} | 严重度: {severity} | 类型: {defect_type} | 孔径: {d_mean:.2f}mm | 椭圆度: {ovality_mm:.3f}mm",
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def save_hole_record(
    image_id: str,
    d_mean_mm: float,
    d_std_mm: float = 0,
    d_min_mm: float = 0,
    d_max_mm: float = 0,
    ovality_mm: float = 0,
    position_x_mm: float = 0,
    position_y_mm: float = 0,
    workstation: str = "",
    batch_number: str = "",
) -> str:
    """
    将孔径检测结果保存到 hole_inspection 表。

    自动计算 verdict/severity/defect_type/causes/fixes。

    Args:
        image_id: 图片标识 (必填)
        d_mean_mm: 平均直径 mm (必填)
        d_std_mm: 直径标准差
        d_min_mm: 最小直径
        d_max_mm: 最大直径
        ovality_mm: 椭圆度
        position_x_mm: 孔位 X 坐标
        position_y_mm: 孔位 Y 坐标
        workstation: 工位名称
        batch_number: 批次号
    """
    if not batch_number:
        batch_number = date.today().isoformat()

    std = HOLE_STANDARD_D_MM
    tol = HOLE_TOLERANCE_MM
    lo, hi = std - tol, std + tol
    d_mean_ok = lo <= d_mean_mm <= hi
    ovality_ok = ovality_mm <= 0.3
    verdict = "OK" if (d_mean_ok and ovality_ok) else "NG"

    max_dev = max(abs(d_mean_mm - std), ovality_mm * 2)
    if verdict == "OK":
        severity = "合格"
    elif max_dev > 3.0:
        severity = "严重"
    elif max_dev > 1.5:
        severity = "中度"
    else:
        severity = "轻微"

    defect_type = _classify_hole(d_mean_mm, d_std_mm, d_mean_ok, ovality_ok)
    info = HOLE_DEFECT_CAUSES.get(defect_type, {
        "causes": ["未知原因"], "fixes": ["请人工检查"],
    })

    db.execute(
        """INSERT INTO hole_inspection
           (image_id, batch_number, workstation, verdict, severity, defect_type,
            max_deviation_mm, d_mean_mm, d_std_mm, d_min_mm, d_max_mm,
            ovality_mm, position_x_mm, position_y_mm, causes, fixes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (image_id, batch_number, workstation, verdict, severity, defect_type,
         round(max_dev, 3), round(d_mean_mm, 3), round(d_std_mm, 3),
         round(d_min_mm, 3), round(d_max_mm, 3), round(ovality_mm, 3),
         round(position_x_mm, 2), round(position_y_mm, 2),
         json.dumps(info["causes"], ensure_ascii=False),
         json.dumps(info["fixes"], ensure_ascii=False)),
    )
    db.commit()

    return json.dumps({
        "success": True, "image_id": image_id,
        "verdict": verdict, "severity": severity,
        "defect_type": defect_type, "batch_number": batch_number,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def query_hole_records(
    batch_number: str = "",
    workstation: str = "",
    verdict: str = "",
    severity: str = "",
    limit: int = 50,
    offset: int = 0,
) -> str:
    """
    查询孔径检测历史记录。支持按批次、工位、判定、严重度筛选。

    Args:
        batch_number: 批次号
        workstation: 工位名称
        verdict: OK 或 NG
        severity: 合格/轻微/中度/严重
        limit: 每页条数
        offset: 偏移量
    """
    conditions = ["1=1"]
    params = []
    if batch_number:
        conditions.append("batch_number = ?")
        params.append(batch_number)
    if workstation:
        conditions.append("workstation = ?")
        params.append(workstation)
    if verdict:
        conditions.append("verdict = ?")
        params.append(verdict)
    if severity:
        conditions.append("severity = ?")
        params.append(severity)

    where = " AND ".join(conditions)
    total = db.fetch_one(f"SELECT COUNT(*) AS cnt FROM hole_inspection WHERE {where}", tuple(params))
    rows = db.fetch_all(
        f"SELECT * FROM hole_inspection WHERE {where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
        tuple(params + [limit, offset]),
    )
    return json.dumps({
        "total": total["cnt"] if total else 0,
        "limit": limit, "offset": offset, "count": len(rows),
        "records": rows,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def get_hole_stats(batch_number: str = "") -> str:
    """
    获取孔径检测批次统计。

    按批次聚合：总数、OK/NG数、严重度分布、工位分布、缺陷类型分布。

    Args:
        batch_number: 批次号，留空返回所有批次
    """
    if batch_number:
        rows = db.fetch_all(
            """SELECT verdict, severity, defect_type, workstation, COUNT(*) as cnt
               FROM hole_inspection WHERE batch_number = ?
               GROUP BY verdict, severity, defect_type, workstation""",
            (batch_number,),
        )
        total = db.fetch_one(
            "SELECT COUNT(*) as cnt FROM hole_inspection WHERE batch_number = ?",
            (batch_number,),
        )
    else:
        rows = db.fetch_all(
            """SELECT batch_number, verdict, severity, defect_type, workstation, COUNT(*) as cnt
               FROM hole_inspection
               GROUP BY batch_number, verdict, severity, defect_type, workstation"""
        )
        total = db.fetch_one("SELECT COUNT(*) as cnt FROM hole_inspection")

    summary = {"total": total["cnt"] if total else 0, "ok": 0, "ng": 0,
               "severe": 0, "medium": 0, "mild": 0,
               "workstations": {}, "defect_types": {}}
    for r in rows:
        cnt = r["cnt"]
        if r.get("verdict") == "OK":
            summary["ok"] += cnt
        else:
            summary["ng"] += cnt
        sev = r.get("severity", "")
        if sev == "严重":
            summary["severe"] += cnt
        elif sev == "中度":
            summary["medium"] += cnt
        elif sev == "轻微":
            summary["mild"] += cnt
        summary["workstations"][r.get("workstation", "未知")] = summary["workstations"].get(r.get("workstation", "未知"), 0) + cnt
        summary["defect_types"][r.get("defect_type", "未知")] = summary["defect_types"].get(r.get("defect_type", "未知"), 0) + cnt

    total_val = summary["total"]
    summary["ng_rate_pct"] = round(summary["ng"] / total_val * 100, 1) if total_val > 0 else 0

    return json.dumps({
        "batch_number": batch_number or "全部",
        "summary": summary,
        "raw_breakdown": rows,
    }, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════
# MCP 工具: 知识库管理
# ═══════════════════════════════════════════════════════════════

@mcp.tool()
def list_knowledge() -> str:
    """列出所有知识库文件（车型标准）。返回文件名、车型、包含的任务类型。"""
    files = _list_knowledge_files()
    return json.dumps({
        "count": len(files),
        "files": files,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def get_knowledge(vehicle: str = "通用") -> str:
    """获取指定车型的完整知识库标准。

    Args:
        vehicle: 车型名称 (如 F520M, X5M, 通用)
    """
    kb = _load_knowledge(vehicle)
    return json.dumps(kb, ensure_ascii=False, indent=2)


@mcp.tool()
def save_knowledge(vehicle: str, data_json: str) -> str:
    """保存车型知识库标准（新增或覆盖）。data_json 为完整知识库 JSON 字符串。

    Args:
        vehicle: 车型名称 (必填)
        data_json: JSON 字符串，格式见 通用.json
    """
    try:
        data = json.loads(data_json)
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"JSON 解析失败: {str(e)}"}, ensure_ascii=False)
    data["vehicle"] = vehicle
    _save_knowledge_file(vehicle, data)
    return json.dumps({"success": True, "vehicle": vehicle, "message": f"知识库 [{vehicle}] 已保存"}, ensure_ascii=False)


@mcp.tool()
def delete_knowledge(vehicle: str) -> str:
    """删除指定车型的知识库文件。

    Args:
        vehicle: 车型名称
    """
    if vehicle == "通用":
        return json.dumps({"error": "不能删除通用标准"}, ensure_ascii=False)
    ok = _delete_knowledge_file(vehicle)
    if ok:
        return json.dumps({"success": True, "message": f"知识库 [{vehicle}] 已删除"}, ensure_ascii=False)
    return json.dumps({"error": f"知识库 [{vehicle}] 不存在"}, ensure_ascii=False)


@mcp.tool()
def import_knowledge(file_content: str, file_name: str = "") -> str:
    """从 CSV/JSON 内容导入知识库。自动识别格式。

    Args:
        file_content: 文件完整内容 (CSV 或 JSON 文本)
        file_name: 文件名（用于识别格式和车型名）
    """
    import csv as csv_module
    import io

    # 尝试 JSON
    try:
        data = json.loads(file_content)
        vehicle = data.get("vehicle", file_name.replace(".json", ""))
        data["vehicle"] = vehicle
        _save_knowledge_file(vehicle, data)
        return json.dumps({"success": True, "vehicle": vehicle, "format": "json", "message": f"已导入 [{vehicle}]"}, ensure_ascii=False)
    except json.JSONDecodeError:
        pass

    # 尝试 CSV: vehicle,task_type,standard_value,tolerance,severity_mild,severity_moderate,severity_severe,redline
    try:
        reader = csv_module.DictReader(io.StringIO(file_content))
        rows = list(reader)
        if not rows:
            return json.dumps({"error": "CSV 为空"}, ensure_ascii=False)

        # 按 vehicle 分组
        vehicles = {}
        for row in rows:
            v = row.get("vehicle", file_name.replace(".csv", ""))
            if v not in vehicles:
                vehicles[v] = {"vehicle": v, "description": "", "standards": {}}
            task = row.get("task_type", "")
            if task:
                vehicles[v]["standards"][task] = {
                    "standard_value": float(row.get("standard_value", 0)),
                    "tolerance": float(row.get("tolerance", 1.0)),
                    "unit": "mm",
                    "severity_mild": float(row.get("severity_mild", 0)) or None,
                    "severity_moderate": float(row.get("severity_moderate", 0)) or None,
                    "severity_severe": float(row.get("severity_severe", 0)) or None,
                    "redline": float(row.get("redline", 0)) or None,
                }

        imported = []
        for v, data in vehicles.items():
            _save_knowledge_file(v, data)
            imported.append(v)

        return json.dumps({"success": True, "vehicles": imported, "format": "csv", "message": f"已导入 {len(imported)} 个车型"}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"导入失败: {str(e)}"}, ensure_ascii=False)


@mcp.tool()
def search_knowledge(query: str, top_k: int = 5, vehicle: str = "") -> str:
    """语义搜索知识库，查找与查询相关的质量标准、工艺参数、BOM规格、操作规程等。

    Args:
        query: 搜索查询文本，支持自然语言
        top_k: 返回最相关的条数，默认5，最大20
        vehicle: 限定车型，留空则搜索全部
    """
    top_k = min(max(1, int(top_k)), 20)
    try:
        # RAGService 的初始化依赖 embedding API key
        from services.rag_service import RAGService
    except ImportError:
        return json.dumps({"error": "RAG 服务未安装，请确保已安装 chromadb"}, ensure_ascii=False)

    # 从 config 加载 key
    config_path = os.path.join(PROJECT_ROOT, "config", "api_key.json")
    embed_key = ""
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        embed_key = cfg.get("embedding_api_key", "")
    except Exception:
        pass

    if not embed_key:
        return json.dumps({"error": "未配置 Embedding API Key"}, ensure_ascii=False)

    chroma_path = os.path.join(PROJECT_ROOT, "data", "chroma_db")
    rag = RAGService(persist_dir=chroma_path, api_key=embed_key)

    if not rag.is_ready():
        return json.dumps({"error": "RAG 服务未就绪"}, ensure_ascii=False)

    results = rag.search(query, top_k=top_k, filter_vehicle=vehicle)

    if not results:
        return json.dumps({"results": [], "message": "未找到相关知识"}, ensure_ascii=False)

    formatted = []
    for r in results:
        formatted.append({
            "content": r["content"],
            "source": r["metadata"].get("source", "unknown"),
            "vehicle": r["metadata"].get("vehicle", ""),
            "task_type": r["metadata"].get("task_type", ""),
            "format": r["metadata"].get("format", ""),
            "relevance": round(r["score"], 4),
        })

    return json.dumps({
        "query": query,
        "results": formatted,
        "count": len(formatted),
    }, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════
# 启动入口
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print(f"""
  ╔══════════════════════════════════════════╗
  ║  Autodetect MCP Server — 多任务质检     ║
  ╠══════════════════════════════════════════╣
  ║  数据库: {DB_PATH}
  ║  MCP URL:  http://0.0.0.0:{args.port}/mcp     ║
  ║  ── 通用 CRUD (11) ─────────────────── ║
  ║  query/get/create/update/delete/restore ║
  ║  stats/trend/vehicle/batches/vehicles   ║
  ║  ── 双针 (5)+ 单针 (5)+ 孔径 (5) ──── ║
  ║  save / query / analyze / stats / stds  ║
  ╚══════════════════════════════════════════╝
""")
    mcp.run(transport="streamable-http")
