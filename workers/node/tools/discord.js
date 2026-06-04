/**
 * Discord Integration Tool
 * Sends messages, retrieves channel history, manages Discord interactions
 */

const { Client, GatewayIntentBits, ChannelType } = require('discord.js');
const fs = require('fs');
const path = require('path');

let client = null;
let isInitialized = false;

/**
 * Initialize Discord client if not already done
 */
async function initializeClient() {
  if (isInitialized) return client;
  
  const token = process.env.DISCORD_TOKEN;
  if (!token) {
    throw new Error('DISCORD_TOKEN environment variable not set');
  }
  
  client = new Client({
    intents: [
      GatewayIntentBits.Guilds,
      GatewayIntentBits.GuildMessages,
      GatewayIntentBits.DirectMessages,
      GatewayIntentBits.MessageContent
    ]
  });
  
  await client.login(token);
  isInitialized = true;
  console.log('[Discord] Client initialized');
  
  return client;
}

/**
 * Send message to Discord channel
 * @param {Object} args - { channel_id, message, embed_data }
 */
async function send_message(args) {
  const { channel_id, message, embed_data } = args;
  
  if (!channel_id || !message) {
    throw new Error('channel_id and message are required');
  }
  
  const client = await initializeClient();
  
  try {
    const channel = await client.channels.fetch(channel_id);
    
    if (!channel || !channel.isTextBased()) {
      throw new Error('Invalid or non-text channel');
    }
    
    let msgObj = { content: message };
    
    if (embed_data) {
      msgObj.embeds = [embed_data];
    }
    
    const sentMsg = await channel.send(msgObj);
    
    return {
      success: true,
      message_id: sentMsg.id,
      timestamp: sentMsg.createdTimestamp,
      content: sentMsg.content
    };
    
  } catch (error) {
    throw new Error(`Failed to send Discord message: ${error.message}`);
  }
}

/**
 * Get channel message history
 * @param {Object} args - { channel_id, limit, before_id }
 */
async function get_channel_history(args) {
  const { channel_id, limit = 50, before_id = null } = args;
  
  if (!channel_id) {
    throw new Error('channel_id is required');
  }
  
  const client = await initializeClient();
  
  try {
    const channel = await client.channels.fetch(channel_id);
    
    if (!channel || !channel.isTextBased()) {
      throw new Error('Invalid or non-text channel');
    }
    
    const options = { limit };
    if (before_id) options.before = before_id;
    
    const messages = await channel.messages.fetch(options);
    
    return {
      success: true,
      count: messages.size,
      messages: messages.map(msg => ({
        id: msg.id,
        author: msg.author.username,
        content: msg.content,
        timestamp: msg.createdTimestamp,
        reactions: msg.reactions.cache.map(r => ({ emoji: r.emoji.name, count: r.count }))
      }))
    };
    
  } catch (error) {
    throw new Error(`Failed to fetch Discord history: ${error.message}`);
  }
}

/**
 * Send direct message to user
 * @param {Object} args - { user_id, message }
 */
async function send_dm(args) {
  const { user_id, message } = args;
  
  if (!user_id || !message) {
    throw new Error('user_id and message are required');
  }
  
  const client = await initializeClient();
  
  try {
    const user = await client.users.fetch(user_id);
    const dm = await user.createDM();
    const sentMsg = await dm.send(message);
    
    return {
      success: true,
      message_id: sentMsg.id,
      recipient: user.username,
      timestamp: sentMsg.createdTimestamp
    };
    
  } catch (error) {
    throw new Error(`Failed to send Discord DM: ${error.message}`);
  }
}

/**
 * List all guilds (servers) the bot is in
 */
async function list_guilds(args) {
  const client = await initializeClient();
  
  try {
    const guilds = await client.guilds.fetch();
    
    return {
      success: true,
      count: guilds.size,
      guilds: guilds.map(guild => ({
        id: guild.id,
        name: guild.name,
        member_count: guild.memberCount,
        icon: guild.iconURL()
      }))
    };
    
  } catch (error) {
    throw new Error(`Failed to fetch Discord guilds: ${error.message}`);
  }
}

module.exports = {
  send_message,
  get_channel_history,
  send_dm,
  list_guilds
};
