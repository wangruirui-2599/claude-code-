"""
工具执行器
负责执行 AI 调用的各种工具函数
"""

import subprocess
import webbrowser
from pathlib import Path
from typing import Dict, Any, List


class ToolExecutor:
    """执行各种工具"""
    
    def __init__(self, workspace: str = "."):
        # 设置工作目录（当前项目的根目录）
        self.workspace = Path(workspace).resolve()
        
        # 【修改1】创建测试文件夹 test_files
        # 所有通过 write_file 创建的文件都会保存在这里
        self.test_dir = self.workspace / "test_files"
        self.test_dir.mkdir(exist_ok=True)  # 如果文件夹不存在，自动创建
        
        print(f" 测试文件将保存到: {self.test_dir}")
    
    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """
        返回工具定义（告诉 AI 有哪些工具可用）
        这是 DeepSeek/OpenAI 兼容的格式
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": "write_file",
                    "description": "创建或写入文件。用于保存代码、文档等。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "文件路径，如 'fireworks.html'"
                            },
                            "content": {
                                "type": "string",
                                "description": "要写入的文件内容"
                            }
                        },
                        "required": ["file_path", "content"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": "读取文件内容。用于分析现有代码。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "要读取的文件路径"
                            }
                        },
                        "required": ["file_path"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "run_command",
                    "description": "执行 shell 命令。用于运行测试、安装依赖等。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "command": {
                                "type": "string",
                                "description": "要执行的命令，如 'python test.py'"
                            }
                        },
                        "required": ["command"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "open_in_browser",
                    "description": "在浏览器中打开文件或网址。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "要打开的文件路径或网址"
                            }
                        },
                        "required": ["path"]
                    }
                }
            }
        ]
    
    def execute(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        执行工具并返回结果
        """
        if tool_name == "write_file":
            return self._write_file(arguments)
        elif tool_name == "read_file":
            return self._read_file(arguments)
        elif tool_name == "run_command":
            return self._run_command(arguments)
        elif tool_name == "open_in_browser":
            return self._open_in_browser(arguments)
        else:
            return f"未知工具: {tool_name}"
    
    # ============================================================
    # 【修改2】write_file - 保存到 test_files 文件夹
    # ============================================================
    def _write_file(self, args: Dict[str, Any]) -> str:
        """写入文件 - 所有文件保存到 test_files 文件夹"""
        file_path = args.get("file_path", "")
        content = args.get("content", "")
        
        if not file_path:
            return "错误: 未指定文件路径"
        
        try:
            # 【关键修改】文件保存到 test_files 文件夹，而不是根目录
            target = self.test_dir / file_path
            # 如果路径包含子文件夹，自动创建
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding='utf-8')
            
            # 返回成功信息，告诉用户文件保存在哪里
            return f" 文件已保存: test_files/{file_path} ({len(content)} 字符)"
        except Exception as e:
            return f" 写入失败: {e}"
    
    # ============================================================
    # read_file - 从 test_files 文件夹读取
    # ============================================================
    def _read_file(self, args: Dict[str, Any]) -> str:
        """读取文件 - 优先从 test_files 读取，再从根目录读取"""
        file_path = args.get("file_path", "")
        
        if not file_path:
            return "错误: 未指定文件路径"
        
        try:
            # 优先从 test_files 查找
            target = self.test_dir / file_path
            if not target.exists():
                # 如果 test_files 里没有，再从根目录查找
                target = self.workspace / file_path
                if not target.exists():
                    return f" 文件不存在: test_files/{file_path} 或 {file_path}"
            
            content = target.read_text(encoding='utf-8')
            # 限制返回长度，避免太长
            if len(content) > 5000:
                content = content[:5000] + "\n... (文件已截断)"
            
            # 显示文件来源
            source = "test_files" if "test_files" in str(target) else "根目录"
            return f" 文件内容 (来自 {source}):\n\n{content}"
        except Exception as e:
            return f" 读取失败: {e}"
    
    # ============================================================
    # run_command - 执行命令
    # ============================================================
    def _run_command(self, args: Dict[str, Any]) -> str:
        """执行命令"""
        command = args.get("command", "")
        
        if not command:
            return "错误: 未指定命令"
        
        # 安全检查 - 禁止危险命令
        dangerous = ['rm -rf', 'sudo', 'del /f', 'format', 'rd /s']
        for d in dangerous:
            if d in command.lower():
                return f" 禁止执行危险命令: {d}"
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=self.workspace
            )
            
            output = result.stdout
            if result.stderr:
                output += "\n" + result.stderr
            
            if len(output) > 2000:
                output = output[:2000] + "\n... (输出已截断)"
            
            if result.returncode == 0:
                return f"✅ 命令执行成功:\n{output}"
            else:
                return f"⚠️ 命令执行失败 (退出码: {result.returncode}):\n{output}"
        except subprocess.TimeoutExpired:
            return " 命令执行超时 (30秒)"
        except Exception as e:
            return f" 执行失败: {e}"
    
    # ============================================================
    # open_in_browser - 在浏览器中打开
    # ============================================================
    def _open_in_browser(self, args: Dict[str, Any]) -> str:
        """在浏览器中打开文件或网址"""
        path = args.get("path", "")
        
        if not path:
            return "错误: 未指定路径"
        
        try:
            # 如果是文件路径，先检查文件是否存在
            if not path.startswith(('http://', 'https://')):
                # 优先从 test_files 查找
                test_file = self.test_dir / path
                if test_file.exists():
                    full_path = str(test_file.resolve())
                else:
                    # 再从根目录查找
                    root_file = self.workspace / path
                    if root_file.exists():
                        full_path = str(root_file.resolve())
                    else:
                        full_path = path  # 当作路径处理
            
            webbrowser.open(full_path if 'full_path' in locals() else path)
            return f" 已在浏览器中打开: {path}"
        except Exception as e:
            return f" 打开失败: {e}"