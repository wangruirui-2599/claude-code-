"""
Claude Code - 可配置版本
支持用户设置 max_tokens 和 temperature
"""

import os
import json
import requests
from dotenv import load_dotenv
from pathlib import Path
from claude.agent_loader import AgentLoader
from claude.tool_executor import ToolExecutor
# 加载环境变量
load_dotenv()


class ClaudeCode:
    
    def __init__(self):
        print("🔧 初始化 Claude Code...")
        
        # -------- 获取 DeepSeek API Key ---------
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        
        if not self.api_key:
            raise ValueError("请设置 DEEPSEEK_API_KEY 环境变量")
        
        # -------- DeepSeek API 地址 ---------
        self.api_url = "https://api.deepseek.com/v1/chat/completions"
        
        # -------- 使用的模型 ---------
        self.model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        
        # -------- 可配置参数（用户可修改）--------
        self.max_tokens = 4096      # 默认：每次回复最多 4096 token
        self.temperature = 0.7      # 默认：温度 0.7
        
        # -------- 累计 Token 统计 ---------
        self.total_input_tokens = 0      # 累计输入 token
        self.total_output_tokens = 0     # 累计输出 token
        self.total_tokens = 0            # 累计总 token
        self.conversation_count = 0      # 对话次数
        
        # -------- 对话历史 ---------
        self.conversation_history = []
        
        # -------- 加载 Agent 提示词 ---------
        self.system_prompt = self._load_agent_prompt()
        
        self.agent_loader=AgentLoader()
        self.tool_executor = ToolExecutor()
        self.current_agent=None
        self.current_agent_prompt=self.system_prompt#使用现有的system_prompt
        print(f" 初始化完成！使用模型: {self.model}")
        print(f" 当前配置: max_tokens={self.max_tokens}, temperature={self.temperature}")
        print("exit 提示: 输入 /help 查看所有命令，输入 exit 退出")
        print("=" * 50)
    
    def _load_agent_prompt(self):
        """加载 Agent 的 System Prompt"""
        agent_file = Path(".claude/agents/simple-agent.md")
        
        if agent_file.exists():
            content = agent_file.read_text(encoding='utf-8')
            if content.startswith("---"):
                parts = content.split("---", 2)
                return parts[2].strip()
            return content.strip()
        else:
            print(" 未找到 Agent 文件，使用默认提示词")
            return "You are a helpful coding assistant."
    
    def run(self):
        """主运行循环"""
        print(" Claude Code 已启动")
        
        while True:
            try:
                user_input = input("\n>>> ").strip()
                
                if not user_input:
                    continue
                
                # 处理退出命令
                if user_input.lower() in ['exit', 'quit', '/exit']:
                    self._show_stats()  # 退出前显示总统计
                    print(" 再见！")
                    break
                
                # 处理帮助命令
                if user_input == "/help":
                    self._show_help()
                    continue
                
                # 处理设置 max_tokens 命令
                if user_input.startswith("/max "):
                    self._set_max_tokens(user_input)
                    continue
                
                # 处理设置温度命令
                if user_input.startswith("/temp "):
                    self._set_temperature(user_input)
                    continue
                
                # 处理查看配置命令
                if user_input == "/config":
                    self._show_config()
                    continue
                
                # 处理查看统计命令
                if user_input == "/stats":
                    self._show_stats()
                    continue
                
                # 处理清空对话历史
                if user_input == "/clear":
                    self._clear_history()
                    continue
                #处理使用的角色
                if user_input=="/agents":
                    self._list_agents()
                    continue

                # 处理其他斜杠命令
                if user_input.startswith('/'):
                    print(f"未知命令：{user_input}")
                    print("可用命令: /help, /config, /stats, /max N, /temp N, /clear, /agents,/exit")
                    continue
                
                if user_input.startswith('@'):
                    agent_name = user_input[1:].strip()
                    self._switch_agent(agent_name)
                    continue

                # 处理 Agent 切换（迭代2实现）
                if user_input.startswith('@'):
                    print(f"Agent 切换功能将在迭代2实现")
                    continue
                
                # 正常对话
                self._process_message(user_input)
                
            except KeyboardInterrupt:
                print("\n 收到中断信号")
                continue
            except Exception as e:
                print(f" 错误：{e}")
    
    # ============================================================
    # 命令处理函数
    # ============================================================
    
    def _show_help(self):
        """显示帮助信息"""
        print("""
 可用命令:

  /help          - 显示此帮助
  /config        - 查看当前配置
  /stats         - 查看 Token 使用统计
  /max <数字>    - 设置每次回复的最大 token 数（如 /max 2000）
  /temp <数字>   - 设置温度(0.0-2.0,如 /temp 0.8)
  /clear         - 清空对话历史
  /exit          - 退出程序

 使用方式:
  直接输入消息与 AI 对话
        """)
    
    def _show_config(self):
        """显示当前配置"""
        print(f"""
 当前配置:
  ├── 模型: {self.model}
  ├── max_tokens: {self.max_tokens}
  ├── temperature: {self.temperature}
  └── 对话历史长度: {len(self.conversation_history)} 条消息
        """)
    
    def _show_stats(self):
        """显示 Token 使用统计"""
        if self.conversation_count == 0:
            print(" 暂无对话记录")
            return
        
        # 计算平均每次消耗
        avg_input = self.total_input_tokens / self.conversation_count
        avg_output = self.total_output_tokens / self.conversation_count
        avg_total = self.total_tokens / self.conversation_count
        
        print(f"""
 Token 使用统计:
  ├── 对话次数: {self.conversation_count}
  ├── 累计输入 token: {self.total_input_tokens:,}
  ├── 累计输出 token: {self.total_output_tokens:,}
  ├── 累计总 token: {self.total_tokens:,}
  │
  ├── 平均每次输入: {avg_input:.0f} token
  ├── 平均每次输出: {avg_output:.0f} token
  └── 平均每次总: {avg_total:.0f} token
        """)
    
    def _set_max_tokens(self, command: str):
        """设置 max_tokens"""
        parts = command.split()
        if len(parts) != 2:
            print(" 用法: /max <数字>  (例如: /max 2000)")
            return
        
        try:
            new_max = int(parts[1])
            if new_max < 100:
                print(" max_tokens 不能小于 100")
                return
            if new_max > 16384:
                print(" max_tokens 不能大于 16384")
                return
            
            old_max = self.max_tokens
            self.max_tokens = new_max
            print(f" max_tokens 已从 {old_max} 修改为 {self.max_tokens}")
            print(f"   (每次回复最多使用 {self.max_tokens} token)")
            
        except ValueError:
            print(" 请输入数字，例如: /max 2000")
    
    def _set_temperature(self, command: str):
        """设置 temperature"""
        parts = command.split()
        if len(parts) != 2:
            print(" 用法: /temp <数字>  (例如: /temp 0.8)")
            return
        
        try:
            new_temp = float(parts[1])
            if new_temp < 0.0:
                print(" temperature 不能小于 0.0")
                return
            if new_temp > 2.0:
                print(" temperature 不能大于 2.0")
                return
            
            old_temp = self.temperature
            self.temperature = new_temp
            print(f" temperature 已从 {old_temp} 修改为 {self.temperature}")
            
            # 提示不同温度的效果
            if self.temperature < 0.3:
                print("   (低温模式：回答稳定、确定、每次几乎一样)")
            elif self.temperature < 0.7:
                print("   (中低温模式：回答较稳定，有一定变化)")
            elif self.temperature < 1.2:
                print("   (中温模式：平衡创造性和准确性)")
            else:
                print("   (高温模式：回答有创意、多样化，可能不连贯)")
            
        except ValueError:
            print(" 请输入数字，例如: /temp 0.8")
    
    def _clear_history(self):
        """清空对话历史"""
        old_count = len(self.conversation_history)
        self.conversation_history = []
        print(f" 已清空对话历史 (共 {old_count} 条消息)")
        print("   (累计 Token 统计已保留，未清零)")

    def _list_agents(self):
        """列出所有可用的Agent"""
        agents=self.agent_loader.list_agents()
        if not agents:
            print(" 未找到任何 Agent")
            print("   请在 .claude/agents/ 目录下创建 .md 文件")
            return
        for agent in agents:
            current = " (当前)" if agent['name'] == self.current_agent else ""
            print(f"  - @{agent['name']}: {agent.get('description', '无描述')[:50]}{current}")
    
    def _switch_agent(self,agent_name:str):
        """切换到指定的Agent"""
        agent=self.agent_loader.load_agent(agent_name)
        if agent:
            self.current_agent = agent_name
            self.current_agent_prompt = agent["system_prompt"]
            print(f" 已切换到 Agent: {agent_name}")
            print(f"   描述: {agent.get('description', '无描述')[:100]}")
        else:
            print(f" Agent '{agent_name}' 不存在")
        self._list_agents()
   
    # ============================================================
    # 核心对话函数
    # ============================================================
    
    def _process_message(self, message: str):
        """处理用户消息，调用 DeepSeek API"""
        print(f"正在思考... (max_tokens={self.max_tokens}, temp={self.temperature})")
        
        # 构建消息列表
        messages = [
            {"role": "system", "content": self.current_agent_prompt}
        ]
        
        # 添加对话历史
        messages.extend(self.conversation_history)
        
        # 添加当前用户消息
        messages.append({
            "role": "user",
            "content": message
        })
        
        # 构建请求体（使用用户配置的参数）
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "tools": self.tool_executor.get_tool_definitions(),
            "tool_choice": "auto"
        }
        
        # 构建请求头
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        try:
            # 发送 POST 请求
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            # 检查 HTTP 状态码
            if response.status_code != 200:
                print(f"API 返回错误: {response.status_code}")
                print(f"   错误信息: {response.text}")
                return
            
            # 解析响应
            result = response.json()
            
            # ============================================================
            # 方式1：尝试使用 Function Calling（如果 API 支持）
            # ============================================================
            assistant_message = result["choices"][0]["message"].get("content", "")
            tool_calls = result["choices"][0]["message"].get("tool_calls", [])
            
            if tool_calls:
                print(f"\n正在执行工具...")
                
                for tool_call in tool_calls:
                    tool_name = tool_call["function"]["name"]
                    arguments = json.loads(tool_call["function"]["arguments"])
                    print(f"   调用工具: {tool_name}")
                    print(f"   参数: {arguments}")
                    
                    tool_result = self.tool_executor.execute(tool_name, arguments)
                    print(f"   结果: {tool_result[:200]}...")
                    
                    # 将工具结果添加到对话历史
                    self.conversation_history.append({
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [tool_call]
                    })
                    self.conversation_history.append({
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "content": tool_result
                    })
                
                # 继续对话
                self._continue_after_tool()
                return
            
            # ============================================================
            # 方式2：解析 【WRITE_FILE】 命令（备用方案，手动解析）
            # ============================================================
            import re
            
            # 查找 【WRITE_FILE】...【END】 块
            pattern = r'【WRITE_FILE】\s*路径:\s*(.+?)\s*内容:\s*(.+?)【END】'
            matches = re.findall(pattern, assistant_message, re.DOTALL)
            
            for file_path, content in matches:
                file_path = file_path.strip()
                content = content.strip()
                print(f"\n检测到写文件请求")
                print(f"   路径: {file_path}")
                print(f"   内容长度: {len(content)} 字符")
                
                # 执行写入
                result_msg = self.tool_executor.execute("write_file", {
                    "file_path": file_path,
                    "content": content
                })
                print(f"   {result_msg}")
                
                # 从消息中移除命令标记
                assistant_message = assistant_message.replace(
                    f'【WRITE_FILE】路径: {file_path} 内容: {content}【END】',
                    ''
                )
            
            # 显示 AI 的回复（移除命令标记后的内容）
            if assistant_message.strip():
                print(f"\n{assistant_message.strip()}\n")
            
            # 提取 Token 使用量
            usage = result.get("usage", {})
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            total_tokens = usage.get("total_tokens", 0)
            
            # 更新累计统计
            self.total_input_tokens += prompt_tokens
            self.total_output_tokens += completion_tokens
            self.total_tokens += total_tokens
            self.conversation_count += 1
            
            # 显示 Token 信息
            print(f"[本次消耗: 输入={prompt_tokens}, 输出={completion_tokens}, 总计={total_tokens} token]")
            print(f"[累计消耗: {self.total_tokens:,} token, 共 {self.conversation_count} 次对话]")
            
            # 保存到对话历史
            self.conversation_history.append({
                "role": "user",
                "content": message
            })
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message
            })
            
        except requests.exceptions.Timeout:
            print("API 请求超时，请检查网络后重试")
        except requests.exceptions.ConnectionError:
            print("无法连接到 DeepSeek API，请检查网络")
        except Exception as e:
            print(f"API 调用失败: {e}")
            print(f"   错误类型: {type(e).__name__}")
            import traceback
            traceback.print_exc()
    def _continue_after_tool(self):
        """工具执行后继续对话"""
        print(f"正在总结结果...")
        
        messages = [
            {"role": "system", "content": self.current_agent_prompt}
        ]
        messages.extend(self.conversation_history)
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature
        }
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code != 200:
                print(f"API 返回错误: {response.status_code}")
                return
            
            result = response.json()
            assistant_message = result["choices"][0]["message"]["content"]
            
            print(f"\n{assistant_message}\n")
            
            # 保存到对话历史
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message
            })
            
            # 更新 token 统计
            usage = result.get("usage", {})
            self.total_input_tokens += usage.get("prompt_tokens", 0)
            self.total_output_tokens += usage.get("completion_tokens", 0)
            self.total_tokens += usage.get("total_tokens", 0)
            self.conversation_count += 1
            
            print(f"[本次消耗: 输入={usage.get('prompt_tokens', 0)}, 输出={usage.get('completion_tokens', 0)}, 总计={usage.get('total_tokens', 0)} token]")
            
        except Exception as e:
            print(f"继续对话失败: {e}")

# 程序入口
if __name__ == "__main__":
    app = ClaudeCode()
    app.run()