import os
os.environ["TOKENIZERS_PARALLELISM"] = "false"
# -*- coding: utf-8 -*-
"""
ULTRON: AI Scientist - Sovereign Discovery Run (V260.0 - QWEN3.5-397B)
================================================================
MONKEY PATCH ARCHITECTURE
PRIMARY BRAIN:    NVIDIA NIM (qwen/qwen3.5-397b-a17b — 397B MoE, 17B active)
SECONDARY BRAIN:  Groq (gpt-oss-120b fallback)
TERTIARY BRAIN:   Google (gemini-3.5-flash fallback)
QUATERNARY BRAIN: OpenRouter (free tier fallback)

V260 (QWEN3.5-397B PRIMARY):
  - NVIDIA NIM as PRIMARY provider with 120s timeout
  - Qwen3.5-397B-A17B: 397B total params, 17B active (MoE)
  - Per-key cooldown tracking (150s cooldown after 429)
  - Escalating circuit breaker: 30/60/90s instead of flat 10s
"""

import asyncio
import os
import logging
import sys
import time
import requests
import json
import re
import ast
import traceback
import uuid
from dotenv import load_dotenv

# Load from the backend .env (that's where the real keys are)
load_dotenv(os.path.join(os.path.dirname(__file__), "backend/.env"), override=True)

from backend.llm_manager import LLMManager, MODEL_CONFIG
from backend.orchestration.deep_research_orchestrator import DeepResearchOrchestrator

# ── CRITICAL FIX: Lock session ID in env BEFORE any WorldModel is instantiated ──
SESSION_ID = "SOVEREIGN_V263c"
os.environ["ULTRON_SESSION_ID"] = SESSION_ID

# =============================================================================
# CORE SYSTEM BUG FIXES APPLIED DIRECTLY
# =============================================================================
# Core bug fixes for WorldModel (memory destruction), UltronExpertSystem
# (recursive skill discovery), and DataResolver (blocking synthetic fallbacks)
# are now natively applied to the backend codebase directory.
# =============================================================================

def robust_json_extract(text: str) -> str:
    """[V256] High-rigor scientific JSON extractor — handles both objects {} and arrays []."""
    if not text:
        return "{}"

    # Strip <think>...</think> blocks (qwen3-32b and similar reasoning models)
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()

    # Try to find the first JSON structure — either object { or array [
    obj_start = text.find('{')
    arr_start = text.find('[')

    # Pick whichever comes first (and exists)
    if obj_start == -1 and arr_start == -1:
        return "{}"

    if obj_start == -1:
        start, open_ch, close_ch = arr_start, '[', ']'
    elif arr_start == -1:
        start, open_ch, close_ch = obj_start, '{', '}'
    else:
        # Whichever appears first in the text
        if arr_start < obj_start:
            start, open_ch, close_ch = arr_start, '[', ']'
        else:
            start, open_ch, close_ch = obj_start, '{', '}'

    # Balanced bracket scan
    count = 0
    end = -1
    for i in range(start, len(text)):
        if text[i] == open_ch:
            count += 1
        elif text[i] == close_ch:
            count -= 1
            if count == 0:
                end = i + 1
                break

    if end != -1:
        return text[start:end]

    # Fallback: regex sweep for either type
    match = re.search(r"\{.*\}|\[.*\]", text, re.DOTALL)
    return match.group(0) if match else "{}"


def compress_string_prompt(text: str, max_len=120000) -> str:
    if len(text) <= max_len:
        return text
    pattern = r"### SCIENTIFIC SPECIFICATION:\s*(.*?)\n(.*?)\n--- END SPECIFICATION ---"
    def skill_replacer(match):
        skill_name = match.group(1).strip()
        skill_body = match.group(2)
        desc = ""
        desc_match = re.search(r"description:\s*\"(.*?)\"", skill_body)
        if desc_match:
            desc = desc_match.group(1)
        else:
            desc = skill_body.strip().split("\n")[0][:100]
        return f"### SCIENTIFIC SPECIFICATION: {skill_name} - {desc} [pruned]\n--- END SPECIFICATION ---"
    compressed = re.sub(pattern, skill_replacer, text, flags=re.DOTALL)
    if len(compressed) <= max_len:
        return compressed
    compressed = re.sub(r"\n{3,}", "\n\n", compressed)
    if len(compressed) > max_len:
        half = max_len // 2
        compressed = compressed[:half] + "\n\n...[TRUNCATED]...\n\n" + compressed[-half:]
    return compressed

def adaptive_compress_prompt(prompt, max_len=120000):
    if isinstance(prompt, list):
        new_prompt = []
        for msg in prompt:
            new_msg = dict(msg)
            if "content" in new_msg and isinstance(new_msg["content"], str):
                new_msg["content"] = compress_string_prompt(new_msg["content"], max_len)
            new_prompt.append(new_msg)
        return new_prompt
    elif isinstance(prompt, str):
        return compress_string_prompt(prompt, max_len)
    return prompt

# ── V251: PER-KEY COOLDOWN & ESCALATING BACKOFF ────────────────────────────
# Global state for smart rate-limit management
_key_cooldowns = {}       # {(provider, key_idx, model): timestamp_when_cooled}
_dead_keys = set()        # {(provider, key_idx)}
_collapse_count = 0       # escalating backoff counter

def _detect_caller_source(kwargs):
    """Surgically inspects main-thread call stack and asyncio task stack to assign the correct source category."""
    if "source" not in kwargs or kwargs["source"] == "unknown":
        import inspect
        import os
        import asyncio

        frames = []
        # 1. Inspect OS thread stack
        try:
            for f in inspect.stack():
                frames.append((f.filename, f.function))
        except Exception:
            pass

        # 2. Inspect asyncio task stack (since coroutines are suspended and not on the OS stack)
        try:
            loop = asyncio.get_running_loop()
            task = asyncio.current_task(loop)
            if task:
                # Inspect active OS task stack first
                for f in task.get_stack():
                    if hasattr(f, "f_code"):
                        frames.append((f.f_code.co_filename, f.f_code.co_name))
                
                # Recursively walk the coroutine await chain to capture suspended calls
                curr = task.get_coro()
                visited = set()
                while curr and id(curr) not in visited:
                    visited.add(id(curr))
                    frame = None
                    if hasattr(curr, "cr_frame") and curr.cr_frame:
                        frame = curr.cr_frame
                    elif hasattr(curr, "gi_frame") and curr.gi_frame:
                        frame = curr.gi_frame

                    if frame:
                        frames.append((frame.f_code.co_filename, frame.f_code.co_name))

                    nxt = None
                    if hasattr(curr, "cr_await") and curr.cr_await:
                        nxt = curr.cr_await
                    elif hasattr(curr, "gi_yieldfrom") and curr.gi_yieldfrom:
                        nxt = curr.gi_yieldfrom
                    
                    if nxt and hasattr(nxt, "get_coro"):
                        try:
                            nxt = nxt.get_coro()
                        except Exception:
                            pass
                            
                    curr = nxt
        except Exception:
            pass

        print(f"[DEBUG_STACK] Collected {len(frames)} frames: {[(os.path.basename(f[0]), f[1]) for f in frames]}", flush=True)

        # Priority 1: Check function names for precise category mapping (JSON vs Code)
        for filename, func_name in frames:
            func_name_lower = func_name.lower()
            if "resolve_data" in func_name_lower or "get_data_context" in func_name_lower:
                kwargs["source"] = "data_resolver.py"
                print(f"\033[1;94m[STACK_TRACE] Function '{func_name}' -> Mapped source to 'data_resolver.py' (JSON task)\033[0m", flush=True)
                return
            if "design_protocol" in func_name_lower or "refine_protocol" in func_name_lower:
                kwargs["source"] = "designer.py"
                print(f"\033[1;94m[STACK_TRACE] Function '{func_name}' -> Mapped source to 'designer.py' (JSON task)\033[0m", flush=True)
                return
            if "agentic_inject" in func_name_lower or "subfile_retrieve" in func_name_lower:
                kwargs["source"] = "skill_injector.py"
                print(f"\033[1;94m[STACK_TRACE] Function '{func_name}' -> Mapped source to 'skill_injector.py' (JSON task)\033[0m", flush=True)
                return
            if "prioritize" in func_name_lower:
                kwargs["source"] = "prioritizer.py"
                print(f"\033[1;94m[STACK_TRACE] Function '{func_name}' -> Mapped source to 'prioritizer.py' (JSON/Ranking task)\033[0m", flush=True)
                return

        # Priority 2: Basename matching
        non_json_stems = [
            "implementer", "builder", "writer", "composer", "summarizer", 
            "brainstorm", "title", "report", "code", "designer", "experiment", "generator",
            "prioritizer", "routing", "profiling", "search", "reader", "qa", "fact_checker",
            "reviewer", "review", "validator", "validation", "regulator", "constraints", "grounding", "reaper"
        ]
        for filename, func_name in frames:
            basename = os.path.basename(filename).lower()
            if any(stem in basename for stem in non_json_stems):
                kwargs["source"] = basename
                print(f"\033[1;95m[STACK_TRACE] Auto-detected caller filename: {basename} -> Bypassing JSON extraction\033[0m", flush=True)
                break

def _sovereign_redirect_call(prompt, **kwargs):
    global _key_cooldowns, _dead_keys, _collapse_count
    source = kwargs.get("source", "unknown")
    temp = kwargs.get("temperature")
    req_max_tokens = max(int(kwargs.get("max_tokens") or 0), int(kwargs.get("max_tokens_override") or 0), 16384)

    COOLDOWN_SECONDS = 150  # Don't re-use a key/model for 150s after a 429

    # Load key pools
    nv_keys = []
    groq_keys = []
    or_keys = []
    google_keys = []

    try:
        raw_nv = ast.literal_eval(os.environ.get("NVIDIA_API_KEYS", "[]"))
        nv_keys = raw_nv
    except Exception as e:
        print(f"[PATCH] NVIDIA key parse error: {e}")

    try:
        groq_keys = ast.literal_eval(os.environ.get("GROQ_API_KEYS", "[]"))
    except Exception as e:
        print(f"[PATCH] Groq key parse error: {e}")

    try:
        raw_or = ast.literal_eval(os.environ.get("OPENROUTER_API_KEYS", "[]"))
        or_keys = raw_or  # [V252] Expand to all available OpenRouter keys to boost quota by 400%
    except Exception as e:
        print(f"[PATCH] OpenRouter key parse error: {e}")

    try:
        raw_google = ast.literal_eval(os.environ.get("GOOGLE_API_KEYS", "[]"))
        google_keys = raw_google
    except Exception as e:
        print(f"[PATCH] Google key parse error: {e}")

    M = "\033[1;96m"; Y = "\033[1;93m"; R = "\033[1;91m"
    G = "\033[1;92m"; C = "\033[1;94m"; RESET = "\033[0m"

    # ── V262: EXCLUSIVE NVIDIA NIM + OPENROUTER (NO GROQ) ─────────────────────
    is_complex_task = any(stem in source.lower() for stem in ["implementer", "designer", "writer", "composer", "experiment", "generator", "prioritizer"])
    if is_complex_task:
        print(f"{G}[ROUTER] HIGH COMPONENT DETECTED ({source}) -> NIM (z-ai/glm-5.2) + OpenRouter!{RESET}", flush=True)
        manifolds = [
            (
                "nim",
                nv_keys,
                [
                    "z-ai/glm-5.2",
                ],
                "https://integrate.api.nvidia.com/v1/chat/completions"
            ),
            (
                "openrouter",
                or_keys,
                [
                    "z-ai/glm-5.2:free",
                    "nvidia/nemotron-3-ultra-550b-a55b:free",
                ],
                "https://openrouter.ai/api/v1/chat/completions"
            ),
        ]
    else:
        manifolds = [
            (
                "nim",
                nv_keys,
                [
                    "z-ai/glm-5.2",
                ],
                "https://integrate.api.nvidia.com/v1/chat/completions"
            ),
            (
                "openrouter",
                or_keys,
                [
                    "z-ai/glm-5.2:free",
                    "nvidia/nemotron-3-ultra-550b-a55b:free",
                ],
                "https://openrouter.ai/api/v1/chat/completions"
            ),
        ]

    now = time.time()

    for provider_name, keys, model_list, base_url in manifolds:
        if not keys:
            print(f"{Y}[SKIP] No keys for {provider_name}{RESET}", flush=True)
            continue
        models = model_list if isinstance(model_list, list) else [model_list]
        for attempt in range(len(keys)):
            key = keys[attempt]
            tag = f"[{provider_name.upper()}]"

            # Check if key is blacklisted permanently
            if (provider_name, attempt) in _dead_keys:
                # print(f"{Y}{tag} KEY {attempt+1}/{len(keys)} is marked DEAD. Skipping.{RESET}", flush=True)
                continue

            for actual_model in models:
                # ── V251: COOLDOWN CHECK (Model-Level) ───────────────────────
                cooldown_key = (provider_name, attempt, actual_model)
                last_limited = _key_cooldowns.get(cooldown_key, 0)
                remaining = COOLDOWN_SECONDS - (now - last_limited)
                if remaining > 0:
                    # Skip cooled model, but keep trying other models on this key
                    continue
                # ─────────────────────────────────────────────────────────────

                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}"
                }
                if provider_name == "openrouter":
                    headers["HTTP-Referer"] = "https://ultron.ai"
                    headers["X-Title"] = "ULTRON Sovereign Discovery"

                max_len = 120000
                local_prompt = adaptive_compress_prompt(prompt, max_len=max_len)
                formatted_messages = (
                    local_prompt if isinstance(local_prompt, list)
                    else [{"role": "user", "content": str(local_prompt)}]
                )

                payload = {
                    "model": actual_model,
                    "messages": formatted_messages,
                    "max_tokens": req_max_tokens,
                    "stream": False
                }
                if temp is not None:
                    payload["temperature"] = temp

                try:
                    print(
                        f"{C}{tag} MODEL: {actual_model} | KEY: {attempt+1}/{len(keys)} | PROMPT: {len(str(local_prompt))} chars{RESET}",
                        flush=True
                    )
                    # [V253] SMART timeouts: 90s for complex NIM tasks, 20s for simple
                    if provider_name == "groq":
                        req_timeout = 25
                    elif provider_name == "nim":
                        if "kimi" in actual_model.lower():
                            req_timeout = 180
                        elif "glm" in actual_model.lower():
                            req_timeout = 180
                        else:
                            req_timeout = 90 if is_complex_task else 45
                    else:
                        req_timeout = 180 if len(str(local_prompt)) > 8000 else 60
                    
                    resp = requests.post(base_url, headers=headers, json=payload, timeout=req_timeout)

                    if resp.status_code == 200:
                        data = resp.json()
                        # Check for API-returned errors in 200 response (e.g. OpenRouter)
                        if isinstance(data, dict) and "error" in data:
                            err_info = data["error"]
                            err_code = err_info.get("code") or err_info.get("status") or "UNKNOWN"
                            err_msg = (err_info.get("message") or str(err_info)).lower()
                            print(f"{Y}[PAYLOAD_ERROR] {provider_name}/{actual_model} returned code {err_code}: {err_msg}.{RESET}", flush=True)
                            
                            # If it's a billing, auth, or key quota issue, blacklist the entire key
                            if any(x in err_msg for x in ["billing", "credits", "quota", "auth", "api key", "unauthorized", "insufficient"]):
                                print(f"{R}{tag} Key {attempt+1} blacklisted due to billing/auth/quota error.{RESET}", flush=True)
                                _dead_keys.add((provider_name, attempt))
                                break  # skip other models on this key
                            else:
                                # Regular rate limit or transient error — cool just this model
                                _key_cooldowns[cooldown_key] = time.time()
                                continue  # try next model on same key

                        if "choices" in data:
                            msg = data["choices"][0].get("message", {})
                            content = msg.get("content") or msg.get("reasoning") or msg.get("reasoning_content") or str(msg)
                        elif "candidates" in data:
                            content = data["candidates"][0]["content"]["parts"][0]["text"]
                        else:
                            content = str(data)

                        # Clean/extract JSON only for non-code and non-report sources
                        non_json_stems = [
                            "implementer", "builder", "writer", "composer", "summarizer", 
                            "brainstorm", "title", "report", "code", "experiment", "designer",
                            "routing", "profiling", "search", "reader", "qa", "fact_checker",
                            "reviewer", "review", "validator", "validation", "regulator", "constraints", "grounding", "reaper"
                        ]
                        
                        prompt_lower = str(local_prompt).lower()
                        source_lower = source.lower()
                        
                        content_no_think = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
                        has_json_chars = ('{' in content_no_think) or ('[' in content_no_think)
                        
                        is_non_json_source = any(stem in source_lower for stem in non_json_stems)
                        likely_json = not is_non_json_source and ("json" in prompt_lower or "schema" in prompt_lower or "{" in prompt_lower or "format" in prompt_lower)
                        
                        if has_json_chars and likely_json:
                            raw_before = content
                            extracted = robust_json_extract(content)
                            if len(extracted) >= 2 and extracted != "{}":
                                content = extracted
                                if len(content) < 20 and len(raw_before) > 10:
                                    print(f"\033[1;31m[JSON_STRIP_DEBUG] source={source!r} raw({len(raw_before)}c)={repr(raw_before[:120])} → extracted={repr(content)}\033[0m", flush=True)
 
                        # Minimum response length check
                        if len(content.strip()) < 3:
                            print(f"{Y}[WARNING] LLM returned near-empty response ({len(content)} chars) from {provider_name}/{actual_model}. Falling back...{RESET}", flush=True)
                            continue

                        is_code_task = any(stem in source.lower() for stem in ["implementer", "experiment", "code", "builder"])
                        if is_code_task:
                            has_code = "```" in content or any(term in content for term in ["import ", "from ", "def ", "class "])
                            if not has_code or len(content) < 150:
                                print(f"{Y}[WARNING] LLM returned potential refusal or non-code response ({len(content)} chars). Falling back...{RESET}", flush=True)
                                continue

                        _collapse_count = 0
                        print(f"{G}[OK] {provider_name}/{actual_model} responded ({len(content)} chars){RESET}", flush=True)
                        return {"text": content, "content": content, "model": actual_model, "status": "success"}

                    elif resp.status_code == 404:
                        print(f"{Y}[404] {provider_name}/{actual_model} model not found. Skipping model...{RESET}", flush=True)
                        continue  # try next model on same key
                    elif resp.status_code in [401, 402, 403, 413]:
                        print(f"{R}[{resp.status_code}] {provider_name}/{actual_model} auth/payload/billing error. Blacklisting key {attempt+1} permanently.{RESET}", flush=True)
                        _dead_keys.add((provider_name, attempt))
                        break  # skip remaining models for this key
                    elif resp.status_code in [429, 500, 502, 503, 504]:
                        print(f"{Y}[{resp.status_code}] {provider_name}/{actual_model} rate-limited. Cooling model {actual_model} on key {attempt+1} for {COOLDOWN_SECONDS}s...{RESET}", flush=True)
                        _key_cooldowns[cooldown_key] = time.time()
                        continue  # try next model on the same key!
                    else:
                        print(f"{R}[ERROR] {resp.status_code}: {resp.text[:150]}{RESET}", flush=True)
                        continue
                except requests.exceptions.Timeout:
                    print(f"{R}[TIMEOUT] {provider_name}/{actual_model} timed out after {req_timeout}s{RESET}", flush=True)
                    continue  # try next model
                except Exception as e:
                    print(f"{R}[EXCEPTION] {provider_name}/{actual_model}: {e}{RESET}", flush=True)
                    continue

    # Escalating circuit breaker fallback
    _collapse_count += 1
    backoff = min(30 * _collapse_count, 90)
    print(f"{R}[ALL_MANIFOLDS_COLLAPSED] All providers failed (collapse #{_collapse_count}). Sleeping {backoff}s circuit-breaker...{RESET}", flush=True)
    time.sleep(backoff)
    return {"text": "{}", "error": "ALL_MANIFOLDS_COLLAPSED"}


# Hijack the LLM Manager only when executed as main script (never on module import)
def patched_run_sync(self, prompt, **kwargs):
    _detect_caller_source(kwargs)
    return _sovereign_redirect_call(prompt, **kwargs)

async def patched_run_async(self, prompt, **kwargs):
    _detect_caller_source(kwargs)
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: _sovereign_redirect_call(prompt, **kwargs))


async def run_research():
    try:
        # [FIX #4] REMOVED: os.environ["ANTHROPIC_API_KEY"] = ""
        # [FIX #4] REMOVED: os.environ["OPENAI_API_KEY"] = ""
        # These lines were destroying paid API keys loaded from .env.

        log_path = "ULTRON_V260_QWEN397B_PULSE.log"
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[logging.FileHandler(log_path), logging.StreamHandler(sys.stdout)]
        )
        logger = logging.getLogger("real_1hr_run")

        logger.info("="*80)
        logger.info("  [IGNITION] SOVEREIGN DISCOVERY (V260.0) - QWEN3.5-397B PRIMARY  ")
        logger.info(f"  [SESSION]  {SESSION_ID}")
        logger.info("  [BRAIN]    NIM/Qwen3.5-397B → Groq → Google → OpenRouter")
        logger.info("="*80)

        orchestrator = DeepResearchOrchestrator(
            research_question=(
                "Develop a novel Neural Architecture Search (NAS) method to optimize a "
                "Vision Transformer backbone on the CIFAR-100 dataset. "
                "Goal: Achieve <0.5% accuracy drop with 60% reduction in FLOPs/Params. "
                "MUST use local data at data/cifar100/."
            ),
            domain="machine_learning",
            session_id=SESSION_ID,
            max_cycles=5,
            max_runtime_hours=1.0,
            max_parallel=10
        )

        logger.info(" [SWARM] Rehydrating World Model from V245 seeds...")
        await orchestrator.run_async()

    except Exception as e:
        traceback.print_exc()


if __name__ == "__main__":
    LLMManager.run = patched_run_sync
    LLMManager.run_async = patched_run_async
    asyncio.run(run_research())
