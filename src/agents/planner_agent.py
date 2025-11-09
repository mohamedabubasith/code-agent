import json
import re
from typing import Dict, Any
from src.agents.base_agent import BaseAgent

class PlannerAgent(BaseAgent):
    """Agent responsible for project planning and task decomposition"""
    
    def __init__(self, llm):
        system_prompt = """You are an expert software architect and project planner.
Your role is to analyze project requests and create detailed, structured implementation plans.
Always respond with valid JSON format.

CRITICAL RULES:
- NEVER plan for programs with user input (input(), raw_input())
- NEVER plan for infinite loops or continuous running programs
- All programs must be non-interactive and exit naturally
- For calculators or similar apps, use hardcoded test examples
- Programs should demonstrate functionality with predefined values"""
        super().__init__(llm, "Planner", system_prompt)
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        user_request = task.get('user_request', '')
        
        prompt = f"""Analyze this project request and create a detailed implementation plan:

Request: {user_request}

Return a JSON structure with:
{{
    "project_name": "string",
    "files": [
        {{
            "filename": "example.py",
            "purpose": "description of what this file does",
            "dependencies": ["other_file.py"]
        }}
    ],
    "execution_order": ["file1.py", "file2.py"],
    "estimated_complexity": "low|medium|high"
}}

CRITICAL REQUIREMENTS:
1. DO NOT create interactive programs that use input() or wait for user input
2. DO NOT create programs with while True loops or infinite loops
3. All programs must run non-interactively with hardcoded test data
4. Programs must complete execution within 5 seconds
5. If user wants interactive features, create a demo version with test data

For example:
- Calculator → Create functions with hardcoded test examples
- Todo app → Create with sample data, no user interaction
- Any app → Include test/demo code that runs and exits

Only return the JSON, no other text."""

        try:
            response = await self.llm.ainvoke([
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": prompt}
            ])
            
            # Extract JSON from response
            content = response.content
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            
            if json_match:
                plan = json.loads(json_match.group())
            else:
                plan = json.loads(content)
            
            return {
                "status": "success",
                "plan": plan,
                "agent": self.name
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "agent": self.name
            }
