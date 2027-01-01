"""Policy-based model router with explicit local-only guarantees and explanations."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import RoutingError
from app.core.money import estimate_max_request_cost_nano
from app.models.entities import ModelConfig, RoutingSettings
from app.providers.registry import get_provider_adapter

VALID_POLICIES = {
    "local_first",
    "local_only",
    "cloud_only",
    "budget_aware_fallback",
    "lowest_cost",
}


@dataclass(slots=True)
class RoutingCandidate:
    model: ModelConfig
    reason: str
    estimated_cost_nano_usd: int
    is_fallback: bool = False


class ModelRouter:
    """Selects eligible configured models while strictly respecting local-only rules."""

    def _eligible_models(
        self,
        db: Session,
        *,
        is_demo: bool,
        requested_model: str | None = None,
    ) -> list[ModelConfig]:
        query = (
            select(ModelConfig)
            .options(joinedload(ModelConfig.provider))
            .where(ModelConfig.enabled.is_(True))
        )
        all_models = list(db.scalars(query).all())

        eligible: list[ModelConfig] = []
        for model in all_models:
            provider = model.provider
            if provider is None or not provider.enabled:
                continue
            # Keep demo mode completely isolated from real provider traffic.
            if is_demo:
                if provider.provider_type != "mock":
                    continue
            else:
                if provider.provider_type == "mock":
                    continue
                adapter = get_provider_adapter(
                    provider.provider_type,
                    base_url=provider.base_url,
                    timeout_seconds=provider.timeout_seconds,
                )
                if not adapter.is_configured():
                    continue
            eligible.append(model)

        if requested_model:
            matched = [
                m
                for m in eligible
                if m.model_name == requested_model or m.id == requested_model
            ]
            return matched

        return eligible

    def _estimate(
        self,
        model: ModelConfig,
        prompt: str,
        system_prompt: str | None,
        max_output_tokens: int,
    ) -> int:
        if model.is_local:
            return 0
        _, max_cost = estimate_max_request_cost_nano(
            prompt=prompt,
            system_prompt=system_prompt,
            max_output_tokens=max_output_tokens,
            input_cost_per_1m_nano_usd=model.input_cost_per_1m_nano_usd,
            output_cost_per_1m_nano_usd=model.output_cost_per_1m_nano_usd,
        )
        return max_cost

    def pick_local_fallback(
        self,
        db: Session,
        *,
        is_demo: bool,
        routing_settings: RoutingSettings,
        exclude_model_id: str | None = None,
    ) -> RoutingCandidate | None:
        eligible = self._eligible_models(db, is_demo=is_demo)
        locals_only = [m for m in eligible if m.is_local and m.id != exclude_model_id]
        if not locals_only:
            return None
        preferred = routing_settings.preferred_local_model
        chosen = next((m for m in locals_only if m.model_name == preferred), locals_only[0])
        return RoutingCandidate(
            model=chosen,
            reason=(
                f"Budget-aware fallback rerouted request to local model '{chosen.model_name}' "
                "because active cloud budget could not cover the estimated maximum cost."
            ),
            estimated_cost_nano_usd=0,
            is_fallback=True,
        )

    def select_model(
        self,
        db: Session,
        *,
        policy: str,
        is_demo: bool,
        routing_settings: RoutingSettings,
        prompt: str,
        system_prompt: str | None,
        max_output_tokens: int,
        requested_model: str | None = None,
    ) -> RoutingCandidate:
        if policy not in VALID_POLICIES:
            raise RoutingError(
                f"Unsupported routing policy '{policy}'.",
                error_code="invalid_routing_policy",
                status_code=422,
            )

        # Global local-only switch overrides any request asking for cloud routing.
        effective_policy = "local_only" if routing_settings.local_only_global else policy
        forced_local_note = (
            " (enforced by global local-only setting)"
            if routing_settings.local_only_global and policy != "local_only"
            else ""
        )

        # Explicit model requested by user/SDK
        if requested_model:
            explicit = self._eligible_models(db, is_demo=is_demo, requested_model=requested_model)
            if not explicit:
                mode_label = "demo" if is_demo else "real"
                raise RoutingError(
                    f"Requested model '{requested_model}' is not enabled or configured in "
                    f"{mode_label} mode.",
                    error_code="model_unavailable",
                    status_code=400 if is_demo else 503,
                )
            model = explicit[0]
            if effective_policy == "local_only" and not model.is_local:
                raise RoutingError(
                    f"Local-only policy refused hosted model '{model.model_name}'"
                    f"{forced_local_note}. "
                    "A local-only prompt is never sent to a hosted provider.",
                    error_code="local_only_violation",
                    status_code=403,
                )
            if effective_policy == "cloud_only" and model.is_local:
                raise RoutingError(
                    f"Cloud-only policy refused local model '{model.model_name}'.",
                    error_code="cloud_only_violation",
                    status_code=400,
                )
            est = self._estimate(model, prompt, system_prompt, max_output_tokens)
            return RoutingCandidate(
                model=model,
                reason=(
                    f"Explicit model selection '{model.model_name}' under "
                    f"{effective_policy} policy{forced_local_note}."
                ),
                estimated_cost_nano_usd=est,
            )

        eligible = self._eligible_models(db, is_demo=is_demo)
        if not eligible:
            if is_demo:
                raise RoutingError(
                    "No demo mock models are enabled. Seed or enable mock models in Providers.",
                    error_code="no_demo_models",
                    status_code=503,
                )
            raise RoutingError(
                "No real provider models are configured and enabled. Start Ollama locally or "
                "set OPENAI_API_KEY in your environment, or switch to Demo mode.",
                error_code="no_providers_configured",
                status_code=503,
            )

        local_models = [m for m in eligible if m.is_local]
        cloud_models = [m for m in eligible if not m.is_local]

        def pick_preferred(pool: list[ModelConfig], preferred_name: str | None) -> ModelConfig:
            if preferred_name:
                hit = next((m for m in pool if m.model_name == preferred_name), None)
                if hit:
                    return hit
            return sorted(
                pool,
                key=lambda m: (
                    self._estimate(m, prompt, system_prompt, max_output_tokens),
                    m.model_name,
                ),
            )[0]

        if effective_policy == "local_only":
            if not local_models:
                raise RoutingError(
                    "Local-only policy cannot be satisfied because no local model is enabled "
                    f"and available{forced_local_note}. The prompt was NOT sent to a cloud "
                    "provider.",
                    error_code="no_local_model_available",
                    status_code=503,
                )
            chosen = pick_preferred(local_models, routing_settings.preferred_local_model)
            return RoutingCandidate(
                model=chosen,
                reason=(
                    f"Local-only policy selected local model '{chosen.model_name}'"
                    f"{forced_local_note}."
                ),
                estimated_cost_nano_usd=0,
            )

        if effective_policy == "cloud_only":
            if not cloud_models:
                raise RoutingError(
                    "Cloud-only policy cannot be satisfied because no hosted cloud provider is "
                    "configured and enabled.",
                    error_code="no_cloud_model_available",
                    status_code=503,
                )
            chosen = pick_preferred(cloud_models, routing_settings.preferred_cloud_model)
            return RoutingCandidate(
                model=chosen,
                reason=(
                    f"Cloud-only policy selected hosted model '{chosen.model_name}' "
                    f"({chosen.provider.name})."
                ),
                estimated_cost_nano_usd=self._estimate(
                    chosen, prompt, system_prompt, max_output_tokens
                ),
            )

        if effective_policy == "local_first":
            if local_models:
                chosen = pick_preferred(local_models, routing_settings.preferred_local_model)
                return RoutingCandidate(
                    model=chosen,
                    reason=(
                        f"Local-first policy selected local model '{chosen.model_name}' "
                        "to keep hosted API spend at zero."
                    ),
                    estimated_cost_nano_usd=0,
                )
            chosen = pick_preferred(cloud_models, routing_settings.preferred_cloud_model)
            return RoutingCandidate(
                model=chosen,
                reason=(
                    "Local-first policy fell back to lowest-cost cloud model "
                    f"'{chosen.model_name}' because no local model was available."
                ),
                estimated_cost_nano_usd=self._estimate(
                    chosen, prompt, system_prompt, max_output_tokens
                ),
                is_fallback=True,
            )

        if effective_policy == "budget_aware_fallback":
            if cloud_models:
                chosen = pick_preferred(cloud_models, routing_settings.preferred_cloud_model)
                return RoutingCandidate(
                    model=chosen,
                    reason=(
                        f"Budget-aware policy selected hosted model '{chosen.model_name}' "
                        "(local fallback armed if budget is insufficient)."
                    ),
                    estimated_cost_nano_usd=self._estimate(
                        chosen, prompt, system_prompt, max_output_tokens
                    ),
                )
            chosen = pick_preferred(local_models, routing_settings.preferred_local_model)
            return RoutingCandidate(
                model=chosen,
                reason=(
                    f"Budget-aware policy selected local model '{chosen.model_name}' because "
                    "no hosted cloud model is configured."
                ),
                estimated_cost_nano_usd=0,
            )

        # lowest_cost
        ranked = sorted(
            eligible,
            key=lambda m: (
                0 if m.is_local else 1,
                self._estimate(m, prompt, system_prompt, max_output_tokens),
                m.model_name,
            ),
        )
        chosen = ranked[0]
        return RoutingCandidate(
            model=chosen,
            reason=(
                f"Lowest-cost policy selected '{chosen.model_name}' "
                f"({'local' if chosen.is_local else chosen.tier})."
            ),
            estimated_cost_nano_usd=self._estimate(
                chosen, prompt, system_prompt, max_output_tokens
            ),
        )
