/**
 * Node.js Worker for Jarvis
 * Processes application integration tasks (Discord, Chrome, GitHub, Spotify)
 * Listens to tools.node.* queues and publishes results back
 */

const amqp = require('amqplib');
const yaml = require('js-yaml');
const fs = require('fs');
const path = require('path');
const { v4: uuidv4 } = require('uuid');

class NodeWorker {
  constructor() {
    this.connection = null;
    this.channel = null;
    this.tools = {};
    this.config = {};
    this.workerId = `node-worker-${uuidv4().substring(0, 8)}`;
  }

  /**
   * Initialize worker: load config, connect to RabbitMQ, load tools
   */
  async initialize() {
    console.log(`[${this.workerId}] Initializing Node Worker...`);
    
    try {
      // Load configuration
      const configPath = path.join(__dirname, '../../config/jarvis.yaml');
      const configContent = fs.readFileSync(configPath, 'utf8');
      this.config = yaml.load(configContent);
      
      // Connect to RabbitMQ
      const rabbitUrl = process.env.RABBITMQ_URL || 'amqp://guest:guest@localhost:5672';
      this.connection = await amqp.connect(rabbitUrl);
      this.channel = await this.connection.createChannel();
      
      console.log(`[${this.workerId}] Connected to RabbitMQ`);
      
      // Load tool modules dynamically
      await this.loadTools();
      
      // Subscribe to node worker queues
      await this.subscribeToQueues();
      
      console.log(`[${this.workerId}] Ready to process tasks`);
    } catch (error) {
      console.error(`[${this.workerId}] Initialization error:`, error);
      process.exit(1);
    }
  }

  /**
   * Dynamically load tool modules from tools directory
   */
  async loadTools() {
    const toolsDir = path.join(__dirname, 'tools');
    const files = fs.readdirSync(toolsDir).filter(f => f.endsWith('.js'));
    
    for (const file of files) {
      const toolName = file.replace('.js', '');
      try {
        const toolModule = require(path.join(toolsDir, file));
        this.tools[toolName] = toolModule;
        console.log(`[${this.workerId}] Loaded tool: ${toolName}`);
      } catch (error) {
        console.error(`[${this.workerId}] Failed to load tool ${toolName}:`, error.message);
      }
    }
  }

  /**
   * Subscribe to all node worker queues
   */
  async subscribeToQueues() {
    // Define which queues this worker handles
    const queues = [
      'tools.node.discord.send_message',
      'tools.node.discord.get_channel_history',
      'tools.node.chrome.open_url',
      'tools.node.chrome.click_element',
      'tools.node.chrome.fill_form',
      'tools.node.chrome.screenshot',
      'tools.node.github.create_issue',
      'tools.node.github.list_repos',
      'tools.node.github.merge_pr',
      'tools.node.spotify.play_track',
      'tools.node.spotify.get_current_track',
      'tools.node.spotify.create_playlist'
    ];
    
    for (const queueName of queues) {
      try {
        await this.channel.assertQueue(queueName, { durable: true });
        await this.channel.prefetch(1); // Process one task at a time
        await this.channel.consume(queueName, (msg) => this.processTask(msg), { noAck: false });
        console.log(`[${this.workerId}] Subscribed to ${queueName}`);
      } catch (error) {
        console.error(`[${this.workerId}] Failed to subscribe to ${queueName}:`, error.message);
      }
    }
  }

  /**
   * Process incoming task from RabbitMQ
   */
  async processTask(msg) {
    if (!msg) return;
    
    try {
      const taskData = JSON.parse(msg.content.toString());
      const { workflow_id, step_id, tool, args, reply_to } = taskData;
      
      console.log(`[${this.workerId}] Processing task: ${tool} (workflow: ${workflow_id})`);
      
      // Extract tool name and function
      const [, toolCategory, ...rest] = tool.split('.');
      const toolName = rest[0];
      const functionName = rest[1] || 'default';
      
      // Execute tool
      let result;
      if (this.tools[toolName]) {
        result = await this.tools[toolName][functionName](args);
      } else {
        throw new Error(`Tool not found: ${toolName}`);
      }
      
      // Send success result
      const resultMsg = {
        workflow_id,
        step_id,
        tool,
        status: 'success',
        output: result,
        timestamp: new Date().toISOString(),
        worker_id: this.workerId
      };
      
      await this.sendResult(resultMsg, reply_to || 'orchestrator.results');
      this.channel.ack(msg);
      
    } catch (error) {
      console.error(`[${this.workerId}] Task error:`, error);
      
      const taskData = JSON.parse(msg.content.toString());
      const errorMsg = {
        workflow_id: taskData.workflow_id,
        step_id: taskData.step_id,
        tool: taskData.tool,
        status: 'error',
        error: error.message,
        timestamp: new Date().toISOString(),
        worker_id: this.workerId
      };
      
      await this.sendResult(errorMsg, taskData.reply_to || 'orchestrator.results');
      this.channel.ack(msg);
    }
  }

  /**
   * Send result back to orchestrator
   */
  async sendResult(resultMsg, queue) {
    try {
      await this.channel.assertQueue(queue, { durable: true });
      this.channel.sendToQueue(queue, Buffer.from(JSON.stringify(resultMsg)));
    } catch (error) {
      console.error(`[${this.workerId}] Failed to send result:`, error.message);
    }
  }

  /**
   * Graceful shutdown
   */
  async shutdown() {
    console.log(`[${this.workerId}] Shutting down...`);
    if (this.channel) await this.channel.close();
    if (this.connection) await this.connection.close();
    process.exit(0);
  }
}

// Main execution
const worker = new NodeWorker();

// Handle graceful shutdown
process.on('SIGINT', () => worker.shutdown());
process.on('SIGTERM', () => worker.shutdown());

// Initialize and start
worker.initialize().catch(error => {
  console.error('Fatal error:', error);
  process.exit(1);
});
