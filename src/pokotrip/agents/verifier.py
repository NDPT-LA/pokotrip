"""Kuro (Verifier) — deduplicates, checks geo distance, and fuses social buzz onto map places."""

from __future__ import annotations

import re

from pokotrip.agents.base import BaseCrewAgent
from pokotrip.models import GeoCenter, PlaceCandidate, SocialSignal
from pokotrip.tools.routing import haversine_km

WORD_RE = re.compile(r"[a-zA-ZÀ-ỹ0-9]{3,}")


def _normalize_name(name: str) -> str:
    return " ".join(re.sub(r"[^a-zA-ZÀ-ỹ0-9\s]", " ", name.lower()).split())


class VerifierAgent(BaseCrewAgent):
    name = "Kuro"
    role = "Verifier"
    emoji = "🔍"

    async def run(
        self,
        center: GeoCenter,
        candidates: list[PlaceCandidate],
        signals: list[SocialSignal],
        curated_fallback: list[PlaceCandidate] | None = None,
    ) -> list[PlaceCandidate]:
        await self.say(
            "verify",
            f"Đang đối chiếu {len(candidates)} địa điểm bản đồ với {len(signals)} tín hiệu TikTok/MXH...",
        )

        # Merge curated verified gems first if present for this destination
        pool: list[PlaceCandidate] = list(curated_fallback or []) + list(candidates)
        deduped: list[PlaceCandidate] = []
        seen_norm: set[str] = set()

        for place in pool:
            dist = haversine_km(center.lat, center.lon, place.lat, place.lon)
            if dist > 18.0:
                continue
            norm = _normalize_name(place.name)
            if not norm or norm in seen_norm:
                continue
            # Also skip near-identical coordinates + overlapping word
            too_close = False
            for existing in deduped:
                if haversine_km(existing.lat, existing.lon, place.lat, place.lon) < 0.05:
                    if _normalize_name(existing.name)[:6] == norm[:6]:
                        too_close = True
                        break
            if too_close:
                continue
            seen_norm.add(norm)
            deduped.append(place.model_copy(deep=True))

        # Cross-match social signals onto verified places
        boosted_count = 0
        for place in deduped:
            tokens = {t.lower() for t in WORD_RE.findall(place.name) if len(t) >= 4}
            matched: list[SocialSignal] = list(place.social_signals)
            for sig in signals:
                haystack = f"{sig.title} {sig.snippet}".lower()
                if place.name.lower() in haystack or (len(tokens) >= 2 and sum(1 for t in tokens if t in haystack) >= 2):
                    if all(s.url != sig.url for s in matched):
                        matched.append(sig)
            if matched:
                place.social_signals = matched[:3]
                top_score = max(s.viral_score for s in matched)
                place.social_buzz_score = max(place.social_buzz_score, top_score)
                place.trust_tier = "verified_map_and_social"
                if not place.social_reason:
                    tags = []
                    for s in matched:
                        tags.extend(s.buzz_tags)
                    uniq_tags = list(dict.fromkeys(tags))[:3]
                    place.social_reason = f"Đang được nhắc nhiều trên MXH ({', '.join(uniq_tags)})"
                for tag in matched[0].buzz_tags:
                    if tag not in place.vibe_tags:
                        place.vibe_tags.insert(0, tag)
                place.vibe_tags = place.vibe_tags[:5]
                boosted_count += 1

        # Sort by quality: verified_map_and_social > rating > social_buzz_score > proximity to center
        deduped.sort(
            key=lambda p: (
                1 if p.trust_tier == "verified_map_and_social" else 0,
                p.social_buzz_score,
                (p.rating or 4.3) / 5.0,
                -haversine_km(center.lat, center.lon, p.lat, p.lon) * 0.02,
            ),
            reverse=True,
        )

        await self.say(
            "verify",
            f"Đã lọc còn {len(deduped)} địa điểm sạch, toạ độ chuẩn ({boosted_count} điểm khớp trend MXH & bản đồ).",
            {"verified_count": len(deduped), "social_matched": boosted_count},
        )
        return deduped
