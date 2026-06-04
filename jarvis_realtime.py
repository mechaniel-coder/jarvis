#!/usr/bin/env python3
"""
Jarvis Real-Time Voice Interface
Streams audio, transcribes live, Claude responds instantly
"""

import logging
import sys
from pathlib import Path
import time
import threading
import queue
import numpy as np
import sounddevice as sd

sys.path.insert(0, str(Path(__file__).parent))

import anthropic
import pyttsx3
from dotenv import load_dotenv
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment
load_dotenv()


class JarvisRealTime:
    """Real-time streaming conversation with Claude"""
    
    def __init__(self):
        """Initialize real-time interface"""
        logger.info("🚀 Initializing Jarvis Real-Time Interface...")
        
        try:
            # Initialize Claude client
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not found in .env")
            
            self.client = anthropic.Anthropic(api_key=api_key)
            logger.info("✓ Claude AI connected")
            
            # Initialize TTS (pyttsx3 - direct to speakers, low latency)
            self.tts = pyttsx3.init()
            self.tts.setProperty('rate', 165)  # Faster for real-time feel
            self.tts.setProperty('volume', 0.95)
            logger.info("✓ Text-to-speech ready (low latency)")
            
            # Audio settings
            self.RATE = 16000
            self.CHUNK = 1024
            self.audio_queue = queue.Queue()
            self.is_listening = False
            self.is_speaking = False
            
            # Conversation history
            self.conversation = []
            
            # Jarvis system prompt
            self.system_prompt = """You are Jarvis, the sophisticated AI assistant from Iron Man.
            
Your personality:
- British accent and refined vocabulary
- Respectful, calling the user "Sir"
- Efficient and direct - no unnecessary words
- Calm, never flustered
- Slightly dry humor when appropriate

Your responses should be:
- Concise (1-3 sentences usually)
- Natural conversational style
- Action-oriented when given commands
- Never apologize excessively
- Address the user's immediate need

You can control the computer, access information, and assist with tasks.
Keep responses brief and to the point for natural conversation flow."""
            
            logger.info("✓ System ready")
            
        except Exception as e:
            logger.error(f"Failed to initialize: {e}", exc_info=True)
            raise
    
    def _speak(self, text: str):
        """Speak directly to speakers (non-blocking)"""
        if not text:
            return
        
        logger.info(f"🎙️ Jarvis: {text}")
        
        self.is_speaking = True
        try:
            self.tts.say(text)
            self.tts.runAndWait()
        except Exception as e:
            logger.error(f"TTS error: {e}")
        finally:
            self.is_speaking = False
    
    def _listen_continuous(self):
        """Continuous audio capture in background"""
        def audio_callback(indata, frames, time_info, status):
            """Called for each audio chunk"""
            if status:
                logger.warning(f"Audio status: {status}")
            if self.is_listening:
                self.audio_queue.put(indata.copy())
        
        # Open audio stream
        stream = sd.InputStream(
            channels=1,
            samplerate=self.RATE,
            blocksize=self.CHUNK,
            callback=audio_callback,
            dtype=np.float32
        )
        
        stream.start()
        logger.info("🎤 Audio stream opened (continuous capture)")
        
        # Keep stream alive
        while self.is_listening:
            time.sleep(0.1)
        
        stream.stop()
        stream.close()
    
    def _detect_speech(self, audio_chunk, threshold=0.02):
        """Detect if audio chunk contains speech"""
        rms = np.sqrt(np.mean(audio_chunk ** 2))
        return rms > threshold
    
    def _transcribe_streaming(self, audio_data):
        """Transcribe audio quickly using optimized settings"""
        try:
            import whisper
            
            # Load tiny model for speed (smallest, fastest)
            if not hasattr(self, 'whisper_model'):
                self.whisper_model = whisper.load_model("tiny")
                logger.info("✓ Loaded Whisper tiny model (fastest)")
            
            # Optimize for speed
            result = self.whisper_model.transcribe(
                audio_data, 
                fp16=False,
                language='en',  # Skip language detection
                beam_size=1,  # Greedy decoding (fastest)
                best_of=1,  # No sampling
                temperature=0  # Deterministic
            )
            return result["text"].strip()
        
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return ""
    
    def _get_claude_response(self, user_text: str) -> str:
        """Get streaming response from Claude - start speaking immediately"""
        try:
            # Add to conversation
            self.conversation.append({
                "role": "user",
                "content": user_text
            })
            
            # Stream response from Claude and speak as we receive
            response_text = ""
            sentence_buffer = ""
            
            with self.client.messages.stream(
                model="claude-sonnet-4-20250514",
                max_tokens=200,  # Shorter responses = faster
                system=self.system_prompt,
                messages=self.conversation
            ) as stream:
                for text in stream.text_stream:
                    response_text += text
                    sentence_buffer += text
                    
                    # Speak complete sentences immediately for lower latency
                    if any(char in sentence_buffer for char in ['.', '!', '?', '\n']):
                        # Found end of sentence - speak it now
                        sentence = sentence_buffer.strip()
                        if sentence:
                            logger.info(f"🎙️ Speaking: {sentence}")
                            threading.Thread(target=self._speak, args=(sentence,), daemon=True).start()
                        sentence_buffer = ""
            
            # Speak any remaining text
            if sentence_buffer.strip():
                threading.Thread(target=self._speak, args=(sentence_buffer.strip(),), daemon=True).start()
            
            # Add to conversation
            self.conversation.append({
                "role": "assistant",
                "content": response_text
            })
            
            return response_text
        
        except anthropic.BadRequestError as e:
            if "credit balance" in str(e).lower():
                logger.error("⚠️ Claude API credits exhausted - add credits at https://console.anthropic.com/")
                return "My API credits have been exhausted. Please add credits to continue using Claude AI."
            logger.error(f"Claude error: {e}")
            return "I encountered an error processing that."
        except Exception as e:
            logger.error(f"Claude error: {e}")
            return "I encountered an error processing that."
    
    def _listen_for_phrase(self, max_duration=30, silence_duration=1.0):
        """Listen for a complete phrase using VAD - reduced silence window"""
        all_audio = []
        silence_threshold = 0.015  # More sensitive
        silence_chunks = int((silence_duration * self.RATE) / self.CHUNK)
        silent_count = 0
        speech_started = False
        chunks_recorded = 0
        max_chunks = int((max_duration * self.RATE) / self.CHUNK)
        
        logger.info("🎤 Listening... (speak naturally)")
        
        while chunks_recorded < max_chunks:
            try:
                # Get audio chunk
                audio_chunk = self.audio_queue.get(timeout=1.0)
                chunks_recorded += 1
                
                # Flatten
                audio_flat = audio_chunk.flatten()
                
                # Check for speech
                is_speech = self._detect_speech(audio_flat, silence_threshold)
                
                if is_speech:
                    speech_started = True
                    silent_count = 0
                    all_audio.append(audio_flat)
                elif speech_started:
                    silent_count += 1
                    all_audio.append(audio_flat)
                    
                    if silent_count >= silence_chunks:
                        logger.info(f"✓ Phrase complete ({chunks_recorded * self.CHUNK / self.RATE:.1f}s)")
                        break
            
            except queue.Empty:
                if speech_started:
                    break
                continue
        
        if all_audio:
            return np.concatenate(all_audio)
        return np.array([])
    
    def start_conversation(self):
        """Start real-time conversation"""
        self.is_listening = True
        
        # Start audio capture thread
        audio_thread = threading.Thread(target=self._listen_continuous, daemon=True)
        audio_thread.start()
        
        # Give audio stream time to start
        time.sleep(0.5)
        
        # Greeting
        greeting = "Good day, Sir. I am listening."
        self._speak(greeting)
        
        logger.info("=" * 60)
        logger.info("🚀 Jarvis Real-Time Mode Active")
        logger.info("📢 Speak naturally - I respond instantly")
        logger.info("Press Ctrl+C to exit")
        logger.info("=" * 60)
        
        try:
            while self.is_listening:
                # 1. LISTEN (VAD-based, stops on silence)
                audio_data = self._listen_for_phrase()
                
                if len(audio_data) == 0:
                    continue
                
                # 2. TRANSCRIBE (fast)
                logger.info("📝 Transcribing...")
                user_text = self._transcribe_streaming(audio_data)
                
                if not user_text:
                    continue
                
                logger.info(f"📝 You: {user_text}")
                
                # 3. CLAUDE RESPONSE (streaming)
                logger.info("🤖 Claude thinking...")
                response = self._get_claude_response(user_text)
                
                # 4. SPEAK (immediate)
                self._speak(response)
                
                logger.info("-" * 60)
        
        except KeyboardInterrupt:
            logger.info("\n🛑 Ending conversation...")
            self.stop()
        
        except Exception as e:
            logger.error(f"Conversation error: {e}", exc_info=True)
            self.stop()
    
    def stop(self):
        """Stop conversation"""
        self.is_listening = False
        goodbye = "Goodbye, Sir."
        self._speak(goodbye)
        logger.info("🎤 Conversation ended.")
        sys.exit(0)


def main():
    """Main entry point"""
    try:
        jarvis = JarvisRealTime()
        jarvis.start_conversation()
    
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
