"""
Jarvis Planner
Converts semantic actions into concrete tool invocations with dependencies
"""
from typing import List, Dict, Any, Set
from orchestrator.registry.tools_registry import ToolRegistry


class Planner:
    """Maps semantic actions to concrete tools"""
    
    def __init__(self, registry: ToolRegistry):
        self.registry = registry
        
    def plan(self, actions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Convert semantic actions into concrete tool execution plan
        
        Returns:
        {
            "steps": [
                {
                    "step_id": "step_01",
                    "tool": "python.open_app",
                    "args": {"name": "notepad"},
                    "queue": "tools.python.open_app",
                    "requires_confirmation": false
                }
            ],
            "dependencies": {
                "step_02": ["step_01"],  # step_02 depends on step_01
            }
        }
        """
        steps = []
        dependencies = {}
        
        for idx, action in enumerate(actions):
            step_id = f"step_{idx+1:02d}"
            
            # Map semantic action to concrete tool
            tool_mapping = self._map_action_to_tool(action)
            
            if tool_mapping:
                tool_name = tool_mapping['tool']
                tool_config = self.registry.get_tool(tool_name)
                
                if tool_config:
                    step = {
                        'step_id': step_id,
                        'tool': tool_name,
                        'args': tool_mapping['args'],
                        'queue': tool_config['queue'],
                        'requires_confirmation': tool_config.get('requires_confirmation', False),
                        'description': action.get('description', tool_name)
                    }
                    steps.append(step)
                    
                    # Determine dependencies
                    deps = self._determine_dependencies(action, idx, actions)
                    if deps:
                        dependencies[step_id] = deps
        
        return {
            'steps': steps,
            'dependencies': dependencies
        }
        
    def _map_action_to_tool(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """Map semantic action to concrete tool"""
        action_name = action.get('action', '')
        target = action.get('target', '')
        args = action.get('args', {})
        
        # Direct mappings
        tool_map = {
            'open_app': f'{target}.open_app',
            'close_app': f'{target}.close_app',
            'run_command': f'{target}.run_command',
            'read_file': f'{target}.read_file',
            'write_file': f'{target}.write_file',
            'delete_file': f'{target}.delete_file',
            'list_files': f'{target}.list_files',
            'move_file': f'{target}.move_file',
            'type_text': f'{target}.type_text',
            'press_key': f'{target}.press_key',
            'click_mouse': f'{target}.click_mouse',
            'discord_send_message': 'node.discord_send_message',
            'chrome_open': 'node.chrome_open',
            'chrome_scrape': 'node.chrome_scrape',
            'github_clone': 'node.github_clone',
            'github_create_repo': 'node.github_create_repo',
            'ssh_run': 'remote.ssh_run',
            'docker_restart': 'remote.docker_restart',
            'ec2_start': 'remote.ec2_start'
        }
        
        tool_name = tool_map.get(action_name)
        if not tool_name:
            print(f"[Jarvis] Warning: Unknown action '{action_name}'")
            return None
            
        return {
            'tool': tool_name,
            'args': args
        }
        
    def _determine_dependencies(self, action: Dict[str, Any], 
                                current_idx: int, 
                                all_actions: List[Dict[str, Any]]) -> List[str]:
        """
        Determine which previous steps this action depends on
        Returns list of step_ids
        """
        dependencies = []
        
        # Simple heuristic: file operations depend on previous file operations
        # Remote operations may depend on local preparations
        # Sequential by default unless marked as parallel
        
        action_type = action.get('action', '')
        
        # Check if action needs results from previous steps
        if current_idx > 0:
            prev_action = all_actions[current_idx - 1]
            
            # File operations are sequential within same directory
            if action_type in ['read_file', 'write_file', 'delete_file', 'move_file']:
                if prev_action.get('action') in ['write_file', 'create_folder', 'move_file']:
                    dependencies.append(f"step_{current_idx:02d}")
                    
            # Remote operations depend on local preparations
            if action.get('target') == 'remote':
                if prev_action.get('target') in ['python', 'node']:
                    dependencies.append(f"step_{current_idx:02d}")
                    
            # Discord notifications typically come last
            if action_type == 'discord_send_message':
                # Depends on all previous steps
                dependencies.append(f"step_{current_idx:02d}")
        
        return dependencies
        
    def get_parallel_groups(self, steps: List[Dict[str, Any]], 
                           dependencies: Dict[str, List[str]]) -> Dict[str, List[str]]:
        """
        Group steps that can run in parallel
        Returns: {"group_1": ["step_01", "step_02"], "group_2": ["step_03"]}
        """
        groups = {}
        assigned = set()
        group_num = 1
        
        for step in steps:
            step_id = step['step_id']
            if step_id in assigned:
                continue
                
            # Find all steps with same dependencies
            step_deps = set(dependencies.get(step_id, []))
            parallel_group = [step_id]
            
            for other_step in steps:
                other_id = other_step['step_id']
                if other_id != step_id and other_id not in assigned:
                    other_deps = set(dependencies.get(other_id, []))
                    if step_deps == other_deps:
                        parallel_group.append(other_id)
                        
            group_key = f"group_{group_num}"
            groups[group_key] = parallel_group
            assigned.update(parallel_group)
            group_num += 1
            
        return groups


if __name__ == "__main__":
    # Test planner
    from orchestrator.registry.tools_registry import ToolRegistry
    
    registry = ToolRegistry()
    planner = Planner(registry)
    
    # Test semantic actions
    actions = [
        {
            "action": "open_app",
            "target": "python",
            "args": {"name": "notepad"},
            "description": "Open Notepad"
        },
        {
            "action": "type_text",
            "target": "python",
            "args": {"text": "Hello from Jarvis!"},
            "description": "Type greeting"
        }
    ]
    
    plan = planner.plan(actions)
    print("Execution Plan:")
    print(f"Steps: {len(plan['steps'])}")
    for step in plan['steps']:
        print(f"  {step['step_id']}: {step['tool']} -> {step['queue']}")
    print(f"\nDependencies: {plan['dependencies']}")
