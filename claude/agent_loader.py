"""
Agent 加载器
从 .claude/agents/目录动态加载Agent定义
"""
import os
from pathlib import Path#面对对象的文件路径处理库
from typing import Dict,Any,Optional,List#类型注释，提高代码可读性和IDE支持

class AgentLoader:
    """动态加载和管理 Agent"""
    def __init__(self,agents_dir:str=".claude/agents"):
        """
        初始化 Agent 加载器

        agents_dir: Agent定义文件所在的目录
        
        """
        self.agents_dir=Path(agents_dir)
        self._cache={}#缓存已加载的Agent，为加载后的agent数据
    def list_agents(self)->List[Dict[str,Any]]:
        """
        列出所有可用的Agent

        返回：
        [{"name": "XXX","description":"XXX"},……]
        """
        agents=[]

        #检查目录是否存在
        if not self.agents_dir.exists():
            return agents

        #遍历所有.md文件
        for md_file in self.agents_dir.glob("*.md"):
            #解析frontmatter获取基本信息，从文件名提取Agent名称（去除后缀）
            name=md_file.stem#.stem属性返回不带扩展名的文件名
            content=md_file.read_text(encoding='utf-8')
            description="AI 助手"

            if content.startswith("---"):
                parts=content.split("---",2)
                frontmatter=parts[1]#提取frontmatter部分

                for line in frontmatter.split('\n'):
                    #查找用description开头的行
                    if line.startswith("description:"):
                        description=line.replace("description:"," ").strip().strip('"').strip("'")
                        break 
            agents.append({
                "name": name,
                "description":description[:80],
                "file": str(md_file)
                })
        return agents
    def load_agent(self,name:str)-> Optional[Dict[str,Any]]:
        #加载指定Agent
        if name in self._cache:
            return self._cache[name]
        agents_file=self.agents_dir/f"{name}.md"
        #构建完整的文件路径

        #检查文件是否存在
        if not agents_file.exists():
            return None
        content = agents_file.read_text(encoding='utf-8')

        description="AI 助手"
        body=" "#存储系统提示词正文

        if content.startswith("---"):
            parts=content.split("---",2)
            frontmatter_text=parts[1]
            body=parts[2].strip() if len(parts)> 2 else""

            # 解析 frontmatter 中的 description
            for line in frontmatter_text.split('\n'):
                if line.startswith("description:"):
                    description = line.replace("description:", "").strip().strip('"').strip("'")
                    break
        else:
            # 没有 frontmatter，整个内容就是正文
            body = content
            description = "AI 助手"  # 使用默认描述
        
        # 构建完整的 agent 数据字典
        agent = {
            "name": name,                    # Agent 名称
            "description": description,      # 描述文本
            "system_prompt": body,           # 系统提示词（用于 AI 助手的核心指令）
            "file": str(agents_file)          # 源文件路径
        }

        self._cache[name]=agent
        #存入缓存
        return agent