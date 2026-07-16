"""RAG 知识检索服务 — ChromaDB + SiliconFlow Embedding API

为 AgentOrchestrator 提供本地向量存储与语义检索能力。
支持索引 JSON 知识库、Excel BOM 表、CSV 文件。
"""

import os
import json
import logging
from datetime import datetime

import chromadb
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction

log = logging.getLogger("rag_service")

# ── 默认配置 ──────────────────────────────────────────────
DEFAULT_EMBED_BASE = "https://api.siliconflow.cn/v1"
DEFAULT_EMBED_MODEL = "BAAI/bge-large-zh-v1.5"
COLLECTION_NAME = "autodetect_knowledge"


class RAGService:
    """知识检索增强服务：文档解析 → 向量化 → 语义检索"""

    def __init__(
        self,
        persist_dir: str = None,
        api_key: str = "",
        api_base: str = "",
        model_name: str = "",
    ):
        """
        Args:
            persist_dir: ChromaDB 持久化目录，默认 {project}/data/chroma_db
            api_key:    Embedding API Key（SiliconFlow / DeepSeek 等）
            api_base:   Embedding API 地址
            model_name: Embedding 模型名
        """
        # 持久化路径
        if persist_dir is None:
            project_root = os.path.dirname(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            )
            persist_dir = os.path.join(project_root, "data", "chroma_db")
        os.makedirs(persist_dir, exist_ok=True)
        self._persist_dir = persist_dir

        # API 配置
        self._api_key = api_key or os.environ.get("EMBEDDING_API_KEY", "")
        self._api_base = api_base or os.environ.get("EMBEDDING_API_BASE", DEFAULT_EMBED_BASE)
        self._model_name = model_name or os.environ.get("EMBEDDING_MODEL", DEFAULT_EMBED_MODEL)

        # 知识库目录
        self._knowledge_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "knowledge",
        )

        # 延迟初始化
        self._client = None
        self._collection = None
        self._ef = None

    # ═══════════════════════════════════════════════════════════
    # 内部初始化
    # ═══════════════════════════════════════════════════════════

    def _ensure_ef(self):
        """确保 embedding function 可用"""
        if self._ef is None:
            if not self._api_key:
                raise RuntimeError("未配置 Embedding API Key")
            self._ef = OpenAIEmbeddingFunction(
                api_key=self._api_key,
                api_base=self._api_base,
                model_name=self._model_name,
            )
        return self._ef

    def _ensure_collection(self):
        """确保 ChromaDB collection 存在"""
        if self._collection is None:
            if self._client is None:
                self._client = chromadb.PersistentClient(path=self._persist_dir)
            ef = self._ensure_ef()
            self._collection = self._client.get_or_create_collection(
                name=COLLECTION_NAME,
                embedding_function=ef,
                metadata={"description": "Autodetect 知识库向量索引"},
            )
        return self._collection

    # ═══════════════════════════════════════════════════════════
    # 公开 API
    # ═══════════════════════════════════════════════════════════

    def is_ready(self) -> bool:
        """检查服务是否可用（API Key 已配置）"""
        return bool(self._api_key)

    def set_api_key(self, key: str):
        """更新 API Key 并重置 embedding function"""
        self._api_key = key
        self._ef = None
        self._collection = None

    def set_api_base(self, base: str):
        """更新 API 地址"""
        self._api_base = base
        self._ef = None
        self._collection = None

    def set_model(self, model: str):
        """更新 embedding 模型"""
        self._model_name = model
        self._ef = None
        self._collection = None

    # ── 索引 ──────────────────────────────────────────────

    def index_json_knowledge(self, vehicle: str, data: dict) -> int:
        """
        索引 JSON 知识库标准。
        每个 task_type 条目生成一个 chunk。
        返回 indexed count。
        """
        collection = self._ensure_collection()
        chunks = self._json_standards_to_chunks(vehicle, data)
        if not chunks:
            return 0

        # 先删除旧数据
        vehicle_file = f"{vehicle}.json"
        try:
            existing = collection.get(where={"source": vehicle_file})
            if existing and existing["ids"]:
                collection.delete(ids=existing["ids"])
        except Exception as exc:
            log.warning("Could not remove previous JSON vectors for %s: %s", vehicle_file, exc)

        ids = [f"json_{vehicle}_{i}" for i in range(len(chunks))]
        documents = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]

        collection.add(ids=ids, documents=documents, metadatas=metadatas)
        log.info(f"RAG indexed {len(chunks)} chunks for '{vehicle}' (JSON knowledge)")
        return len(chunks)

    def index_excel_document(self, file_path: str, vehicle: str = "") -> int:
        """
        索引 Excel 文件（.xlsx/.xls）。
        智能检测双栏布局（如 BOM 表），每个数据行生成 chunk。
        返回 indexed count。
        """
        import openpyxl

        wb = openpyxl.load_workbook(file_path, data_only=True)
        source_name = os.path.basename(file_path)
        all_chunks = []

        for sn in wb.sheetnames:
            ws = wb[sn]
            if ws.max_row < 2:
                continue

            # ── 检测双栏 BOM 布局 ──
            # 如果前 5 列和后 5 列的 header 模式相似，则按双栏处理
            ncols = ws.max_column
            mid = ncols // 2
            is_dual_layout = ncols >= 6 and self._detect_dual_layout(ws, mid)

            if is_dual_layout:
                # 双栏 BOM：左半和右半独立处理
                chunks_left = self._parse_excel_section(
                    ws, source_name, sn, vehicle, 1, mid, "左侧"
                )
                chunks_right = self._parse_excel_section(
                    ws, source_name, sn, vehicle, mid + 1, ncols, "右侧"
                )
                all_chunks.extend(chunks_left)
                all_chunks.extend(chunks_right)
            else:
                # 单栏：全列处理
                chunks = self._parse_excel_section(
                    ws, source_name, sn, vehicle, 1, ncols, ""
                )
                all_chunks.extend(chunks)

        if not all_chunks:
            return 0

        collection = self._ensure_collection()

        # 删除旧数据
        try:
            existing = collection.get(where={"source": source_name})
            if existing and existing["ids"]:
                collection.delete(ids=existing["ids"])
        except Exception as exc:
            log.warning("Could not remove previous Excel vectors for %s: %s", source_name, exc)

        ids = [f"xlsx_{source_name}_{i}" for i in range(len(all_chunks))]
        documents = [c["text"] for c in all_chunks]
        metadatas = [c["metadata"] for c in all_chunks]

        collection.add(ids=ids, documents=documents, metadatas=metadatas)
        log.info(f"RAG indexed {len(all_chunks)} chunks from '{source_name}' (Excel)")
        return len(all_chunks)

    def _detect_dual_layout(self, ws, mid: int) -> bool:
        """检测 Excel 是否为左右双栏布局（BOM 表常见格式）"""
        # 检查左右半区的非空列数是否相近
        left_count = 0
        right_count = 0
        for r in range(1, min(ws.max_row + 1, 6)):
            for c in range(1, mid + 1):
                if ws.cell(row=r, column=c).value is not None:
                    left_count += 1
            for c in range(mid + 1, ws.max_column + 1):
                if ws.cell(row=r, column=c).value is not None:
                    right_count += 1
        # 如果两侧数据量接近且都有内容，判定为双栏
        if left_count > 5 and right_count > 5:
            ratio = min(left_count, right_count) / max(left_count, right_count)
            return ratio > 0.4
        return False

    def _parse_excel_section(
        self, ws, source_name: str, sn: str, vehicle: str,
        col_start: int, col_end: int, side: str
    ) -> list:
        """解析 Excel 的一个列区间为 chunk 列表，产生自然语言描述"""
        chunks = []
        ncols = col_end - col_start + 1

        # ── 扫描所有行，区分标题行和数据行 ──
        # BOM 表常见格式: 标题行(车系名) → 分组行(前靠/后靠) → 数据行
        section_name = ""
        prev_section = ""

        for r in range(1, ws.max_row + 1):
            row_vals = []
            for c in range(col_start, col_end + 1):
                v = ws.cell(row=r, column=c).value
                row_vals.append(str(v).strip() if v is not None else "")

            # 计算有意义的值
            meaningful = [v for v in row_vals if v and v not in ("", "-", "—", "None", "none")]
            n_meaningful = len(meaningful)

            # 空行跳过
            if n_meaningful == 0:
                continue

            # 检测分组标题行（如 "前中靠胶条"、"后靠胶条"）
            # 特征: 只有第1列有文字，且文字长度 > 2
            first_val = row_vals[0] if row_vals else ""
            other_meaningful = [v for v in row_vals[1:] if v]
            if first_val and len(first_val) > 1 and not other_meaningful:
                prev_section = section_name
                section_name = first_val
                continue

            # 检测纯标题行（如 "520M胶条"）- 唯一非空值且其他列为空
            if n_meaningful == 1 and len(meaningful[0]) > 1:
                vehicle_tag = vehicle or self._guess_vehicle(source_name)
                continue

            # ── 数据行：构建自然语言描述 ──
            if n_meaningful < 2:
                continue

            vehicle_tag = vehicle or self._guess_vehicle(source_name)
            full_section = f"{vehicle_tag}-{section_name}" if section_name else vehicle_tag

            text = self._bom_row_to_text(
                row_vals, source_name, sn, full_section, side, r, ncols
            )
            if text:
                chunks.append({
                    "text": text,
                    "metadata": {
                        "source": source_name,
                        "sheet": sn,
                        "row": r,
                        "vehicle": full_section,
                        "task_type": self._guess_task_type(sn, [], row_vals),
                        "format": "excel",
                    },
                })
        return chunks

    @staticmethod
    def _bom_row_to_text(
        row_vals: list, source: str, sheet: str,
        vehicle: str, side: str, row_num: int, ncols: int
    ) -> str:
        """将 BOM 表的一行转为自然语言描述

        根据内容模式智能识别: 零件名、规格、数量、位置
        """
        import re

        # 过滤空值
        vals = [v for v in row_vals if v]

        if len(vals) < 2:
            return ""

        # 分析每个值的类型
        part_name = ""
        spec = ""
        qty = ""
        position = ""
        extra = []

        for v in vals:
            v_stripped = v.strip()
            # 纯数字 → 数量
            if re.match(r'^\d+$', v_stripped) and len(v_stripped) <= 2:
                if not qty:
                    qty = v_stripped
                else:
                    extra.append(v_stripped)
            # 包含尺寸模式 (30*380, 445mm*180mm 等) → 可能是零件名或规格
            elif re.search(r'\d+\*\d+', v_stripped):
                if "双倒角" in v_stripped or "双针" in v_stripped or "平头" in v_stripped or "/" in v_stripped:
                    spec = v_stripped
                elif "mm" in v_stripped.lower():
                    if not spec:
                        spec = v_stripped
                    else:
                        part_name = v_stripped if not part_name else part_name
                else:
                    # 如 "胶条（30*380）" → 零件名
                    part_name = v_stripped if not part_name else part_name
            # 包含缝线/倒角/针位术语 → 规格
            elif any(kw in v_stripped for kw in ["双倒角", "双针", "平头", "剪口", "开口"]):
                spec = v_stripped
            # 包含位置关键词 → 位置
            elif any(kw in v_stripped for kw in ["面顶", "面中", "面侧", "面内侧", "面外侧",
                                                   "闭合", "横头", "支撑布", "主面", "海绵",
                                                   "顶部", "底部", "内侧", "外侧"]):
                position = v_stripped
            # 短文本可能是位置或其他
            elif len(v_stripped) <= 5:
                if not position:
                    position = v_stripped
                else:
                    extra.append(v_stripped)
            # 零件名
            elif not part_name:
                part_name = v_stripped
            else:
                extra.append(v_stripped)

        # 构建描述
        parts = []
        label = f"{vehicle}"
        if side:
            label += f"({side})"
        parts.append(f"[{label}]")

        if part_name:
            parts.append(part_name)
        if spec:
            parts.append(f"规格: {spec}")
        if qty:
            parts.append(f"数量: {qty}个")
        if position:
            parts.append(f"位置: {position}")
        if extra:
            parts.append(f"备注: {'/'.join(extra)}")

        return "，".join(parts)

    def index_csv_document(self, file_path: str, vehicle: str = "") -> int:
        """索引 CSV 文件"""
        import csv

        source_name = os.path.basename(file_path)
        all_chunks = []

        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames or []
            for i, row in enumerate(reader):
                parts = [f"{h}={row[h]}" for h in headers if row.get(h, "").strip()]
                if len(parts) < 2:
                    continue
                text = f"[{source_name}] " + "，".join(parts)
                metadata = {
                    "source": source_name,
                    "row": i + 2,
                    "vehicle": vehicle or row.get("vehicle", "") or self._guess_vehicle(source_name),
                    "task_type": row.get("task_type", ""),
                    "format": "csv",
                }
                all_chunks.append({"text": text, "metadata": metadata})

        if not all_chunks:
            return 0

        collection = self._ensure_collection()
        try:
            existing = collection.get(where={"source": source_name})
            if existing and existing["ids"]:
                collection.delete(ids=existing["ids"])
        except Exception as exc:
            log.warning("Could not remove previous CSV vectors for %s: %s", source_name, exc)

        ids = [f"csv_{source_name}_{i}" for i in range(len(all_chunks))]
        documents = [c["text"] for c in all_chunks]
        metadatas = [c["metadata"] for c in all_chunks]

        collection.add(ids=ids, documents=documents, metadatas=metadatas)
        log.info(f"RAG indexed {len(all_chunks)} chunks from '{source_name}' (CSV)")
        return len(all_chunks)

    def index_document(self, file_path: str, vehicle: str = "") -> dict:
        """
        自动识别文件格式并索引。
        返回 {"indexed": count, "format": "json"|"excel"|"csv"|"unknown"}
        """
        ext = os.path.splitext(file_path)[1].lower()
        try:
            if ext == ".json":
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                v = vehicle or data.get("vehicle", "")
                cnt = self.index_json_knowledge(v, data)
                return {"indexed": cnt, "format": "json"}
            elif ext in (".xlsx", ".xls"):
                cnt = self.index_excel_document(file_path, vehicle)
                return {"indexed": cnt, "format": "excel"}
            elif ext == ".csv":
                cnt = self.index_csv_document(file_path, vehicle)
                return {"indexed": cnt, "format": "csv"}
            else:
                return {"indexed": 0, "format": "unknown", "error": f"不支持 .{ext} 格式"}
        except Exception as e:
            log.error(f"Index failed for {file_path}: {e}")
            return {"indexed": 0, "format": "unknown", "error": str(e)}

    # ── 检索 ──────────────────────────────────────────────

    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_vehicle: str = "",
        filter_task_type: str = "",
    ) -> list:
        """
        语义搜索知识库。
        返回 [{"content": str, "metadata": dict, "score": float}, ...]
        """
        try:
            collection = self._ensure_collection()
        except RuntimeError:
            return []

        where_filter = None
        conditions = []
        if filter_vehicle:
            conditions.append({"vehicle": filter_vehicle})
        if filter_task_type:
            conditions.append({"task_type": filter_task_type})
        if len(conditions) == 1:
            where_filter = conditions[0]
        elif len(conditions) > 1:
            where_filter = {"$and": conditions}

        try:
            results = collection.query(
                query_texts=[query],
                n_results=min(top_k, 50),
                where=where_filter,
            )
        except Exception as e:
            log.warning(f"RAG search failed: {e}")
            return []

        if not results or not results["ids"] or not results["ids"][0]:
            return []

        output = []
        for i in range(len(results["ids"][0])):
            output.append({
                "content": results["documents"][0][i] if results["documents"] else "",
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                "score": round(1.0 - results["distances"][0][i], 4)
                if results.get("distances") else 0.0,
            })
        return output

    def search_for_prompt(self, query: str, top_k: int = 5) -> str:
        """
        检索并格式化为 LLM prompt 可用的上下文文本。
        无结果时返回空字符串。
        """
        results = self.search(query, top_k=top_k)
        if not results:
            return ""

        lines = ["\n【相关文档知识】"]
        for i, r in enumerate(results, 1):
            src = r["metadata"].get("source", "未知")
            vehicle = r["metadata"].get("vehicle", "")
            task = r["metadata"].get("task_type", "")
            meta_parts = [p for p in [f"来源: {src}", vehicle, task] if p]
            meta_str = "，".join(meta_parts)
            lines.append(
                f"{i}. ({meta_str}，相关度: {r['score']:.2f})\n"
                f"   {r['content']}"
            )
        return "\n".join(lines)

    # ── 管理 ──────────────────────────────────────────────

    def delete_vehicle(self, vehicle: str) -> int:
        """删除某车型的所有 chunk"""
        try:
            collection = self._ensure_collection()
            existing = collection.get(where={"vehicle": vehicle})
            if existing and existing["ids"]:
                collection.delete(ids=existing["ids"])
                log.info(f"RAG deleted {len(existing['ids'])} chunks for '{vehicle}'")
                return len(existing["ids"])
        except Exception as e:
            log.warning(f"RAG delete failed: {e}")
        return 0

    def delete_source(self, source_name: str) -> int:
        """删除某文件的所有 chunk"""
        try:
            collection = self._ensure_collection()
            existing = collection.get(where={"source": source_name})
            if existing and existing["ids"]:
                collection.delete(ids=existing["ids"])
                return len(existing["ids"])
        except Exception as exc:
            log.warning("Could not delete vector source %s: %s", source_name, exc)
        return 0

    def rebuild_index(self) -> dict:
        """
        全量重建索引：清空 → 重新索引 knowledge/ 下所有文件。
        返回 {"total_chunks": int, "files_processed": int, "errors": [str]}
        """
        if not self._api_key:
            return {"total_chunks": 0, "files_processed": 0, "errors": ["未配置 Embedding API Key"]}

        collection = self._ensure_collection()
        # 清空
        try:
            all_ids = collection.get()
            if all_ids and all_ids["ids"]:
                collection.delete(ids=all_ids["ids"])
        except Exception as exc:
            log.warning("Could not clear vector collection before rebuild: %s", exc)

        total = 0
        processed = 0
        errors = []

        if not os.path.isdir(self._knowledge_dir):
            return {"total_chunks": 0, "files_processed": 0, "errors": ["知识库目录不存在"]}

        for fname in sorted(os.listdir(self._knowledge_dir)):
            fpath = os.path.join(self._knowledge_dir, fname)
            if not os.path.isfile(fpath):
                continue
            try:
                result = self.index_document(fpath)
                total += result.get("indexed", 0)
                if result.get("indexed", 0) > 0:
                    processed += 1
                if result.get("error"):
                    errors.append(f"{fname}: {result['error']}")
            except Exception as e:
                errors.append(f"{fname}: {e}")

        log.info(f"RAG rebuild: {total} chunks from {processed} files ({len(errors)} errors)")
        return {"total_chunks": total, "files_processed": processed, "errors": errors}

    def get_stats(self) -> dict:
        """返回索引统计"""
        try:
            collection = self._ensure_collection()
            data = collection.get()
            total = len(data["ids"]) if data and data["ids"] else 0

            vehicles = set()
            sources = set()
            task_types = set()
            if data and data["metadatas"]:
                for m in data["metadatas"]:
                    if m.get("vehicle"):
                        vehicles.add(m["vehicle"])
                    if m.get("source"):
                        sources.add(m["source"])
                    if m.get("task_type"):
                        task_types.add(m["task_type"])

            return {
                "total_chunks": total,
                "vehicles": sorted(vehicles),
                "sources": sorted(sources),
                "task_types": sorted(task_types),
                "api_model": self._model_name,
                "collection": COLLECTION_NAME,
            }
        except RuntimeError:
            return {
                "total_chunks": 0,
                "vehicles": [],
                "sources": [],
                "task_types": [],
                "api_model": self._model_name,
                "collection": COLLECTION_NAME,
                "error": "未配置 API Key",
            }

    # ═══════════════════════════════════════════════════════════
    # 静态工具方法
    # ═══════════════════════════════════════════════════════════

    @staticmethod
    def _json_standards_to_chunks(vehicle: str, data: dict) -> list:
        """将 JSON 知识库标准的每个 task_type 条目转为文本块"""
        chunks = []
        standards = data.get("standards", {})
        source = f"{vehicle}.json"

        for task_type, std in standards.items():
            parts = [f"{vehicle}车型{task_type}标准"]
            if std.get("standard_value"):
                parts.append(f"标准值 {std['standard_value']}±{std.get('tolerance', 0)}{std.get('unit', 'mm')}")
            if std.get("severity_mild"):
                parts.append(f"轻微偏差阈值 {std['severity_mild']}{std.get('unit', 'mm')}")
            if std.get("severity_moderate"):
                parts.append(f"中度偏差阈值 {std['severity_moderate']}{std.get('unit', 'mm')}")
            if std.get("severity_severe"):
                parts.append(f"严重偏差阈值 {std['severity_severe']}{std.get('unit', 'mm')}")
            if std.get("redline"):
                parts.append(f"安全红线 {std['redline']}{std.get('unit', 'mm')}")
            if std.get("ovality_limit"):
                parts.append(f"椭圆度限制 {std['ovality_limit']}{std.get('unit', 'mm')}")
            if std.get("description"):
                parts.append(std["description"])

            chunks.append({
                "text": "，".join(parts) + "。",
                "metadata": {
                    "vehicle": vehicle,
                    "task_type": task_type,
                    "source": source,
                    "format": "knowledge_json",
                },
            })
        return chunks

    @staticmethod
    def _guess_vehicle(filename: str) -> str:
        """从文件名推测车型"""
        import re
        # 匹配 F520M, X5M 等常见车型命名
        m = re.search(r'[A-Z]\d+[A-Z]?', filename, re.IGNORECASE)
        return m.group(0) if m else ""

    @staticmethod
    def _guess_task_type(sheet_name: str, headers: list, row_vals: list) -> str:
        """从 sheet 名或内容推测任务类型"""
        text = sheet_name + " ".join(headers[:5]) + " ".join(row_vals[:5])
        if "双针" in text or "双倒角" in text or "装饰线" in text:
            return "双针装饰线"
        if "单针" in text:
            return "单针偏移"
        if "孔" in text or "直径" in text:
            return "孔径分析"
        if "裁" in text or "作业指导" in text:
            return "工艺参数"
        return ""
