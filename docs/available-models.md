# Available Models

Reference list of models available for this project. Use it when choosing a model for each step.
Also consider open-source models and fully free services. Nothing runs locally.

Selection priorities: low cost, speed, then quality.

## Basic tier

- Claude 3 Haiku
- Claude 3.5 Haiku
- Claude Haiku 4.5
- Claude Sonnet 5.5
- Claude Sonnet Latest
- DeepSeek Flash Latest
- DeepSeek V4 Flash 0731
- DeepSeek V4 Flash Latest
- DeepSeek V4.1 Flash
- Gemini 2.5 Flash
- Nano Banana (Gemini 2.5 Flash Image)
- Gemini 2.5 Flash Lite
- Gemini 3.8 Flash
- Gemini 3.8 Flash Lite TTS
- Gemini 3.8 Flash TTS
- Gemini Flash Latest
- Gemma 4 31B
- MiniMax M2.7
- GPT-3.5 Turbo
- GPT-4.1 Mini
- GPT-4.1 Nano
- GPT-4o-mini
- GPT-5 Mini
- GPT-5 Nano
- GPT-5.2
- GPT-5.2-Codex
- GPT-5.4
- GPT-5.4 Mini
- GPT-5.4 Nano
- GPT-6 Luna
- GPT-6 Luna (batch)
- GPT Audio
- GPT Audio Mini
- GPT Mini Latest
- Text Embedding 3 Large
- Text Embedding 3 Small
- Whisper Large V3 Turbo
- Qwen3 Embedding 8B
- Jev 1.13
- Jev Latest

## Advanced tier

- Claude 3 Haiku
- Claude Haiku 4.5
- Claude Opus 4.7
- Claude Sonnet Latest
- DeepSeek Flash Latest
- DeepSeek V4 Flash 0423
- DeepSeek V4 Flash 0731
- DeepSeek V4 Flash Latest
- DeepSeek V4 Pro 0423
- DeepSeek V4 Pro 0813
- DeepSeek V4.1 Flash
- Gemini 2.5 Flash
- Nano Banana (Gemini 2.5 Flash Image)
- Gemini 2.5 Flash Lite
- Nano Banana 2 (Gemini 3.1 Flash Image)
- Gemini 3.1 Flash Lite
- Gemini 3.5 Flash Lite
- Gemini 3.7 Flash
- Gemini 3.7 Flash (batch)
- Gemini 3.8 Flash
- Gemini 3.8 Flash Lite TTS
- Gemini 3.8 Flash TTS
- Gemini Flash Latest
- Gemma 4 31B
- MiniMax M2.7
- GPT-3.5 Turbo
- GPT-4.1 Mini
- GPT-4.1 Nano
- GPT-4o
- GPT-4o (2024-11-20)
- GPT-4o-mini
- GPT-4o Mini Transcribe
- GPT-5 Mini
- GPT-5 Nano
- GPT-5.2
- GPT-5.2-Codex
- GPT-5.4
- GPT-5.4 Mini
- GPT-5.4 Nano
- GPT-5.5
- GPT-5.6 Luna
- GPT-5.6 Sol
- GPT-5.6 Terra
- GPT-6 Luna
- GPT-6 Luna (batch)
- GPT-6 Sol
- GPT Audio
- GPT Audio Mini
- GPT Image 2.5 Flare
- GPT Image 2.5 Sunburst
- GPT Mini Latest
- Text Embedding 3 Large
- Text Embedding 3 Small
- Whisper Large V3 Turbo
- Sonar Deep Research
- Qwen3 Embedding 8B
- Rerank 4 Fast
- Rerank 4 Pro
- Jev 1.13
- Jev Latest
- Grok 4.5
- GLM 5.2

## Planning notes (candidates by role, to be confirmed)

| Role | Candidates |
|---|---|
| Speech-to-text | Whisper Large V3 Turbo, GPT-4o Mini Transcribe (advanced only) |
| Text-to-speech | Gemini 3.8 Flash TTS, Gemini 3.8 Flash Lite TTS |
| Speech-to-speech | GPT Audio, GPT Audio Mini |
| Cheap, fast product LLM | Gemini Flash Lite versions, GPT-5 Nano, DeepSeek Flash |
| Judge (different family from product model) | GPT-5.4 Mini, Claude Haiku 4.5 |
| Embeddings | Text Embedding 3 Small/Large, Qwen3 Embedding 8B |
| Reranking | Rerank 4 Fast, Rerank 4 Pro (advanced only) |
| Open-source | Gemma 4 31B, Qwen3 Embedding 8B |

Open question: confirm whether the model gateway is OpenAI-compatible, so one client can reach every model and DeepEval can use the same endpoint for its judge.

## Verified OpenRouter IDs and prices (snapshot 2026-10-02)

Source: `GET https://openrouter.ai/api/v1/models`, full trimmed copy in [`data/openrouter-models.snapshot.json`](research/openrouter-models.snapshot.json). Prices are USD per 1M tokens (input / output). Only the shortlist below is verified; match the rest by name from the snapshot.

| Model | OpenRouter ID | Input / Output |
|---|---|---|
| GPT-5 Nano | `openai/gpt-5-nano` | 0.05 / 0.40 |
| GPT-6 Luna | `openai/gpt-6-luna` | 0.10 / 0.50 |
| Gemini 2.5 Flash Lite | `google/gemini-2.5-flash-lite` | 0.10 / 0.40 |
| Gemma 4 31B (open source) | `google/gemma-4-31b-it` | 0.09 / 0.34 |
| Gemma 4 31B (free variant) | `google/gemma-4-31b-it:free` | 0 / 0 |
| GPT-5 Mini | `openai/gpt-5-mini` | 0.25 / 2.00 |
| DeepSeek V4.1 Flash | `deepseek/deepseek-v4.1-flash` | 0.30 / 1.20 |
| MiniMax M2.7 | `minimax/minimax-m2.7` | 0.21 / 0.84 |
| Gemini 3.8 Flash | `google/gemini-3.8-flash` | 0.75 / 3.75 |
| GPT-5.4 Mini | `openai/gpt-5.4-mini` | 0.75 / 4.50 |
| Claude Haiku 4.5 | `anthropic/claude-haiku-4.5` | 1.00 / 5.00 |

Notes:
- A `:batch` suffix is about half price but asynchronous, so not suitable for live interviews. It may suit bulk evaluation runs.
- A `:free` suffix costs nothing, with rate limits.
- Whisper, the embedding models, rerankers and Gemini TTS did not match by name in the chat-model list. They may use other endpoints, so check them before use.
- "Jev" matched only `typesafe/jev-router` (an auto-router with no fixed price). Treat it with caution.
- The app never downloads the model list. Its pickers read `src/interview_practice/backend/shared/llm/models.json`, which holds only the models chosen for the app (2026-10-07): Jev Router, GPT-5 Mini, GPT-5 Nano, Claude Haiku 4.5 and Claude Sonnet 5.5, with IDs and prices from the snapshot. To offer another model, add its `id` and prices from the snapshot to that file.
