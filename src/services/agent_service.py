"""本地多Agent引擎 — MCP Server 对接 + LLM 推理，脱离 Nexent 独立运行"""

import json
import os
import requests
import logging
from datetime import date, datetime

from openai import OpenAI

from database.db_manager import DatabaseManager

log = logging.getLogger("agent_service")


# ═══════════════════════════════════════════════════════════
# MCP 工具客户端 — 直接 HTTP 调用 MCP Server
# ═══════════════════════════════════════════════════════════

class MCPClient:
    """MCP Streamable HTTP 客户端 — 调用 autodetect-mcp 的 26 个工具"""

    def __init__(self, mcp_url: str = "http://localhost:5070/mcp"):
        self.mcp_url = mcp_url
        self._session_id = None

    def _ensure_session(self):
        """初始化 MCP Streamable HTTP 会话（失败自动重试）"""
        if self._session_id and self._session_id != "local":
            return
        try:
            resp = requests.post(
                self.mcp_url,
                json={
                    "jsonrpc": "2.0", "id": 0, "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "autodetect-agent", "version": "1.0"},
                    },
                },
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream",
                },
                timeout=10,
            )
            sid = resp.headers.get("mcp-session-id", "")
            if sid:
                self._session_id = sid
                return
        except Exception as exc:
            log.warning("MCP session initialization failed: %s", exc)
        # 标记为未连接，下次 call 时自动重试
        self._session_id = None

    def _parse_sse(self, text: str) -> dict:
        """解析 SSE (Server-Sent Events) 格式的响应体"""
        for line in text.split("\n"):
            if line.startswith("data: "):
                try:
                    return json.loads(line[6:])
                except (json.JSONDecodeError, TypeError) as exc:
                    log.debug("Ignoring invalid SSE data line: %s", exc)
        # fallback: try parsing as pure JSON
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError):
            return {"raw": text[:500]}

    def call(self, tool_name: str, arguments: dict) -> str:
        """通过 Streamable HTTP 调用 MCP 工具（自动管理 session）"""
        self._ensure_session()

        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self._session_id:
            headers["mcp-session-id"] = self._session_id

        try:
            resp = requests.post(
                self.mcp_url, json=payload, headers=headers, timeout=30,
            )
            data = self._parse_sse(resp.text)
            if "result" in data:
                return data["result"]["content"][0]["text"]
            if "error" in data:
                return json.dumps({"error": data["error"]}, ensure_ascii=False)
            return resp.text
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)


# ═══════════════════════════════════════════════════════════
# Agent 配置加载
# ═══════════════════════════════════════════════════════════

def load_agent_configs(agents_dir: str = None) -> dict:
    """加载 agents/ 目录下所有 Agent 配置"""
    if agents_dir is None:
        agents_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "agents",
        )
    configs = {}
    if not os.path.isdir(agents_dir):
        return configs
    for fname in sorted(os.listdir(agents_dir)):
        if fname.endswith(".json"):
            with open(os.path.join(agents_dir, fname), "r", encoding="utf-8") as f:
                cfg = json.load(f)
                configs[cfg["name"]] = cfg
    return configs


# ═══════════════════════════════════════════════════════════
# 工具 Schema（与 mcp_server.py 的 @mcp.tool() 定义严格对应）
# ═══════════════════════════════════════════════════════════

MCP_TOOL_SCHEMAS = {
    # ── 通用 CRUD（11 个）──
    "query_records": {
        "description": "多条件筛选查询检测记录。按任务类型/批次/车型/工位/结果/日期筛选，返回记录列表+总数。",
        "parameters": {
            "type": "object",
            "properties": {
                "task_type": {"type": "string", "description": "任务类型: 双针装饰线/单针偏移/孔径分析"},
                "batch_number": {"type": "string", "description": "批次号, 如 2026-07-08"},
                "vehicle": {"type": "string", "description": "车型"},
                "content": {"type": "string", "description": "加工内容"},
                "workstation": {"type": "string", "description": "工位名称"},
                "class_id": {"type": "string", "description": "0=不合格, 1=合格, 空=全部"},
                "start_date": {"type": "string", "description": "起始日期 YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "截止日期 YYYY-MM-DD"},
                "search_text": {"type": "string", "description": "关键词模糊搜索"},
                "limit": {"type": "integer", "description": "每页条数, 默认100"},
                "offset": {"type": "integer", "description": "偏移量, 默认0"},
            },
        },
    },
    "get_record": {
        "description": "按 ID 查询单条检测记录详情",
        "parameters": {"type": "object", "properties": {"record_id": {"type": "integer", "description": "记录ID"}}, "required": ["record_id"]},
    },
    "create_record": {
        "description": "新增检测记录。必填: vehicle, content, class_id(0=NG,1=OK), confidence。建议填 task_type。",
        "parameters": {
            "type": "object",
            "properties": {
                "vehicle": {"type": "string", "description": "车型, 必填"},
                "content": {"type": "string", "description": "加工内容, 必填"},
                "class_id": {"type": "integer", "description": "检测结果: 0=不合格, 1=合格, 必填"},
                "confidence": {"type": "number", "description": "置信度 0.0~1.0, 必填"},
                "task_type": {"type": "string", "description": "任务类型: 双针装饰线/单针偏移/孔径分析/分类检测"},
                "workstation": {"type": "string", "description": "工位名称"},
                "image_path": {"type": "string", "description": "图片路径"},
                "class_name": {"type": "string"}, "label_text": {"type": "string"},
                "inference_time_ms": {"type": "number"}, "batch_number": {"type": "string"},
                "operator_id": {"type": "integer"}, "remark": {"type": "string"},
            },
            "required": ["vehicle", "content", "class_id", "confidence"],
        },
    },
    "update_record": {
        "description": "修改检测记录，只更新传入字段，自动记录复核信息",
        "parameters": {
            "type": "object",
            "properties": {
                "record_id": {"type": "integer", "description": "记录ID, 必填"},
                "vehicle": {"type": "string"}, "content": {"type": "string"},
                "class_id": {"type": "string", "description": "0 或 1"},
                "class_name": {"type": "string"}, "task_type": {"type": "string"},
                "remark": {"type": "string"}, "reviewer": {"type": "string"},
            },
            "required": ["record_id"],
        },
    },
    "delete_record": {
        "description": "软删除检测记录（可恢复）",
        "parameters": {"type": "object", "properties": {"record_id": {"type": "integer"}}, "required": ["record_id"]},
    },
    "restore_record": {
        "description": "恢复已软删除的记录",
        "parameters": {"type": "object", "properties": {"record_id": {"type": "integer"}}, "required": ["record_id"]},
    },
    "get_stats": {
        "description": "KPI 统计概览：汇总 stitch/single_stitch/hole 三张回归表的 OK/NG，按任务类型拆分合格率",
        "parameters": {"type": "object", "properties": {"start_date": {"type": "string"}, "end_date": {"type": "string"}}},
    },
    "get_daily_trend": {
        "description": "每日检测趋势(按批次聚合三张回归表, 与 get_stats 同口径)，含趋势判断(改善/稳定/恶化)",
        "parameters": {"type": "object", "properties": {"start_date": {"type": "string"}, "end_date": {"type": "string"}}},
    },
    "get_vehicle_stats": {
        "description": "多维度统计: 按车型(来自 detection_records) + 按工位(来自三张回归表) 分别统计",
        "parameters": {"type": "object", "properties": {"start_date": {"type": "string"}, "end_date": {"type": "string"}}},
    },
    "list_batches": {
        "description": "列出所有批次摘要(从三张回归表聚合): 批次号、总数、OK/NG、合格率",
        "parameters": {"type": "object", "properties": {}},
    },
    "list_vehicles": {
        "description": "列出所有车型/加工内容/任务类型(来自 detection_records) 和工位(来自所有表去重)",
        "parameters": {"type": "object", "properties": {}},
    },
    # ── 双针装饰线（5 个）──
    "query_standards": {
        "description": "查询F520M双针装饰线行业质量标准: 标准距离、公差、严重度分级、工艺参数、安全红线",
        "parameters": {"type": "object", "properties": {}},
    },
    "analyze_stitch": {
        "description": "双针 d1/d2 偏移分析: 输入测量值+车型, 返回OK/NG判定、严重度、缺陷类型、根因、改善建议",
        "parameters": {
            "type": "object",
            "properties": {
                "d1_mean": {"type": "number", "description": "左侧距离 mm"},
                "d2_mean": {"type": "number", "description": "右侧距离 mm"},
                "workstation": {"type": "string", "description": "工位名称"},
                "angle_deg": {"type": "number", "description": "缝线角度"},
                "vehicle": {"type": "string", "description": "车型, 默认 通用"},
            },
            "required": ["d1_mean", "d2_mean"],
        },
    },
    "save_stitch_record": {
        "description": "保存双针检测结果到 stitch_inspection 表，自动计算 verdict/severity/defect_type",
        "parameters": {
            "type": "object",
            "properties": {
                "image_id": {"type": "string", "description": "图片标识, 必填"},
                "d1_mean_mm": {"type": "number", "description": "d1 平均距离 mm, 必填"},
                "d2_mean_mm": {"type": "number", "description": "d2 平均距离 mm, 必填"},
                "workstation": {"type": "string"}, "batch_number": {"type": "string"},
                "d1_std_mm": {"type": "number"}, "d1_min_mm": {"type": "number"},
                "d1_max_mm": {"type": "number"}, "d1_bad_points": {"type": "integer"},
                "d2_std_mm": {"type": "number"}, "d2_min_mm": {"type": "number"},
                "d2_max_mm": {"type": "number"}, "d2_bad_points": {"type": "integer"},
                "angle_deg": {"type": "number"},
            },
            "required": ["image_id", "d1_mean_mm", "d2_mean_mm"],
        },
    },
    "query_stitch_records": {
        "description": "查询双针检测历史记录，按批次/工位/判定/严重度筛选",
        "parameters": {
            "type": "object",
            "properties": {
                "batch_number": {"type": "string"}, "workstation": {"type": "string"},
                "verdict": {"type": "string", "description": "OK 或 NG"},
                "severity": {"type": "string", "description": "合格/轻微/中度/严重"},
                "limit": {"type": "integer"}, "offset": {"type": "integer"},
            },
        },
    },
    "get_stitch_stats": {
        "description": "双针批次统计: 总数/OK/NG/严重度分布/工位分布/缺陷类型分布",
        "parameters": {"type": "object", "properties": {"batch_number": {"type": "string"}}},
    },
    # ── 单针偏移（5 个）──
    "query_single_stitch_standards": {
        "description": "查询单针装饰线质量标准: 标准距离、公差、严重度分级、工艺参数",
        "parameters": {"type": "object", "properties": {}},
    },
    "analyze_single_stitch": {
        "description": "单针 d 偏移分析: 输入测量值, 返回OK/NG判定、严重度、缺陷类型(偏外/偏内)、根因、改善建议",
        "parameters": {
            "type": "object",
            "properties": {
                "d_mean": {"type": "number", "description": "装饰线到贴合缝的平均距离 mm"},
                "workstation": {"type": "string"}, "angle_deg": {"type": "number"},
            },
            "required": ["d_mean"],
        },
    },
    "save_single_stitch_record": {
        "description": "保存单针检测结果到 single_stitch_inspection 表",
        "parameters": {
            "type": "object",
            "properties": {
                "image_id": {"type": "string", "description": "图片标识, 必填"},
                "d_mean_mm": {"type": "number", "description": "d 平均距离 mm, 必填"},
                "workstation": {"type": "string"}, "batch_number": {"type": "string"},
                "d_std_mm": {"type": "number"}, "d_min_mm": {"type": "number"},
                "d_max_mm": {"type": "number"}, "bad_points": {"type": "integer"},
                "angle_deg": {"type": "number"},
            },
            "required": ["image_id", "d_mean_mm"],
        },
    },
    "query_single_stitch_records": {
        "description": "查询单针检测历史记录",
        "parameters": {
            "type": "object",
            "properties": {
                "batch_number": {"type": "string"}, "workstation": {"type": "string"},
                "verdict": {"type": "string"}, "severity": {"type": "string"},
                "limit": {"type": "integer"}, "offset": {"type": "integer"},
            },
        },
    },
    "get_single_stitch_stats": {
        "description": "单针批次统计: 总数/OK/NG/严重度分布/工位分布/缺陷类型分布",
        "parameters": {"type": "object", "properties": {"batch_number": {"type": "string"}}},
    },
    # ── 孔径分析（5 个）──
    "query_hole_standards": {
        "description": "查询孔径质量标准: 标准直径、公差、椭圆度限制、严重度分级、工艺参数",
        "parameters": {"type": "object", "properties": {}},
    },
    "analyze_hole": {
        "description": "孔径分析: 输入平均直径+椭圆度, 返回OK/NG判定、严重度、缺陷类型(偏大/偏小/椭圆度超标)、根因、改善建议",
        "parameters": {
            "type": "object",
            "properties": {
                "d_mean": {"type": "number", "description": "平均直径 mm"},
                "d_std": {"type": "number", "description": "直径标准差"},
                "ovality_mm": {"type": "number", "description": "椭圆度 mm (最大-最小直径)"},
                "workstation": {"type": "string"},
                "position_x_mm": {"type": "number"}, "position_y_mm": {"type": "number"},
            },
            "required": ["d_mean"],
        },
    },
    "save_hole_record": {
        "description": "保存孔径检测结果到 hole_inspection 表",
        "parameters": {
            "type": "object",
            "properties": {
                "image_id": {"type": "string", "description": "图片标识, 必填"},
                "d_mean_mm": {"type": "number", "description": "平均直径 mm, 必填"},
                "d_std_mm": {"type": "number"}, "d_min_mm": {"type": "number"},
                "d_max_mm": {"type": "number"}, "ovality_mm": {"type": "number"},
                "position_x_mm": {"type": "number"}, "position_y_mm": {"type": "number"},
                "workstation": {"type": "string"}, "batch_number": {"type": "string"},
            },
            "required": ["image_id", "d_mean_mm"],
        },
    },
    "query_hole_records": {
        "description": "查询孔径检测历史记录",
        "parameters": {
            "type": "object",
            "properties": {
                "batch_number": {"type": "string"}, "workstation": {"type": "string"},
                "verdict": {"type": "string"}, "severity": {"type": "string"},
                "limit": {"type": "integer"}, "offset": {"type": "integer"},
            },
        },
    },
    "get_hole_stats": {
        "description": "孔径批次统计: 总数/OK/NG/严重度分布/工位分布/缺陷类型分布",
        "parameters": {"type": "object", "properties": {"batch_number": {"type": "string"}}},
    },
    # ── 知识库管理 ──
    "search_knowledge": {
        "description": "语义搜索知识库，查找与查询相关的质量标准、工艺参数、BOM规格、操作规程等。输入自然语言查询，返回相关知识块。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索查询文本，支持自然语言"},
                "top_k": {"type": "integer", "description": "返回条数, 默认5, 最大20"},
                "vehicle": {"type": "string", "description": "限定车型, 留空则搜索全部"},
            },
            "required": ["query"],
        },
    },
    "list_knowledge": {
        "description": "列出所有知识库文件（车型标准），返回文件名、车型、任务类型列表",
        "parameters": {"type": "object", "properties": {}},
    },
    "get_knowledge": {
        "description": "获取指定车型的完整知识库标准",
        "parameters": {"type": "object", "properties": {"vehicle": {"type": "string", "description": "车型, 默认 通用"}}},
    },
    "save_knowledge": {
        "description": "保存车型知识库标准（新增或覆盖），data_json 为完整 JSON 字符串",
        "parameters": {
            "type": "object",
            "properties": {
                "vehicle": {"type": "string", "description": "车型, 必填"},
                "data_json": {"type": "string", "description": "JSON 字符串"},
            },
            "required": ["vehicle", "data_json"],
        },
    },
    "delete_knowledge": {
        "description": "删除指定车型的知识库（通用标准不可删）",
        "parameters": {"type": "object", "properties": {"vehicle": {"type": "string"}}, "required": ["vehicle"]},
    },
    "import_knowledge": {
        "description": "从 CSV/JSON 文本导入知识库",
        "parameters": {
            "type": "object",
            "properties": {
                "file_content": {"type": "string", "description": "文件完整文本内容"},
                "file_name": {"type": "string", "description": "文件名，用于识别格式"},
            },
            "required": ["file_content"],
        },
    },
}


# ═══════════════════════════════════════════════════════════
# 多 Agent 编排引擎
# ═══════════════════════════════════════════════════════════

class AgentOrchestrator:
    """本地多Agent编排器：总管 → 意图识别 → 路由到专家 | 直接执行"""

    MAX_TOOL_ROUNDS = 5

    def __init__(self, db: DatabaseManager, api_key: str = "", api_base: str = None,
                 rag_service=None):
        self.db = db
        self.mcp = MCPClient()
        self.agent_configs = load_agent_configs()
        self.api_key = api_key or os.environ.get("DEEPSEEK_API_KEY", "")
        self.api_base = api_base or "https://api.deepseek.com"
        self.embed_key = os.environ.get("EMBEDDING_API_KEY", "")
        self.rag_service = rag_service  # RAG 知识检索
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = OpenAI(api_key=self.api_key, base_url=self.api_base)
        return self._client

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def set_api_key(self, key: str):
        self.api_key = key
        self._client = None

    def set_embed_key(self, key: str):
        self.embed_key = key
        if self.rag_service is not None:
            self.rag_service.set_api_key(key)

    def set_rag_service(self, rag_service):
        """设置 RAG 知识检索服务"""
        self.rag_service = rag_service

    def get_agent_list(self) -> list:
        """返回所有已配置 Agent 的摘要"""
        return [
            {"name": c["name"], "display": c["display_name"],
             "role": c["role"], "tools": len(c["tools"])}
            for c in self.agent_configs.values()
        ]

    # ── 对话入口 ──────────────────────────────────────────

    def chat(self, user_message: str, agent_name: str = "quality_inspector",
             history: list = None) -> dict:
        """与指定 Agent 对话，返回 {"reply", "tool_calls", "error"}"""
        if not self.api_key:
            return {"reply": "", "tool_calls": [], "error": "请先配置 DeepSeek API Key"}

        cfg = self.agent_configs.get(agent_name)
        if not cfg:
            return {"reply": "", "tool_calls": [], "error": f"未找到 Agent: {agent_name}"}

        return self._run_agent(agent_name, cfg, user_message, history)

    def auto_route(self, user_message: str, history: list = None) -> dict:
        """
        自动路由对话 —— 始终走总管(拥有全部26工具)，总管自行决定调用哪些工具。

        返回 {"reply", "tool_calls", "error", "agent_used"}
        """
        if not self.api_key:
            return {"reply": "", "tool_calls": [], "error": "请先配置 DeepSeek API Key", "agent_used": None}

        cfg = self.agent_configs.get("quality_inspector")
        if not cfg:
            return {"reply": "", "tool_calls": [], "error": "未找到总管 Agent 配置", "agent_used": None}

        result = self._run_agent("quality_inspector", cfg, user_message, history)
        result["agent_used"] = "quality_inspector"
        return result

    def _run_agent(self, agent_name: str, cfg: dict,
                   user_message: str, history: list = None) -> dict:
        """
        运行指定 Agent 的对话循环（提取为内部方法，供 chat 和 auto_route 共用）。

        最多 MAX_TOOL_ROUNDS 轮工具调用，超出则返回已获取的信息。
        """
        tools = self._build_tools_for_agent(cfg)
        messages = [{"role": "system", "content": cfg["system_prompt"]}]

        # ── RAG 增强：注入相关知识库上下文 ──
        if self.rag_service and self.rag_service.is_ready():
            try:
                rag_context = self.rag_service.search_for_prompt(user_message, top_k=5)
                if rag_context:
                    messages[0]["content"] = (
                        cfg["system_prompt"]
                        + "\n\n"
                        + rag_context
                        + "\n\n请在回答时优先参考以上【相关文档知识】中的标准。"
                    )
            except Exception as exc:
                log.warning("RAG context lookup failed; continuing without context: %s", exc)

        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": user_message})

        tool_calls_log = []

        for _ in range(self.MAX_TOOL_ROUNDS):
            try:
                response = self.client.chat.completions.create(
                    model="deepseek-chat", messages=messages,
                    tools=tools or None, temperature=0.3, max_tokens=4096,
                )
            except Exception as e:
                return {"reply": "", "tool_calls": tool_calls_log, "error": str(e)}

            msg = response.choices[0].message

            if msg.tool_calls:
                messages.append(msg)
                for tc in msg.tool_calls:
                    func_name = tc.function.name
                    try:
                        func_args = json.loads(tc.function.arguments)
                    except json.JSONDecodeError:
                        func_args = {}

                    result_json = self.mcp.call(func_name, func_args)
                    try:
                        result_obj = json.loads(result_json)
                    except (json.JSONDecodeError, TypeError):
                        result_obj = {"raw": str(result_json)[:500]}

                    tool_calls_log.append({
                        "tool": func_name, "args": func_args, "result": result_obj,
                    })

                    messages.append({
                        "role": "tool", "tool_call_id": tc.id,
                        "content": json.dumps(result_obj, ensure_ascii=False, default=str),
                    })
                continue

            if msg.content:
                return {"reply": msg.content, "tool_calls": tool_calls_log, "error": None}

        return {"reply": "达到最大工具调用轮数(已获取部分数据)", "tool_calls": tool_calls_log, "error": None}

    # ── 工具构建 ──────────────────────────────────────────

    def _build_tools_for_agent(self, cfg: dict) -> list:
        """根据 Agent 配置构建 OpenAI function calling 工具列表"""
        tools = []
        for name in cfg["tools"]:
            meta = MCP_TOOL_SCHEMAS.get(name, {})
            tools.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": meta.get("description", name),
                    "parameters": meta.get("parameters", {"type": "object", "properties": {}}),
                },
            })
        return tools


# ═══════════════════════════════════════════════════════════
# 向后兼容别名
# ═══════════════════════════════════════════════════════════

AgentService = AgentOrchestrator
