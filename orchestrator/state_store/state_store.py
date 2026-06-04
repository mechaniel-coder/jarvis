"""
Jarvis State Store
Manages workflow state persistence using SQLite
"""
import sqlite3
import json
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime
from orchestrator.schemas import WorkflowState


class StateStore:
    """Persistent state storage for workflows"""
    
    def __init__(self, db_path: str = "state/jarvis.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()
        
    def init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Workflows table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workflows (
                workflow_id TEXT PRIMARY KEY,
                description TEXT,
                status TEXT,
                current_step TEXT,
                error TEXT,
                requested_by TEXT,
                started_at TEXT,
                updated_at TEXT,
                completed_at TEXT
            )
        """)
        
        # Steps table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workflow_steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workflow_id TEXT,
                step_id TEXT,
                tool TEXT,
                args TEXT,
                status TEXT,
                output TEXT,
                error TEXT,
                started_at TEXT,
                finished_at TEXT,
                execution_time REAL,
                FOREIGN KEY (workflow_id) REFERENCES workflows(workflow_id)
            )
        """)
        
        # Logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workflow_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workflow_id TEXT,
                timestamp TEXT,
                level TEXT,
                message TEXT,
                FOREIGN KEY (workflow_id) REFERENCES workflows(workflow_id)
            )
        """)
        
        conn.commit()
        conn.close()
        print("[Jarvis] State store initialized")
        
    def create_workflow(self, workflow_id: str, description: str, 
                       requested_by: str = "user") -> None:
        """Create a new workflow record"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        now = datetime.utcnow().isoformat()
        cursor.execute("""
            INSERT INTO workflows 
            (workflow_id, description, status, requested_by, started_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (workflow_id, description, 'pending', requested_by, now, now))
        
        conn.commit()
        conn.close()
        
    def update_workflow_status(self, workflow_id: str, status: str,
                               current_step: Optional[str] = None,
                               error: Optional[str] = None) -> None:
        """Update workflow status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        now = datetime.utcnow().isoformat()
        completed_at = now if status in ['completed', 'failed'] else None
        
        cursor.execute("""
            UPDATE workflows 
            SET status = ?, current_step = ?, error = ?, 
                updated_at = ?, completed_at = ?
            WHERE workflow_id = ?
        """, (status, current_step, error, now, completed_at, workflow_id))
        
        conn.commit()
        conn.close()
        
    def add_step(self, workflow_id: str, step_id: str, tool: str,
                 args: Dict[str, Any]) -> None:
        """Add a step to workflow"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO workflow_steps
            (workflow_id, step_id, tool, args, status, started_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (workflow_id, step_id, tool, json.dumps(args), 
              'pending', datetime.utcnow().isoformat()))
        
        conn.commit()
        conn.close()
        
    def update_step(self, workflow_id: str, step_id: str, status: str,
                   output: Optional[Dict[str, Any]] = None,
                   error: Optional[str] = None,
                   execution_time: Optional[float] = None) -> None:
        """Update step status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        finished_at = datetime.utcnow().isoformat() if status in ['success', 'error'] else None
        
        cursor.execute("""
            UPDATE workflow_steps
            SET status = ?, output = ?, error = ?, 
                finished_at = ?, execution_time = ?
            WHERE workflow_id = ? AND step_id = ?
        """, (status, json.dumps(output) if output else None, error,
              finished_at, execution_time, workflow_id, step_id))
        
        conn.commit()
        conn.close()
        
    def get_workflow(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve workflow state"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM workflows WHERE workflow_id = ?
        """, (workflow_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
        
    def get_workflow_steps(self, workflow_id: str) -> List[Dict[str, Any]]:
        """Get all steps for a workflow"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM workflow_steps 
            WHERE workflow_id = ?
            ORDER BY id
        """, (workflow_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
        
    def log_message(self, workflow_id: str, level: str, message: str) -> None:
        """Add a log entry"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO workflow_logs (workflow_id, timestamp, level, message)
            VALUES (?, ?, ?, ?)
        """, (workflow_id, datetime.utcnow().isoformat(), level, message))
        
        conn.commit()
        conn.close()
        
    def get_logs(self, workflow_id: str) -> List[Dict[str, Any]]:
        """Get all logs for a workflow"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM workflow_logs 
            WHERE workflow_id = ?
            ORDER BY timestamp
        """, (workflow_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]


if __name__ == "__main__":
    # Test state store
    store = StateStore()
    
    workflow_id = "wf_test_001"
    store.create_workflow(workflow_id, "Test workflow")
    store.add_step(workflow_id, "step_01", "python.open_app", {"name": "notepad"})
    store.update_workflow_status(workflow_id, "running", "step_01")
    store.update_step(workflow_id, "step_01", "success", {"result": "opened"}, execution_time=0.5)
    store.update_workflow_status(workflow_id, "completed")
    
    print("Workflow:", store.get_workflow(workflow_id))
    print("Steps:", store.get_workflow_steps(workflow_id))
