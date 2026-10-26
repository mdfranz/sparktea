# Monty Benchmark: `basic_arith` Across All Models

**Task**: Compute the sum of squares of integers 1..100 using Monty Code Mode (`expected: 338350`).
**Generated**: 2026-10-25 21:21:19 EDT

| Model ID | Provider | Route | Status | Answer | Calls (Errors) | Time (s) | In / Out Tokens | Cost |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `openrouter:~deepseek/deepseek-v4-flash-latest` | openrouter | `openrouter` | ✅ PASS | `338350` | 1 (0) | 2.24s | 2179 / 107 | $0.0003 |
| `openrouter:deepseek/deepseek-v4-pro` | openrouter | `openrouter` | ✅ PASS | `338350` | 1 (0) | 2.44s | 1998 / 63 | $0.0022 |
| `openrouter:deepseek/deepseek-v4-pro-0813` | openrouter | `openrouter` | ✅ PASS | `338350` | 1 (0) | 2.08s | 2009 / 76 | $0.0006 |
| `openrouter:~moonshotai/kimi-latest` | openrouter | `openrouter` | ✅ PASS | `338350` | 1 (0) | 2.25s | 1819 / 205 | $0.0031 |
| `openrouter:qwen/qwen3.8-flash` | openrouter | `openrouter` | ✅ PASS | `338350` | 1 (0) | 16.97s | 2030 / 177 | $0.0003 |
| `openrouter:~z-ai/glm-flash-latest` | openrouter | `openrouter` | ✅ PASS | `338350` | 1 (0) | 2.05s | 1681 / 115 | $0.0003 |
| `openrouter:z-ai/glm-5.3-flash` | openrouter | `openrouter` | ✅ PASS | `338350` | 1 (0) | 8.11s | 1735 / 989 | $0.0001 |
| `openrouter:~z-ai/glm-latest` | openrouter | `openrouter` | ✅ PASS | `338350` | 1 (0) | 1.38s | 1635 / 52 | $0.0004 |
| `openrouter:openai/gpt-5.1` | openrouter | `openrouter` | ✅ PASS | `338350` | 1 (0) | 3.08s | 1400 / 45 | $0.0022 |
| `openrouter:meta-llama/llama-4-maverick` | openrouter | `openrouter` | ❌ FAIL | `338350` | 0 (0) | 3.05s | 788 / 180 | $0.0005 |
| `google:gemini-3.8-flash` | google | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 4.91s | 1578 / 268 | $0.0022 |
| `google:gemini-2.5-pro` | google | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 6.91s | 1390 / 583 | $0.0076 |
| `google:gemini-3.6-flash` | google | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 4.24s | 1518 / 290 | $0.0022 |
| `anthropic:claude-opus-5-5` | anthropic | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 3.17s | 2858 / 141 | $0.0143 |
| `anthropic:claude-sonnet-5-5` | anthropic | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 2.54s | 2858 / 107 | $0.0068 |
| `anthropic:claude-haiku-5-5` | anthropic | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 2.41s | 2859 / 135 | $0.0004 |
| `anthropic:claude-opus-5` | anthropic | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 2.51s | 2854 / 97 | $0.0167 |
| `anthropic:claude-sonnet-5` | anthropic | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 2.37s | 3002 / 75 | $0.0068 |
| `anthropic:claude-haiku-4-5-20251001` | anthropic | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 2.16s | 2747 / 102 | $0.0033 |
| `openai:gpt-5.6-sol` | openai | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 2.85s | 1404 / 58 | $0.0068 |
| `openai:gpt-5.6-terra` | openai | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 2.52s | 1414 / 65 | $0.0036 |
| `openai:gpt-5.6-luna` | openai | `pydantic-gateway` | ✅ PASS | `338350` | 1 (0) | 2.68s | 1415 / 69 | $0.0004 |

**Summary**: 21/22 passed (95.5%) | **Total Cost**: $0.0811

## Generated Python Code Samples

### `openrouter:~deepseek/deepseek-v4-flash-latest` (DeepSeek V4 Flash (latest))
```python
sum(i*i for i in range(1, 101))
```

### `openrouter:deepseek/deepseek-v4-pro` (DeepSeek V4 Pro)
```python
sum(i**2 for i in range(1, 101))
```

### `openrouter:deepseek/deepseek-v4-pro-0813` (DeepSeek V4 Pro (0813))
```python
sum(i*i for i in range(1, 101))
```

### `openrouter:~moonshotai/kimi-latest` (Kimi (latest))
```python
sum(i*i for i in range(1, 101))
```

### `openrouter:qwen/qwen3.8-flash` (Qwen 3.8 Flash)
```python
total = sum(i*i for i in range(1, 101))
print(total)
print(total == 100*101*201//6)
```

### `openrouter:~z-ai/glm-flash-latest` (GLM Flash (latest))
```python
total = sum(i*i for i in range(1, 101))
total
```

### `openrouter:z-ai/glm-5.3-flash` (GLM 5.3 Flash)
```python
sum(i*i for i in range(1, 101))
```

### `openrouter:~z-ai/glm-latest` (GLM (latest))
```python
sum(i*i for i in range(1, 101))
```

### `openrouter:openai/gpt-5.1` (GPT-5.1)
```python
sum(i*i for i in range(1, 101))
```

### `openrouter:meta-llama/llama-4-maverick` (Llama 4 Maverick)
_No code executed._
> **Error**: run_code was never called

### `google:gemini-3.8-flash` (Gemini 3.8 Flash)
```python
sum(i**2 for i in range(1, 101))

```

### `google:gemini-2.5-pro` (Gemini 2.5 Pro)
```python
sum(i*i for i in range(1, 101))
```

### `google:gemini-3.6-flash` (Gemini 3.6 Flash)
```python
ans = sum(i**2 for i in range(1, 101))
print(ans)
ans

```

### `anthropic:claude-opus-5-5` (Claude Opus 5.5)
```python
sum(i*i for i in range(1,101))
```

### `anthropic:claude-sonnet-5-5` (Claude Sonnet 5.5)
```python
sum(i*i for i in range(1,101))
```

### `anthropic:claude-haiku-5-5` (Claude Haiku 5.5)
```python
sum(i*i for i in range(1, 101))
```

### `anthropic:claude-opus-5` (Claude Opus 5)
```python
sum(i*i for i in range(1,101))
```

### `anthropic:claude-sonnet-5` (Claude Sonnet 5)
```python
print(sum(i*i for i in range(1,101)))
```

### `anthropic:claude-haiku-4-5-20251001` (Claude Haiku 4.5)
```python

result = sum(i**2 for i in range(1, 101))
result

```

### `openai:gpt-5.6-sol` (GPT-5.6 Sol)
```python
sum(i * i for i in range(1, 101))
```

### `openai:gpt-5.6-terra` (GPT-5.6 Terra)
```python
sum(i*i for i in range(1, 101))
```

### `openai:gpt-5.6-luna` (GPT-5.6 Luna)
```python
sum(i * i for i in range(1, 101))
```

