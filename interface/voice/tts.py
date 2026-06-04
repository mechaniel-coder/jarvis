"""
Text-to-Speech (TTS) for Jarvis
Speaks responses with British accent and sophisticated tone matching Iron Man's Jarvis
"""

import pyttsx3
import edge_tts
import asyncio
import threading
import logging
from typing import Optional
import queue

logger = logging.getLogger(__name__)


class JarvisSpeaker:
    """Text-to-speech with Jarvis persona (British, sophisticated)"""
    
    def __init__(self, use_edge_tts: bool = True, voice: Optional[str] = None):
        """
        Initialize TTS engine
        
        Args:
            use_edge_tts: Use Edge TTS (online, better quality) or pyttsx3 (offline)
            voice: Voice name/ID to use
        """
        self.use_edge_tts = use_edge_tts
        self.voice = voice or 'en-US-AriaNeural'
        self.engine = None
        self.speech_queue = queue.Queue()
        self.is_speaking = False
        
        if not use_edge_tts:
            try:
                self.engine = pyttsx3.init()
                
                # Configure for British/sophisticated tone
                self.engine.setProperty('rate', 150)  # Slower, more deliberate
                self.engine.setProperty('volume', 0.9)
                
                # Try to set British accent
                voices = self.engine.getProperty('voices')
                for voice in voices:
                    if 'british' in voice.name.lower() or 'en-gb' in voice.languages[0].lower():
                        self.engine.setProperty('voice', voice.id)
                        logger.info(f"Set voice to {voice.name}")
                        break
                
                logger.info("Initialized pyttsx3 TTS engine")
            except Exception as e:
                logger.warning(f"Failed to initialize pyttsx3: {e}, falling back to Edge TTS")
                self.use_edge_tts = True
    
    def speak(self, text: str, wait: bool = True):
        """
        Speak text using TTS - direct to speakers
        
        Args:
            text: Text to speak
            wait: Wait for speech to complete before returning
        """
        if not text:
            return
        
        logger.info(f"Speaking: {text[:100]}...")
        
        # Always use pyttsx3 for direct playback (no file saving)
        self._speak_pyttsx3(text, wait)
    
    def _speak_pyttsx3(self, text: str, wait: bool = True):
        """Speak using offline pyttsx3"""
        try:
            if self.engine is None:
                logger.error("TTS engine not initialized")
                return
            
            self.is_speaking = True
            self.engine.say(text)
            
            if wait:
                self.engine.runAndWait()
            else:
                # Run in separate thread
                thread = threading.Thread(target=self.engine.runAndWait, daemon=True)
                thread.start()
            
            self.is_speaking = False
            
        except Exception as e:
            logger.error(f"TTS error: {e}")
            self.is_speaking = False
    
    def _speak_edge_tts(self, text: str, wait: bool = True):
        """Speak using online Edge TTS (higher quality)"""
        try:
            if wait:
                asyncio.run(self._async_speak_edge(text))
            else:
                # Run in separate thread
                thread = threading.Thread(
                    target=lambda: asyncio.run(self._async_speak_edge(text)),
                    daemon=True
                )
                thread.start()
        
        except Exception as e:
            logger.error(f"Edge TTS error: {e}")
    
    async def _async_speak_edge(self, text: str):
        """Async Edge TTS speech"""
        try:
            self.is_speaking = True
            
            # Use British English voice for sophistication
            voice = 'en-GB-LibbyNeural'  # British female, sophisticated
            
            communicate = edge_tts.Communicate(text, voice)
            
            # Save to temporary file and play (Windows-compatible path)
            import tempfile
            import os
            temp_dir = tempfile.gettempdir()
            output_file = os.path.join(temp_dir, "jarvis_speech.mp3")
            
            await communicate.save(output_file)
            
            # Play using system player
            try:
                import subprocess
                subprocess.run(['ffplay', '-nodisp', '-autoexit', output_file], 
                             stderr=subprocess.DEVNULL, 
                             stdout=subprocess.DEVNULL,
                             timeout=30)
            except (FileNotFoundError, subprocess.TimeoutExpired):
                # ffplay not found or timeout, try Windows default player
                try:
                    os.startfile(output_file)
                except Exception:
                    logger.warning("Could not play audio file")
            
            # Clean up
            try:
                os.remove(output_file)
            except:
                pass
            
            self.is_speaking = False
        
        except Exception as e:
            logger.error(f"Async Edge TTS error: {e}")
            self.is_speaking = False
    
    def speak_jarvis_response(self, response: str, wait: bool = True):
        """
        Speak response in Jarvis persona
        Adds sophistication and style
        """
        # Enhance response with Jarvis-like phrasing if needed
        enhanced = self._enhance_response(response)
        self.speak(enhanced, wait=wait)
    
    def _enhance_response(self, text: str) -> str:
        """Enhance response with Jarvis personality"""
        # Add subtle pauses and emphasis markers for more natural speech
        import re
        
        # Slow down technical terms by adding pauses
        technical_terms = ['API', 'Docker', 'SSH', 'GitHub', 'Discord']
        for term in technical_terms:
            text = text.replace(term, f" {term} ")
        
        return text
    
    def wait_until_done(self, timeout: float = 30) -> bool:
        """Wait for speech to complete"""
        import time
        start = time.time()
        while self.is_speaking and (time.time() - start) < timeout:
            time.sleep(0.1)
        return not self.is_speaking


# Jarvis persona responses
JARVIS_RESPONSES = {
    'greeting': "Good day, Sir. I am at your service.",
    'thinking': "One moment, Sir. I am processing your request.",
    'confirmation': "Very good. I shall commence immediately.",
    'error': "I apologize, Sir. An error has occurred.",
    'awaiting_command': "I am listening, Sir.",
    'task_complete': "The task is complete, Sir.",
    'unable': "I regret, Sir, that I am unable to comply.",
}


class JarvisTextToSpeech:
    """High-level interface for Jarvis TTS with persona"""
    
    def __init__(self, use_edge_tts: bool = True):
        self.speaker = JarvisSpeaker(use_edge_tts=use_edge_tts)
    
    def respond_with_persona(self, response_type: str, additional_text: str = ""):
        """Speak response using Jarvis persona"""
        base_response = JARVIS_RESPONSES.get(response_type, response_type)
        
        if additional_text:
            full_response = f"{base_response} {additional_text}"
        else:
            full_response = base_response
        
        self.speaker.speak_jarvis_response(full_response, wait=False)
    
    def speak(self, text: str, wait: bool = False):
        """Simple speak method"""
        self.speaker.speak(text, wait=wait)


def create_tts_engine(use_edge_tts: bool = True) -> JarvisTextToSpeech:
    """Factory function for TTS engine"""
    return JarvisTextToSpeech(use_edge_tts=use_edge_tts)
