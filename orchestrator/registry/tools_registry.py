"""
Jarvis Tool Registry
Loads and manages tool definitions from tools.yaml
"""
import yaml
from pathlib import Path
from typing import Dict, Any, Optional


class ToolRegistry:
    """Central registry for all Jarvis tools"""
    
    def __init__(self, config_path: str = "config/tools.yaml"):
        self.config_path = Path(config_path)
        self.tools: Dict[str, Dict[str, Any]] = {}
        self.load_tools()
        
    def load_tools(self):
        """Load tool definitions from YAML configuration"""
        with open(self.config_path, 'r') as f:
            config = yaml.safe_load(f)
            
        # Flatten the tool structure
        for worker_type in ['python', 'node', 'remote']:
            if worker_type in config:
                for tool_name, tool_config in config[worker_type].items():
                    full_name = f"{worker_type}.{tool_name}"
                    self.tools[full_name] = {
                        'worker_type': worker_type,
                        'name': tool_name,
                        **tool_config
                    }
                    
        print(f"[Jarvis] Loaded {len(self.tools)} tools from registry")
        
    def get_tool(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """Get tool configuration by name"""
        return self.tools.get(tool_name)
        
    def get_tools_by_worker(self, worker_type: str) -> Dict[str, Dict[str, Any]]:
        """Get all tools for a specific worker type"""
        return {
            name: tool 
            for name, tool in self.tools.items() 
            if tool['worker_type'] == worker_type
        }
        
    def get_queue_for_tool(self, tool_name: str) -> Optional[str]:
        """Get RabbitMQ queue name for a tool"""
        tool = self.get_tool(tool_name)
        return tool['queue'] if tool else None
        
    def requires_confirmation(self, tool_name: str) -> bool:
        """Check if tool requires user confirmation"""
        tool = self.get_tool(tool_name)
        return tool.get('requires_confirmation', False) if tool else False
        
    def list_all_tools(self) -> list:
        """List all available tool names"""
        return list(self.tools.keys())
        
    def get_tool_description(self, tool_name: str) -> str:
        """Get human-readable description of a tool"""
        tool = self.get_tool(tool_name)
        return tool.get('description', 'No description') if tool else 'Unknown tool'


if __name__ == "__main__":
    # Test the registry
    registry = ToolRegistry()
    print(f"\nAvailable tools: {len(registry.list_all_tools())}")
    print("\nPython tools:")
    for tool in registry.get_tools_by_worker('python'):
        print(f"  - {tool}")
