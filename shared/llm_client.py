"""
BankPulse AI - Unified LLM Client Layer
Provides structured AI reasoning with automatic fallback between:
1. Google Gemini (gemini-3.6-flash / gemini-3.7-flash / gemini-2.5-pro)
2. OpenAI (gpt-4o / gpt-4o-mini)
3. Groq (llama-3.3-70b)
4. Deterministic Rule-Based Fallback (Offline / Demo Mode)
"""

import os
import json
import re
import requests
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv

# Load .env if present
load_dotenv()


class BankPulseLLMClient:
    """
    Multi-provider LLM Client for BankPulse AI.
    Handles structured reasoning, explainability, interventions, and learning insights.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        provider: Optional[str] = None,
        model_name: Optional[str] = None,
    ):
        # Resolve API Key
        self.api_key = (
            api_key
            or os.getenv("GEMINI_API_KEY")
            or os.getenv("OPENAI_API_KEY")
            or os.getenv("GROQ_API_KEY")
            or ""
        ).strip()

        # Resolve Provider
        if provider:
            self.provider = provider.lower()
        elif self.api_key.startswith("AQ.") or self.api_key.startswith("AIzaSy") or os.getenv("GEMINI_API_KEY"):
            self.provider = "gemini"
        elif self.api_key.startswith("sk-") or os.getenv("OPENAI_API_KEY"):
            self.provider = "openai"
        elif self.api_key.startswith("gsk_") or os.getenv("GROQ_API_KEY"):
            self.provider = "groq"
        elif self.api_key:
            self.provider = "gemini"
        else:
            self.provider = "demo"

        self.model_name = model_name or ("gemini-3.6-flash" if self.provider == "gemini" else "gpt-4o-mini")
        self.mode = "LLM-ENABLED" if (self.api_key and self.provider != "demo") else "DEMO / RULE-BASED"
        self._cache: Dict[str, Any] = {}

    def get_status(self) -> Dict[str, str]:
        """Returns the current AI provider and operational mode."""
        return {
            "mode": self.mode,
            "provider": self.provider.upper() if self.mode == "LLM-ENABLED" else "RULE-BASED (OFFLINE)",
            "model": self.model_name,
            "has_key": bool(self.api_key),
        }

    def _call_gemini_rest(self, prompt: str, system_prompt: str = "") -> str:
        """Invokes Google Gemini REST API directly with gemini-3.6-flash."""
        try:
            model_id = self.model_name or "gemini-3.6-flash"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={self.api_key}"
            
            full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": full_prompt}
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.2,
                    "responseMimeType": "application/json" if "json" in prompt.lower() else "text/plain",
                }
            }

            headers = {"Content-Type": "application/json"}
            resp = requests.post(url, headers=headers, json=payload, timeout=15)
            
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "")
            else:
                print(f"[BankPulse Gemini Error] HTTP {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            print(f"[BankPulse LLM Warning] Gemini call failed: {e}. Falling back to rule-based.")

        return ""

    def _call_openai(self, prompt: str, system_prompt: str = "") -> str:
        """Invokes OpenAI API."""
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            model_id = self.model_name or "gpt-4o-mini"
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            resp = client.chat.completions.create(
                model=model_id,
                messages=messages,
                response_format={"type": "json_object"} if "json" in prompt.lower() else None,
                temperature=0.2,
            )
            return resp.choices[0].message.content or ""
        except Exception as e:
            print(f"[BankPulse LLM Warning] OpenAI call failed: {e}. Falling back to rule-based.")
            return ""

    def _extract_json(self, text: str) -> Optional[Dict[str, Any]]:
        """Safely parses JSON from LLM output, extracting from codeblocks if necessary."""
        if not text:
            return None
        text = text.strip()
        try:
            return json.loads(text)
        except Exception:
            pass

        # Try regex search for ```json ... ```
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except Exception:
                pass

        # Try finding first { and last }
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except Exception:
                pass

        return None

    # =========================================================================
    # CORE AI REASONING TASKS FOR MEMBER 3
    # =========================================================================

    def generate_explainability(
        self,
        rank: int,
        issue_name: str,
        journey: str,
        product: str,
        var_str: str,
        conf_pct: str,
        eff_pct: str,
        effort_sp: int,
        evi: float,
        recurrence_multiplier: float,
        fallback: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generates executive explainability ('Why is this #1?', sensitivity triggers)."""
        if self.mode == "DEMO / RULE-BASED":
            return fallback

        cache_key = f"expl_{rank}_{issue_name}_{var_str}_{conf_pct}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        sys_prompt = "You are an expert Chief Product Officer in Digital Banking / Fintech. Provide crisp, high-conviction explanations for evidence-based prioritization."
        prompt = f"""
Given this prioritized banking issue:
- Rank: #{rank}
- Issue: {issue_name}
- Journey: {journey} | Product: {product}
- Corroborated Evidence Confidence: {conf_pct} (EVI: {evi:.1f}%)
- Recurrence Multiplier: {recurrence_multiplier:.1f}x across customer channels
- Total Value-at-Risk (VaR): {var_str}
- Engineering Effort: {effort_sp} Story Points
- Expected Remediation Effectiveness: {eff_pct}

Produce a JSON response with exactly:
{{
  "why_ranked_here": "2-sentence compelling executive explanation answering 'Why is this ranked #{rank}?'",
  "what_could_move_it_up": ["Specific trigger 1 (e.g. telemetry error surge)", "Specific trigger 2"],
  "what_could_move_it_down": ["Specific trigger 1 (e.g. root cause refuted)", "Specific trigger 2"]
}}
Return only valid JSON.
"""
        raw = ""
        if self.provider == "gemini":
            raw = self._call_gemini_rest(prompt, sys_prompt)
        elif self.provider == "openai":
            raw = self._call_openai(prompt, sys_prompt)

        parsed = self._extract_json(raw)
        if parsed and "why_ranked_here" in parsed:
            self._cache[cache_key] = parsed
            return parsed

        return fallback

    def generate_intervention_proposal(
        self,
        issue_name: str,
        journey: str,
        product: str,
        feature: str,
        root_cause: str,
        failure_domain: str,
        var_str: str,
        fallback: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generates tailored engineering remediation proposal using the LLM."""
        if self.mode == "DEMO / RULE-BASED":
            return fallback

        cache_key = f"inv_{issue_name}_{failure_domain}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        sys_prompt = "You are a Principal Banking Systems Architect. Propose precise, resilient engineering fixes."
        prompt = f"""
Issue: {issue_name} ({journey} -> {product} -> {feature})
Failure Domain: {failure_domain}
Hypothesized Root Cause: {root_cause}
Exposed Value-at-Risk: {var_str}

Synthesize a high-leverage technical remediation proposal in JSON:
{{
  "title": "Concise engineering title",
  "recommended_fix": "Technical implementation instructions (e.g. circuit breaker, idempotency, async worker, cache)",
  "target_kpi": "Specific measurable target (e.g. Reduce timeout tickets by >=50% within 14 days)",
  "validation_method": "How QA/SRE will verify the fix using telemetry logs"
}}
Return only valid JSON.
"""
        raw = ""
        if self.provider == "gemini":
            raw = self._call_gemini_rest(prompt, sys_prompt)
        elif self.provider == "openai":
            raw = self._call_openai(prompt, sys_prompt)

        parsed = self._extract_json(raw)
        if parsed and "recommended_fix" in parsed:
            self._cache[cache_key] = parsed
            return parsed

        return fallback
