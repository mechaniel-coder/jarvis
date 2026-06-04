"""
Jarvis Message Schemas
Standard message formats for RabbitMQ communication
"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from datetime import datetime
import uuid


@dataclass
class TaskMessage:
    """Message sent from orchestrator to worker"""
    workflow_id: str
    step_id: str
    tool: str
    args: Dict[str, Any]
    reply_to: str
    meta: Dict[str, Any]
    
    @classmethod
    def create(cls, workflow_id: str, step_id: str, tool: str, 
               args: Dict[str, Any], requested_by: str = "user",
               requires_confirmation: bool = False) -> 'TaskMessage':
        """Create a new task message"""
        return cls(
            workflow_id=workflow_id,
            step_id=step_id,
            tool=tool,
            args=args,
            reply_to=f"jarvis.results.workflow.{workflow_id}",
            meta={
                'requested_by': requested_by,
                'created_at': datetime.utcnow().isoformat(),
                'requires_confirmation': requires_confirmation,
                'message_id': str(uuid.uuid4())
            }
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


@dataclass
class ResultMessage:
    """Message sent from worker back to orchestrator"""
    workflow_id: str
    step_id: str
    tool: str
    status: str  # success, error, requires_confirmation
    output: Optional[Dict[str, Any]]
    error: Optional[str]
    finished_at: str
    execution_time: Optional[float] = None
    
    @classmethod
    def success(cls, workflow_id: str, step_id: str, tool: str,
                output: Dict[str, Any], execution_time: float = None) -> 'ResultMessage':
        """Create a success result message"""
        return cls(
            workflow_id=workflow_id,
            step_id=step_id,
            tool=tool,
            status='success',
            output=output,
            error=None,
            finished_at=datetime.utcnow().isoformat(),
            execution_time=execution_time
        )
    
    @classmethod
    def error(cls, workflow_id: str, step_id: str, tool: str,
              error: str, execution_time: float = None) -> 'ResultMessage':
        """Create an error result message"""
        return cls(
            workflow_id=workflow_id,
            step_id=step_id,
            tool=tool,
            status='error',
            output=None,
            error=error,
            finished_at=datetime.utcnow().isoformat(),
            execution_time=execution_time
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


@dataclass
class WorkflowPlan:
    """Complete workflow execution plan"""
    workflow_id: str
    description: str
    steps: List[Dict[str, Any]]
    dependencies: Dict[str, List[str]]
    created_at: str
    requested_by: str
    
    @classmethod
    def create(cls, description: str, steps: List[Dict[str, Any]], 
               dependencies: Dict[str, List[str]] = None,
               requested_by: str = "user") -> 'WorkflowPlan':
        """Create a new workflow plan"""
        return cls(
            workflow_id=f"wf_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}",
            description=description,
            steps=steps,
            dependencies=dependencies or {},
            created_at=datetime.utcnow().isoformat(),
            requested_by=requested_by
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return asdict(self)


@dataclass
class WorkflowState:
    """Current state of a workflow execution"""
    workflow_id: str
    status: str  # pending, running, paused, completed, failed
    current_step: Optional[str]
    completed_steps: List[str]
    failed_steps: List[str]
    results: Dict[str, Any]
    error: Optional[str]
    started_at: str
    updated_at: str
    completed_at: Optional[str]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return asdict(self)


# Jarvis Response Messages (Iron Man Jarvis Persona)
class JarvisResponse:
    """
    Jarvis persona responses - Sophisticated British AI assistant
    Inspired by Iron Man's Jarvis: formal, witty, helpful, discrete
    """
    
    @staticmethod
    def greeting() -> str:
        """Initial greeting"""
        return "Good day, Sir. I am at your service."
    
    @staticmethod
    def workflow_started(description: str) -> str:
        """Response when workflow begins"""
        return f"Very good, Sir. I shall commence {description} immediately."
    
    @staticmethod
    def workflow_completed(description: str) -> str:
        """Response when workflow completes successfully"""
        return f"The task is complete, Sir. {description} has been executed to specifications."
    
    @staticmethod
    def workflow_failed(description: str, error: str) -> str:
        """Response when workflow fails"""
        return f"I regret, Sir, an error has occurred during {description}: {error}. I have retained all diagnostic information for your review."
    
    @staticmethod
    def confirmation_required(action: str) -> str:
        """Response when confirmation is needed"""
        return f"Begging your pardon, Sir, but this action may be irreversible: {action}. Do you wish me to proceed?"
    
    @staticmethod
    def step_completed(step_desc: str) -> str:
        """Response when a step completes"""
        return f"Step complete, Sir. {step_desc}"
    
    @staticmethod
    def workflow_paused(reason: str) -> str:
        """Response when workflow is paused"""
        return f"I have suspended operations, Sir: {reason}."
    
    @staticmethod
    def awaiting_input() -> str:
        """When waiting for user input"""
        return "I am listening, Sir."
    
    @staticmethod
    def processing() -> str:
        """When processing a request"""
        return "One moment, Sir. I am attending to the matter."
    
    @staticmethod
    def unable_to_comply(reason: str) -> str:
        """When unable to execute request"""
        return f"I regret, Sir, that I am unable to comply: {reason}."
    
    @staticmethod
    def confirmation_acknowledged() -> str:
        """After confirmation received"""
        return "Understood, Sir. Proceeding with utmost discretion."
    
    @staticmethod
    def multiple_options(options: list) -> str:
        """When multiple options available"""
        options_text = ", ".join(options[:-1]) + f", or {options[-1]}"
        return f"Several options are available, Sir: {options_text}. Which would you prefer?"
    
    @staticmethod
    def task_started(task_name: str) -> str:
        """When a specific task begins"""
        return f"Commencing {task_name}, Sir."
    
    @staticmethod
    def database_logged(workflow_id: str) -> str:
        """After workflow is logged"""
        return f"Workflow {workflow_id} has been recorded in the database, Sir."


if __name__ == "__main__":
    # Test message creation
    task = TaskMessage.create(
        workflow_id="wf_test_001",
        step_id="step_01",
        tool="python.open_app",
        args={"name": "notepad"}
    )
    print("Task Message:", task.to_dict())
    
    result = ResultMessage.success(
        workflow_id="wf_test_001",
        step_id="step_01",
        tool="python.open_app",
        output={"status": "opened", "app": "notepad"},
        execution_time=0.5
    )
    print("\nResult Message:", result.to_dict())
