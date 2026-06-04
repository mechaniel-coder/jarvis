#!/usr/bin/env python3
"""
Jarvis NPU Complete Mode
- Local AI on CPU/NPU (100% free, offline)
- Voice input/output
- Text input/output
- All components aligned and tested
"""

import logging
import sys
import os
from pathlib import Path
import time
from datetime import datetime

# Setup path
sys.path.insert(0, str(Path(__file__).parent))

# Setup logging - consistent with other modules
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [JARVIS] %(levelname)s: %(message)s'
)
logger = logging.getLogger('JARVIS')

# Load environment
from dotenv import load_dotenv
load_dotenv()


class JarvisNPUComplete:
    """Complete Jarvis implementation using local LLM on CPU/NPU"""
    
    def __init__(self):
        """Initialize Jarvis NPU Complete"""
        logger.info("🧠 Initializing Jarvis NPU Complete Mode...")
        
        self.voice_enabled = False
        self.conversation_history = []
        
        try:
            # Initialize TTS (always works)
            self._init_tts()
            logger.info("✓ Text-to-speech ready")
            
            # Try to initialize voice input
            if self._try_init_voice():
                self.voice_enabled = True
                logger.info("✓ Voice input ready")
            else:
                logger.warning("⚠ Voice input unavailable - text mode only")
            
            # Initialize local LLM
            self._init_llm()
            
            logger.info("🧠 Jarvis NPU Complete Ready!")
            
        except Exception as e:
            logger.error(f"Fatal initialization error: {e}", exc_info=True)
            raise
    
    def _init_tts(self):
        """Initialize text-to-speech"""
        try:
            import pyttsx3
            self.tts_engine = pyttsx3.init()
            self.tts_engine.setProperty('rate', 165)
            self.tts_engine.setProperty('volume', 0.95)
            logger.info("TTS engine initialized (pyttsx3)")
        except Exception as e:
            logger.error(f"TTS init failed: {e}")
            raise
    
    def _try_init_voice(self) -> bool:
        """Try to initialize voice input"""
        try:
            import sounddevice as sd
            import whisper
            import numpy as np
            
            # Check microphone
            devices = sd.query_devices()
            logger.info(f"Microphone check: {len(devices)} device(s) found")
            
            # Load Whisper (tiny for speed)
            logger.info("Loading Whisper STT model...")
            self.whisper_model = whisper.load_model("tiny")
            self.sounddevice = sd
            self.numpy = np
            
            logger.info("Voice input initialized")
            return True
        
        except Exception as e:
            logger.warning(f"Voice init failed: {e}")
            return False
    
    def _init_llm(self):
        """Initialize local LLM"""
        try:
            from transformers import pipeline
            
            logger.info("Loading local LLM (distilgpt2)...")
            self.llm = pipeline(
                "text-generation",
                model="distilgpt2",
                device=-1  # CPU
            )
            logger.info("✓ Local LLM ready")
            self.llm_ready = True
        
        except Exception as e:
            logger.warning(f"LLM failed to load: {e}")
            logger.info("Will use keyword responses only")
            self.llm = None
            self.llm_ready = False
    
    def _speak(self, text: str):
        """Speak text"""
        if not text or not text.strip():
            return
        
        try:
            self.tts_engine.say(text)
            self.tts_engine.runAndWait()
        except Exception as e:
            logger.error(f"TTS error: {e}")
    
    def _get_voice_input(self, max_duration=5) -> str:
        """Get voice input with streaming to avoid memory issues"""
        if not self.voice_enabled:
            return None
        
        try:
            logger.info("🎤 Listening (speak clearly)...")
            
            # Record with streaming chunks
            sample_rate = 16000
            chunk_duration = 0.5  # 500ms chunks
            num_chunks = int(max_duration / chunk_duration)
            chunk_size = int(sample_rate * chunk_duration)
            
            audio_chunks = []
            
            # Create input stream
            stream = self.sounddevice.InputStream(
                channels=1,
                samplerate=sample_rate,
                dtype=self.numpy.float32,
                blocksize=chunk_size,
                device=1  # Intel Smart Sound
            )
            
            with stream:
                logger.info("🔴 Recording...")
                for i in range(num_chunks):
                    data, _ = stream.read(chunk_size)
                    audio_chunks.append(data.flatten())
                    
                    # Simple VAD
                    rms = self.numpy.sqrt(self.numpy.mean(data ** 2)) * 10.0
                    if i > 2 and rms < 0.003:
                        logger.info("⏹️  Silence detected - stopping")
                        break
            
            # Combine chunks
            audio_data = self.numpy.concatenate(audio_chunks)
            
            # Apply gain
            audio_data = audio_data * 10.0
            audio_data = self.numpy.clip(audio_data, -1.0, 1.0)
            
            # Transcribe
            logger.info("📝 Transcribing...")
            result = self.whisper_model.transcribe(
                audio_data,
                language='en',
                fp16=False,
                verbose=False
            )
            
            text = result["text"].strip()
            if text:
                logger.info(f"📝 You said: {text}")
                return text
            else:
                logger.warning("Could not transcribe audio")
                return None
        
        except Exception as e:
            logger.error(f"Voice input error: {e}")
            return None
    
    def _get_text_input(self) -> str:
        """Get text input"""
        try:
            print("\n" + "="*60)
            text = input("You: ").strip()
            print("="*60)
            return text if text else None
        except EOFError:
            return None
    
    def _get_llm_response(self, user_text: str) -> str:
        """Get response from local LLM"""
        if not self.llm_ready:
            return self._keyword_response(user_text)
        
        try:
            prompt = f"Q: {user_text}\nA:"
            
            logger.info("🧠 Thinking...")
            start = time.time()
            
            output = self.llm(
                prompt,
                max_new_tokens=50,
                do_sample=True,
                temperature=0.5
            )
            
            response = output[0]['generated_text']
            
            # Extract answer part
            if "A:" in response:
                response = response.split("A:")[-1].strip()
            
            response = response.split('\n')[0].strip()
            
            elapsed = time.time() - start
            logger.info(f"⚡ Response time: {elapsed:.2f}s")
            
            return response or self._keyword_response(user_text)
        
        except Exception as e:
            logger.error(f"LLM error: {e}")
            return self._keyword_response(user_text)
    
    def _keyword_response(self, user_text: str) -> str:
        """Fallback keyword-based responses"""
        text_lower = user_text.lower()
        
        responses = {
            'hello|hi|hey': "Good day, Sir. How may I assist you?",
            'time': lambda: f"The current time is {datetime.now().strftime('%H:%M on %A')}.",
            'who are you|your name|what is your name': "I am Jarvis, your AI assistant. At your service, Sir.",
            'help|what can you do': "I can answer questions, provide information, and assist with tasks. What do you need?",
            'thank|thanks|thank you': "You're welcome, Sir.",
            'bye|goodbye|exit|quit': "Goodbye, Sir. Until next time.",
        }
        
        for keywords, response in responses.items():
            if any(kw in text_lower for kw in keywords.split('|')):
                return response() if callable(response) else response
        
        return "I understand, Sir. How may I further assist you?"
    
    def start(self):
        """Start conversation loop"""
        # Greeting
        greeting = "Good day, Sir. I am now running completely on your CPU. Completely local and free."
        self._speak(greeting)
        logger.info(greeting)
        
        logger.info("\n" + "="*60)
        logger.info("🧠 Jarvis NPU Complete")
        logger.info("📢 100% Local AI")
        logger.info("💰 Completely Free")
        logger.info("🔒 Completely Private")
        if self.voice_enabled:
            logger.info("🎤 Voice or text input (say/type 'exit' to quit)")
        else:
            logger.info("📝 Text input mode (type 'exit' to quit)")
        logger.info("="*60 + "\n")
        
        try:
            while True:
                # Get input
                if self.voice_enabled:
                    user_text = self._get_voice_input(max_duration=5)
                    if user_text is None:
                        continue
                else:
                    user_text = self._get_text_input()
                    if user_text is None:
                        continue
                
                # Check for exit
                if user_text.lower() in ['exit', 'bye', 'goodbye', 'quit']:
                    self._speak("Goodbye, Sir.")
                    logger.info("Exiting...")
                    break
                
                # Get response
                response = self._get_llm_response(user_text)
                
                # Speak and log
                logger.info(f"Jarvis: {response}")
                self._speak(response)
                logger.info("-" * 60)
        
        except KeyboardInterrupt:
            logger.info("\n🛑 Closing...")
            self._speak("Goodbye, Sir.")
            sys.exit(0)


def main():
    """Main entry point"""
    try:
        jarvis = JarvisNPUComplete()
        jarvis.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
