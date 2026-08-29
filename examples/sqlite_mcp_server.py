"""一个最小外部 MCP 数据库程序示例，使用标准输入输出传输 JSON Lines。"""
import json
import os
import sqlite3
import sys

DB_PATH = os.getenv("SQLITE_DB", "example.db")

def main():
    connection = sqlite3.connect(DB_PATH)
    for line in sys.stdin:
        try:
            request = json.loads(line)
            method = request.get("method")
            if method == "tools/list":
                result = {"tools": [{"name": "query", "description": "执行只读 SQL 查询", "inputSchema": {"type": "object", "properties": {"sql": {"type": "string", "description": "SELECT 语句"}}, "required": ["sql"]}}]}
            elif method == "tools/call":
                args = request.get("params", {}).get("arguments", {})
                sql = str(args.get("sql", "")).strip()
                if not sql.lower().startswith("select"):
                    raise ValueError("只允许 SELECT 查询")
                rows = connection.execute(sql).fetchall()
                result = {"content": [{"type": "text", "text": json.dumps(rows, ensure_ascii=False)}]}
            else:
                raise ValueError(f"不支持的方法：{method}")
            response = {"jsonrpc": "2.0", "id": request.get("id"), "result": result}
        except Exception as exc:
            response = {"jsonrpc": "2.0", "id": request.get("id"), "error": {"message": str(exc)}}
        sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
        sys.stdout.flush()

if __name__ == "__main__":
    main()
