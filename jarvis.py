#!/usr/bin/env python3
"""
Jarvis Main Entry Point
Orchestrates startup of all components: orchestrator, workers, voice interface
"""

import argparse
import sys
import logging
import subprocess
from pathlib import Path
from typing import List
import time
import os

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [JARVIS] %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


def check_dependencies() -> bool:
    """Check if all required dependencies are installed"""
    logger.info("Checking dependencies...")
    
    try:
        import pika
        import yaml
        import numpy
        logger.info("✓ Python dependencies OK")
    except ImportError as e:
        logger.error(f"✗ Missing Python dependency: {e}")
        return False
    
    # Check RabbitMQ
    try:
        import pika
        connection = pika.BlockingConnection(
            pika.ConnectionParameters(host='localhost')
        )
        connection.close()
        logger.info("✓ RabbitMQ available")
    except Exception as e:
        logger.warning(f"✗ RabbitMQ not available: {e}")
        logger.warning("  Make sure RabbitMQ is running: rabbitmq-server")
        return False
    
    return True


def setup_rabbitmq_queues() -> bool:
    """Initialize RabbitMQ queue topology"""
    logger.info("Setting up RabbitMQ queues...")
    
    try:
        script_path = Path(__file__).parent / "rabbitmq" / "setup_queues.py"
        subprocess.run(
            ["python", str(script_path)],
            check=True,
            capture_output=True
        )
        logger.info("✓ RabbitMQ queues initialized")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"✗ Failed to setup queues: {e}")
        return False
    except Exception as e:
        logger.error(f"✗ Queue setup error: {e}")
        return False


def start_python_worker() -> subprocess.Popen:
    """Start Python worker process"""
    logger.info("Starting Python Worker...")
    
    worker_script = Path(__file__).parent / "workers" / "python" / "worker.py"
    
    try:
        process = subprocess.Popen(
            ["python", str(worker_script)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        logger.info(f"✓ Python Worker started (PID: {process.pid})")
        return process
    except Exception as e:
        logger.error(f"✗ Failed to start Python Worker: {e}")
        return None


def start_node_worker() -> subprocess.Popen:
    """Start Node.js worker process"""
    logger.info("Starting Node Worker...")
    
    worker_script = Path(__file__).parent / "workers" / "node" / "worker.js"
    
    try:
        process = subprocess.Popen(
            ["node", str(worker_script)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        logger.info(f"✓ Node Worker started (PID: {process.pid})")
        return process
    except FileNotFoundError:
        logger.warning("✗ Node.js not found. Skipping Node Worker.")
        logger.warning("  Install Node.js from https://nodejs.org")
        return None
    except Exception as e:
        logger.error(f"✗ Failed to start Node Worker: {e}")
        return None


def start_remote_worker() -> subprocess.Popen:
    """Start Remote worker process"""
    logger.info("Starting Remote Worker...")
    
    worker_script = Path(__file__).parent / "workers" / "remote" / "worker.py"
    
    try:
        process = subprocess.Popen(
            ["python", str(worker_script)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        logger.info(f"✓ Remote Worker started (PID: {process.pid})")
        return process
    except Exception as e:
        logger.warning(f"Remote Worker optional, skipping: {e}")
        return None


def start_cli_interface():
    """Start CLI interface"""
    logger.info("Starting CLI Interface...")
    
    from orchestrator.main import JarvisOrchestrator
    
    try:
        orchestrator = JarvisOrchestrator(enable_voice=False)
        logger.info("✓ Orchestrator initialized")
        orchestrator.start_cli()
    except Exception as e:
        logger.error(f"✗ CLI startup error: {e}")
        sys.exit(1)


def start_voice_interface():
    """Start voice interface"""
    logger.info("Starting Voice Interface...")
    
    from orchestrator.main import JarvisOrchestrator
    
    try:
        orchestrator = JarvisOrchestrator(enable_voice=True)
        logger.info("✓ Orchestrator initialized with voice")
        orchestrator.start_voice()
    except Exception as e:
        logger.error(f"✗ Voice startup error: {e}")
        sys.exit(1)


def start_all_workers():
    """Start all worker processes"""
    logger.info("=" * 60)
    logger.info("JARVIS - AI Assistant Platform")
    logger.info("=" * 60)
    
    workers: List[subprocess.Popen] = []
    
    # Start Python worker (required)
    python_worker = start_python_worker()
    if python_worker:
        workers.append(python_worker)
        time.sleep(1)
    else:
        logger.error("✗ Python worker failed to start")
        return False
    
    # Start Node worker (optional)
    node_worker = start_node_worker()
    if node_worker:
        workers.append(node_worker)
        time.sleep(1)
    
    # Start Remote worker (optional)
    remote_worker = start_remote_worker()
    if remote_worker:
        workers.append(remote_worker)
        time.sleep(1)
    
    logger.info("=" * 60)
    logger.info("All workers started successfully")
    logger.info("=" * 60)
    
    return workers


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Jarvis - AI Assistant for Hands-Free Computer Control'
    )
    parser.add_argument(
        '--mode',
        choices=['cli', 'voice', 'workers', 'full'],
        default='cli',
        help='Operation mode'
    )
    parser.add_argument(
        '--setup-only',
        action='store_true',
        help='Only setup RabbitMQ and exit'
    )
    parser.add_argument(
        '--no-workers',
        action='store_true',
        help='Skip starting worker processes'
    )
    
    args = parser.parse_args()
    
    # Check dependencies
    if not check_dependencies():
        logger.error("✗ Dependencies check failed")
        sys.exit(1)
    
    # Setup RabbitMQ
    if not setup_rabbitmq_queues():
        logger.error("✗ RabbitMQ setup failed")
        sys.exit(1)
    
    if args.setup_only:
        logger.info("Setup complete")
        sys.exit(0)
    
    # Start workers if not skipped
    workers = []
    if not args.no_workers and args.mode in ['workers', 'full']:
        workers = start_all_workers()
        if not workers:
            logger.error("✗ No workers started successfully")
            sys.exit(1)
    
    try:
        # Start interface based on mode
        if args.mode == 'cli' or args.mode == 'full':
            start_cli_interface()
        elif args.mode == 'voice':
            start_voice_interface()
        elif args.mode == 'workers':
            logger.info("Workers running. Press Ctrl+C to stop...")
            import signal
            signal.pause()
    
    except KeyboardInterrupt:
        logger.info("\nShutting down...")
        for worker in workers:
            try:
                worker.terminate()
                worker.wait(timeout=5)
            except:
                worker.kill()
        logger.info("Shutdown complete")
        sys.exit(0)
    
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
