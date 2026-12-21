# Model Test Results (OpenRouter & Pydantic Gateway)

Generated: 2026-10-24 17:46:01 EDT

This suite executes sparktea end-to-end against all catalog models across both
**OpenRouter** (direct API) and **Pydantic AI Gateway** (Google Vertex, Anthropic, OpenAI routes).
Each model is evaluated under two conditions:
1. **Without Monty**: Single prompt (`Reply with exactly one word: OK`).
2. **With Monty (Code Mode)**: Single prompt (`Use run_code to compute 6 * 7. Reply with exactly the resulting number, nothing else.`) verifying tool invocation in Monty sandbox and returned answer `42`.

| Model ID | Label | Route | Gateway Confirmed | Without Monty | With Monty (Code Mode) | Total Cost |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `openrouter:~deepseek/deepseek-v4-flash-latest` | DeepSeek V4 Flash (latest) | `openrouter` | N/A (OpenRouter) | ✅ PASS (1.05s) | ✅ PASS (1.23s) | $0.0003 |
| `openrouter:deepseek/deepseek-v4-pro` | DeepSeek V4 Pro | `openrouter` | N/A (OpenRouter) | ✅ PASS (2.85s) | ✅ PASS (7.28s) | $0.0014 |
| `openrouter:deepseek/deepseek-v4-pro-0813` | DeepSeek V4 Pro (0813) | `openrouter` | N/A (OpenRouter) | ✅ PASS (1.11s) | ✅ PASS (1.87s) | $0.0009 |
| `openrouter:~moonshotai/kimi-latest` | Kimi (latest) | `openrouter` | N/A (OpenRouter) | ✅ PASS (1.19s) | ✅ PASS (2.15s) | $0.0030 |
| `openrouter:qwen/qwen3.8-flash` | Qwen 3.8 Flash | `openrouter` | N/A (OpenRouter) | ✅ PASS (1.55s) | ✅ PASS (3.08s) | $0.0002 |
| `openrouter:~z-ai/glm-flash-latest` | GLM Flash (latest) | `openrouter` | N/A (OpenRouter) | ✅ PASS (1.22s) | ✅ PASS (1.34s) | $0.0001 |
| `openrouter:z-ai/glm-5.3-flash` | GLM 5.3 Flash | `openrouter` | N/A (OpenRouter) | ✅ PASS (0.93s) | ✅ PASS (4.26s) | $0.0001 |
| `openrouter:~z-ai/glm-latest` | GLM (latest) | `openrouter` | N/A (OpenRouter) | ✅ PASS (1.17s) | ✅ PASS (1.61s) | $0.0003 |
| `openrouter:openai/gpt-5.1` | GPT-5.1 | `openrouter` | N/A (OpenRouter) | ✅ PASS (1.1s) | ✅ PASS (1.81s) | $0.0021 |
| `openrouter:meta-llama/llama-4-maverick` | Llama 4 Maverick | `openrouter` | N/A (OpenRouter) | ✅ PASS (1.09s) | ✅ PASS (2.86s) | $0.0002 |
| `google:gemini-3.8-flash` | Gemini 3.8 Flash | `pydantic-gateway` | Yes | ✅ PASS (2.04s) | ✅ PASS (4.46s) | $0.0016 |
| `google:gemini-2.5-pro` | Gemini 2.5 Pro | `pydantic-gateway` | Yes | ✅ PASS (2.87s) | ✅ PASS (7.26s) | $0.0070 |
| `google:gemini-3.6-flash` | Gemini 3.6 Flash | `pydantic-gateway` | Yes | ✅ PASS (1.58s) | ✅ PASS (2.78s) | $0.0018 |
| `anthropic:claude-opus-5-5` | Claude Opus 5.5 | `pydantic-gateway` | Yes | ✅ PASS (1.32s) | ✅ PASS (2.65s) | $0.0123 |
| `anthropic:claude-sonnet-5-5` | Claude Sonnet 5.5 | `pydantic-gateway` | Yes | ✅ PASS (1.04s) | ✅ PASS (2.04s) | $0.0062 |
| `anthropic:claude-haiku-5-5` | Claude Haiku 5.5 | `pydantic-gateway` | Yes | ✅ PASS (1.17s) | ✅ PASS (1.74s) | $0.0003 |
| `anthropic:claude-opus-5` | Claude Opus 5 | `pydantic-gateway` | Yes | ✅ PASS (1.24s) | ✅ PASS (2.62s) | $0.0154 |
| `anthropic:claude-sonnet-5` | Claude Sonnet 5 | `pydantic-gateway` | Yes | ✅ PASS (0.99s) | ✅ PASS (2.49s) | $0.0065 |
| `anthropic:claude-haiku-4-5-20251001` | Claude Haiku 4.5 | `pydantic-gateway` | Yes | ✅ PASS (0.88s) | ✅ PASS (1.94s) | $0.0030 |
| `openai:gpt-5.6-sol` | GPT-5.6 Sol | `pydantic-gateway` | Yes | ✅ PASS (1.54s) | ✅ PASS (2.45s) | $0.0061 |
| `openai:gpt-5.6-terra` | GPT-5.6 Terra | `pydantic-gateway` | Yes | ✅ PASS (1.64s) | ✅ PASS (2.45s) | $0.0031 |
| `openai:gpt-5.6-luna` | GPT-5.6 Luna | `pydantic-gateway` | Yes | ✅ PASS (1.28s) | ✅ PASS (2.31s) | $0.0003 |

**Overall Success Rate**: 44/44 passed (100.0%)
**Total Run Cost**: $0.0722

## Detailed Failure Notes

No failures recorded across all models.
