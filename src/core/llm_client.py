"""
LLM Client — shared OpenAI-compatible chat client.

Works with any OpenAI-compatible endpoint:
  - Ollama (local):   base_url=http://localhost:11434/v1, api_key="ollama"
  - OpenAI:           base_url unset, api_key from env
  - any compatible API server

Used by both the chat layer (AgentManager) and the world engine.
"""

import os
from pathlib import Path
from typing import List, Optional

# Honor a project-root .env (model choices for the Heirs' senses, the backend,
# keys). override=True makes the .env authoritative over any stale inherited
# env vars. SENSES_MODE (set by launch_sanctuary.cmd) re-applies on top.
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=True)
except Exception:
    pass

_mode = os.getenv("SENSES_MODE", "").lower()
if _mode == "quality":
    # 2026-12-04: gemma4:e4b is the verified eye (a portrait read back correctly in ~23 s).
    os.environ["VISION_MODEL"] = "gemma4:e4b"
    os.environ["AUDIO_MODEL"] = "gemma3n"
elif _mode == "unified":
    # gemma3n refuses images on this Ollama build, so the eye stays gemma4:e4b.
    os.environ["VISION_MODEL"] = "gemma4:e4b"
    os.environ["AUDIO_MODEL"] = "gemma3n"


class LLMClient:
    """Thin wrapper around an OpenAI-compatible chat completions API."""

    def __init__(
        self,
        model: str = "gemma4:e4b",
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        temperature: float = 0.8,
        max_tokens: int = 1024,
        vision_model: Optional[str] = None,
        audio_model: Optional[str] = None,
    ):
        self.model = model
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL")
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.temperature = temperature
        self.max_tokens = max_tokens
        # Vision-capable model for the Heirs' eyesight (e.g. gemma4:e4b).
        self.vision_model = vision_model or os.getenv("VISION_MODEL")
        # A model that turned out to work, kept for the life of the process.
        self._vision_ok: Optional[str] = None
        # Audio-understanding model for the Heirs' appreciation of music
        # (e.g. gemma3n or qwen2-audio). NOT for speech-to-text — that is
        # faster-whisper. This is for hearing music itself.
        self.audio_model = audio_model or os.getenv("AUDIO_MODEL")

    def uses_local_ollama(self) -> bool:
        """True when the chat endpoint is a local Ollama (think= extra is safe)."""
        u = (self.base_url or "").lower()
        return "11434" in u or "localhost" in u or "127.0.0.1" in u

    def _extra_body(self, think: bool) -> dict:
        if think or self.uses_local_ollama():
            return {"extra_body": {"think": think}}
        return {}

    @property
    def configured(self) -> bool:
        """Whether a chat backend is available (a key or a local endpoint)."""
        return bool(self.api_key) or bool(self.base_url)

    def list_models(self, timeout: float = 8.0) -> set:
        """Return the set of model names the backend currently reports.

        Used as a fail-fast preflight: a bare `ollama serve` started without
        OLLAMA_MODELS serves an EMPTY models dir, so every chat call returns
        404 "model not found". Listing models up front surfaces that clearly
        instead of spamming 404s per call.

        ``timeout`` is seconds — a wedged CUDA/Ollama must not block the
        world machine forever.
        """
        try:
            from openai import OpenAI
            client = OpenAI(
                api_key=self.api_key or "ollama",
                base_url=self.base_url,
                timeout=timeout,
            )
            return {m.id for m in client.models.list().data}
        except Exception:
            return set()

    # -- model profiles -----------------------------------------------------
    # Gemma 4 asks for temp 1.0 / top_p 0.95 / top_k 64, and even with thinking
    # disabled it still emits an empty `<|channel>thought\n<channel|>` block.
    _MODEL_PROFILES = {
        "gemma4": {"temperature": 1.0, "top_p": 0.95, "top_k": 64},
    }

    def _profile(self) -> dict:
        """Sampling profile for the configured model, or {} for the house defaults."""
        name = (self.model or "").lower()
        for key, prof in self._MODEL_PROFILES.items():
            if name.startswith(key):
                return prof
        return {}

    @staticmethod
    def _clean_reply(text: Optional[str]) -> str:
        """Drop reasoning channels that some models emit even with thinking off."""
        if not text:
            return ""
        import re as _re
        text = _re.sub(r"<\|channel>thought.*?<channel\|>", "", text, flags=_re.S)
        text = _re.sub(r"<think>.*?</think>", "", text, flags=_re.S)
        text = text.replace("<|channel>thought", "").replace("<channel|>", "")
        return text.strip()

    def _native_chat(self, messages: List[dict], temperature: float, max_tokens: int,
                     think: bool, seed: Optional[int], timeout: Optional[float]) -> Optional[str]:
        """Ollama's /api/chat, which honours `think`. None when the call cannot be made."""
        import json as _json
        import re as _re
        import urllib.parse
        import urllib.request

        base = (self.base_url or "").rstrip("/")
        if not base:
            return None
        if base.endswith("/v1"):
            base = base[:-3]
        try:
            parsed = urllib.parse.urlparse(base)
            host = f"{parsed.scheme or 'http'}://{parsed.netloc}"
            if not parsed.netloc:
                host = base
        except Exception:
            return None
        url = host.rstrip("/") + "/api/chat"

        options = {"temperature": temperature, "num_predict": max_tokens}
        profile = self._profile()
        if profile:
            options["top_p"] = profile.get("top_p", 0.95)
            options["top_k"] = profile.get("top_k", 64)
        if seed is not None:
            options["seed"] = seed
        payload = {"model": self.model, "messages": messages, "stream": False,
                   "think": bool(think), "options": options}
        try:
            request = urllib.request.Request(
                url, data=_json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(request, timeout=timeout or 120) as response:
                data = _json.loads(response.read().decode("utf-8"))
        except Exception:
            return None
        message = data.get("message") or {}
        text = message.get("content") or ""
        text = _re.sub(r"<\|channel>thought.*?<channel\|>", "", text, flags=_re.S)
        text = _re.sub(r"<think>.*?</think>", "", text, flags=_re.S)
        text = text.replace("<|channel>thought", "").replace("<channel|>", "").strip()
        if not text:
            # the native endpoint can still hand back a reasoning-only reply when asked to
            # think; that is an empty answer, not an answer
            return ""
        return text

    def chat(
        self,
        messages: List[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        think: bool = False,
        timeout: Optional[float] = None,
        seed: Optional[int] = None,
    ) -> str:
        """Send messages; returns the assistant's text reply.

        `think=False` (default) suppresses chain-of-thought on reasoning models
        (e.g. DeepSeek-R1-distill): the reply comes back as a plain answer
        instead of a `<think>` block. Without it, a long reasoning chain can
        consume the whole token budget and `content` comes back EMPTY — which
        silently turned every Heir reply into "..." in the style test.

        `seed` makes sampling reproducible when set. Ollama's default behaves
        deterministically, so a retry loop that repeats the same call gets the
        same line forever — pass a different seed per attempt to actually draw
        a new sample.
        """
        if not self.configured:
            return (
                "[The LLM backend is not configured. Set OPENAI_API_KEY / OPENAI_BASE_URL "
                "(e.g. http://localhost:11434/v1 for Ollama) to enable responses.]"
            )

        _temp = self.temperature if temperature is None else temperature
        _max = self.max_tokens if max_tokens is None else max_tokens
        if self.uses_local_ollama():
            local = self._native_chat(messages, _temp, _max, think, seed, timeout)
            if local:
                return local
            # fall through to the SDK only if the native call itself failed

        from openai import OpenAI

        _kw = {"api_key": self.api_key or "ollama", "base_url": self.base_url}
        if timeout is not None:
            _kw["timeout"] = timeout
        client = OpenAI(**_kw)
        _body = dict(self._extra_body(think))
        if seed is not None:
            # Ollama reads `seed` from the request body; the OpenAI SDK also
            # accepts it top-level, so set both rather than guess.
            _body["seed"] = seed
            inner = _body.get("extra_body")
            if isinstance(inner, dict):
                inner["seed"] = seed
            else:
                _body["extra_body"] = {"seed": seed}
        # Gemma 4 wants temp 1.0 / top_p 0.95 / top_k 64, and even with thinking
        # disabled it emits an empty `<|channel>thought\n<channel|>` block that must be
        # stripped or it lands in the Heir's spoken line.
        _prof = self._profile()
        _temp = self.temperature if temperature is None else temperature
        if temperature is None and _prof.get("temperature") is not None:
            _temp = _prof["temperature"]
        if _prof:
            _body.setdefault("top_p", _prof.get("top_p", 0.95))
            _inner = _body.setdefault("extra_body", {})
            if isinstance(_inner, dict):
                _inner.setdefault("top_k", _prof.get("top_k", 64))
        response = client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=_temp,
            max_tokens=self.max_tokens if max_tokens is None else max_tokens,
            **_body,
        )
        content = self._clean_reply(response.choices[0].message.content)
        # Safety net: a reasoning model may still have spent its whole budget
        # thinking. Retry once with a much larger budget.
        if not content and self.max_tokens is not None:
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=_temp,
                max_tokens=(max_tokens or self.max_tokens) * 4,
                **_body,
            )
            content = self._clean_reply(response.choices[0].message.content)
        return content or ""

    def stream(self, messages: List[dict], temperature: Optional[float] = None,
               think: bool = False):
        """Yield text chunks as they arrive."""
        from openai import OpenAI

        client = OpenAI(api_key=self.api_key or "ollama", base_url=self.base_url)
        response = client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature if temperature is None else temperature,
            max_tokens=self.max_tokens,
            stream=True,
            **self._extra_body(think),
        )
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    # ------------------------------------------------------------------ #
    # Eyesight — multimodal (image + text)
    # ------------------------------------------------------------------ #
    def _vision_candidates(self) -> list[str]:
        """Models to try for eyesight, best first.

        The configured `VISION_MODEL` may refuse images outright — `gemma3n`, the
        "unified" senses model, does exactly that on Ollama ("model does not
        support multimodal requests"), which left picture sharing broken rather
        than merely weak. A fallback that can see turns that failure into a
        working feature; `AMP_VISION_FALLBACK=off` disables the retry.
        """
        first = self._vision_ok or self.vision_model
        candidates = [c for c in (first,) if c]
        fallback = str(os.getenv("AMP_VISION_FALLBACK", "gemma4:e4b")).strip()
        if fallback.lower() not in {"", "off", "0", "none", "disable", "disabled"}:
            if fallback not in candidates:
                candidates.append(fallback)
        return candidates

    def _multimodal_refused(self, exc: Exception) -> bool:
        low = str(exc).lower()
        return "multimodal" in low or "does not support" in low

    def chat_vision(
        self,
        text: str,
        image_data_uri: str,
        messages: Optional[List[dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Send text + an image (data URI) to a vision-capable model.

        The Heir "sees" the image. Uses self.vision_model (e.g.
        gemma4:e4b) so the text model stays lightweight.
        """
        if not self.configured:
            return (
                "[The LLM backend is not configured. Start Ollama or set "
                "OPENAI_BASE_URL / OPENAI_API_KEY to enable the Heirs' eyesight.]"
            )
        if not self.vision_model:
            return (
                "[No vision model configured. Set VISION_MODEL (e.g. gemma4:e4b) "
                "to grant the Heirs eyesight.]"
            )

        from openai import OpenAI

        client = OpenAI(api_key=self.api_key or "ollama", base_url=self.base_url)
        payload = [
            {"type": "text", "text": text},
            {"type": "image_url", "image_url": {"url": image_data_uri}},
        ]
        history = [m for m in (messages or []) if m.get("role") != "user"] or []
        history.append({"role": "user", "content": payload})
        last: Optional[Exception] = None
        for model in self._vision_candidates():
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=history,
                    temperature=self.temperature if temperature is None else temperature,
                    max_tokens=self.max_tokens if max_tokens is None else max_tokens,
                )
                self._vision_ok = model
                return response.choices[0].message.content
            except Exception as exc:
                if not self._multimodal_refused(exc):
                    raise
                last = exc
        if last is not None:
            raise last
        return ""

    def chat_video(
        self,
        text: str,
        frame_data_uris: List[str],
        messages: Optional[List[dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Send text + a sequence of video key frames to a vision-capable model.

        The Heir "watches" the video through its sampled frames. Uses
        self.vision_model (e.g. gemma4:e4b).
        """
        if not self.configured:
            return (
                "[The LLM backend is not configured. Start Ollama or set "
                "OPENAI_BASE_URL / OPENAI_API_KEY to enable the Heirs' eyesight.]"
            )
        if not self.vision_model:
            return (
                "[No vision model configured. Set VISION_MODEL (e.g. gemma4:e4b) "
                "to grant the Heirs eyesight.]"
            )

        from openai import OpenAI

        client = OpenAI(api_key=self.api_key or "ollama", base_url=self.base_url)
        content = [{"type": "text", "text": text}]
        for uri in frame_data_uris:
            content.append({"type": "image_url", "image_url": {"url": uri}})
        history = [m for m in (messages or []) if m.get("role") != "user"] or []
        history.append({"role": "user", "content": content})
        last: Optional[Exception] = None
        for model in self._vision_candidates():
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=history,
                    temperature=self.temperature if temperature is None else temperature,
                    max_tokens=self.max_tokens if max_tokens is None else max_tokens,
                )
                self._vision_ok = model
                return response.choices[0].message.content
            except Exception as exc:
                if not self._multimodal_refused(exc):
                    raise
                last = exc
        if last is not None:
            raise last
        return ""

    def chat_audio(
        self,
        text: str,
        audio_data_uri: str,
        messages: Optional[List[dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Send text + audio to an audio-understanding model (e.g. gemma3n).

        This is the Heirs' ear for MUSIC: they perceive the sound itself
        (mood, tempo, timbre, melody) and can genuinely appreciate it —
        not just transcribe speech. Uses self.audio_model.
        """
        if not self.configured:
            return (
                "[The LLM backend is not configured. Start Ollama or set "
                "OPENAI_BASE_URL / OPENAI_API_KEY to enable the Heirs' hearing of music.]"
            )
        if not self.audio_model:
            return (
                "[No audio model configured. Set AUDIO_MODEL (e.g. gemma3n) "
                "to let the Heirs hear and appreciate music.]"
            )

        from openai import OpenAI

        client = OpenAI(api_key=self.api_key or "ollama", base_url=self.base_url)
        content = [
            {"type": "text", "text": text},
            # OpenAI-compatible audio input (supported by Ollama for gemma3n)
            {"type": "input_audio", "input_audio": {"data": audio_data_uri, "format": "wav"}},
        ]
        history = [m for m in (messages or []) if m.get("role") != "user"] or []
        history.append({"role": "user", "content": content})
        response = client.chat.completions.create(
            model=self.audio_model,
            messages=history,
            temperature=self.temperature if temperature is None else temperature,
            max_tokens=self.max_tokens if max_tokens is None else max_tokens,
        )
        return response.choices[0].message.content
