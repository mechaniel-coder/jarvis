# 🎩 Jarvis Local AI Setup Guide

Run Jarvis with **FREE local AI** - no API costs, complete privacy!

## Why Local AI?

✓ **100% Free** - No API costs or credits needed  
✓ **Private** - All processing happens on your computer  
✓ **Fast** - No internet latency for simple queries  
✓ **Powerful** - Modern models rival GPT-4 and Claude

---

## Quick Setup (5 minutes)

### Step 1: Install Ollama

**Windows:**
```powershell
# Download and run installer from:
https://ollama.com/download/windows

# Or use winget:
winget install Ollama.Ollama
```

**Verify installation:**
```powershell
ollama --version
```

### Step 2: Download AI Model

Choose one model to start:

**Recommended Models:**

| Model | Size | Quality | Speed | Best For |
|-------|------|---------|-------|----------|
| **llama3.1** | 4.7GB | ⭐⭐⭐⭐⭐ | Fast | **Best overall** |
| llama3.2 | 2GB | ⭐⭐⭐⭐ | Very Fast | Quick responses |
| mistral | 4.1GB | ⭐⭐⭐⭐ | Fast | Coding tasks |
| llama3.1:70b | 40GB | ⭐⭐⭐⭐⭐ | Slower | Max quality (needs 48GB RAM) |
| codellama | 3.8GB | ⭐⭐⭐⭐ | Fast | Code generation |

**Download your chosen model:**
```powershell
# Recommended: Llama 3.1 8B (best quality/speed balance)
ollama pull llama3.1

# Or for faster responses (smaller model):
ollama pull llama3.2

# Or for coding (optimized for code):
ollama pull codellama
```

**This downloads once, then runs offline forever!**

### Step 3: Test It

```powershell
# Test the model works:
ollama run llama3.1 "Hello, introduce yourself"

# Press Ctrl+D to exit
```

### Step 4: Run Jarvis

```powershell
cd "C:\Program Files\Jarvis"
python jarvis_cli.py
```

**Jarvis will automatically detect and use Ollama!**

---

## Configuration

Edit `C:\Program Files\Jarvis\.env`:

```env
# Ollama Configuration (already set by default)
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1
```

**Change model:**
```env
OLLAMA_MODEL=llama3.2     # Faster, smaller
OLLAMA_MODEL=mistral      # Better at coding
OLLAMA_MODEL=codellama    # Code-focused
```

---

## How Jarvis Chooses AI

Jarvis tries providers in this order:

1. **Claude** (Anthropic API) - if `ANTHROPIC_API_KEY` is set and has credits
2. **ChatGPT** (OpenAI API) - if `OPENAI_API_KEY` is set
3. **Ollama** (Local) - if Ollama is running
4. **Basic Mode** - keyword matching only

**Priority:** Cloud APIs first (better quality), then local fallback

---

## Performance Tips

### For 8GB RAM:
```powershell
ollama pull llama3.2  # Use smaller model
```

### For 16GB+ RAM:
```powershell
ollama pull llama3.1  # Recommended
```

### For 32GB+ RAM:
```powershell
ollama pull llama3.1:70b  # Matches GPT-4 quality
```

### Speed Up Responses:
```powershell
# Keep Ollama running in background:
ollama serve

# In another terminal:
python jarvis_cli.py
```

---

## Comparison: Local vs Cloud

| Feature | Ollama (Local) | Claude 3.5 | GPT-4 |
|---------|----------------|------------|-------|
| **Cost** | FREE | $15-30/month | $20/month |
| **Privacy** | 100% private | Sent to Anthropic | Sent to OpenAI |
| **Speed** | 5-30 tokens/sec | 80+ tokens/sec | 40+ tokens/sec |
| **Quality** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Offline** | ✓ Yes | ✗ No | ✗ No |
| **Context** | 128k tokens | 200k tokens | 128k tokens |

**Verdict:** Ollama llama3.1 is 85-90% as good as GPT-4 for most tasks, completely free!

---

## Advanced: Multiple Models

Run different models for different tasks:

```powershell
# Download specialized models:
ollama pull llama3.1       # General chat
ollama pull codellama      # Code generation
ollama pull mistral        # Fast responses
ollama pull llama3.1:70b   # Max quality
```

**Switch models on the fly:**
```env
# In .env file:
OLLAMA_MODEL=llama3.1      # Default

# Or set environment variable:
$env:OLLAMA_MODEL="codellama"
python jarvis_cli.py
```

---

## Troubleshooting

### "Ollama not responding"
```powershell
# Start Ollama service:
ollama serve
```

### "Model not found"
```powershell
# List installed models:
ollama list

# Pull the model:
ollama pull llama3.1
```

### "Out of memory"
```powershell
# Use smaller model:
ollama pull llama3.2
```

### Check Ollama status:
```powershell
# Test API:
curl http://localhost:11434/api/tags

# Should return list of models
```

---

## Uninstall

```powershell
# Remove Ollama:
winget uninstall Ollama.Ollama

# Or use Windows Settings > Apps > Ollama

# Models are stored in: C:\Users\<user>\.ollama\models
# Delete that folder to free ~5-40GB
```

---

## What's Next?

1. ✓ Install Ollama
2. ✓ Pull a model (`ollama pull llama3.1`)
3. ✓ Run Jarvis (`python jarvis_cli.py`)
4. Ask: "Can you help me build an app?"
5. Enjoy FREE, private AI! 🎩

---

## Resources

- **Ollama:** https://ollama.com
- **Model Library:** https://ollama.com/library
- **GitHub:** https://github.com/ollama/ollama
- **Discord:** https://discord.gg/ollama

---

**Questions?**

Test your setup:
```powershell
ollama run llama3.1 "Hello"
```

If that works, Jarvis will too! 🚀
