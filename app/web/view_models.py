"""Typed view models used by the server-rendered frontend."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class MetricCardViewModel:
    """Compact metric card shown in hero and result summaries."""

    label: str
    value: str
    caption: str


@dataclass(slots=True, frozen=True)
class QuickActionViewModel:
    """Small helper action used to prefill a lookup form."""

    label: str
    value: str
    description: str


@dataclass(slots=True, frozen=True)
class InsightCardViewModel:
    """Operational insight card for dashboard side content."""

    title: str
    value: str
    description: str


@dataclass(slots=True, frozen=True)
class HistoryRowViewModel:
    """Flattened history table row for dashboard and result sidebars."""

    id: str
    ip_address: str
    location: str
    timezone: str
    isp: str
    coordinates: str
    requested_at_label: str
    requested_at_iso: str


@dataclass(slots=True, frozen=True)
class DashboardPageViewModel:
    """Dashboard page content prepared for the template layer."""

    eyebrow: str
    title: str
    description: str
    lookup_value: str
    lookup_hint: str
    history_caption: str
    lookup_examples: tuple[QuickActionViewModel, ...]
    metrics: tuple[MetricCardViewModel, ...]
    insights: tuple[InsightCardViewModel, ...]
    workflow_points: tuple[str, ...]
    history_rows: tuple[HistoryRowViewModel, ...]
    has_latest_result: bool


@dataclass(slots=True, frozen=True)
class AuthFeatureViewModel:
    """Feature card shown alongside auth forms."""

    title: str
    description: str


@dataclass(slots=True, frozen=True)
class AuthPageViewModel:
    """Login or registration page content."""

    eyebrow: str
    title: str
    description: str
    form_action: str
    submit_label: str
    submit_description: str
    username_value: str
    username_help: str
    password_help: str
    alternate_prompt: str
    alternate_href: str
    alternate_label: str
    features: tuple[AuthFeatureViewModel, ...]


@dataclass(slots=True, frozen=True)
class DetailItemViewModel:
    """Labeled detail item rendered inside a detail section."""

    label: str
    value: str
    href: str | None = None
    monospace: bool = False


@dataclass(slots=True, frozen=True)
class DetailSectionViewModel:
    """Grouped result details."""

    title: str
    description: str
    items: tuple[DetailItemViewModel, ...]


@dataclass(slots=True, frozen=True)
class ResultPageViewModel:
    """Lookup result page content."""

    eyebrow: str
    title: str
    description: str
    context_note: str
    highlight_metrics: tuple[MetricCardViewModel, ...]
    detail_sections: tuple[DetailSectionViewModel, ...]
    related_history: tuple[HistoryRowViewModel, ...]
    provider_payload_json: str
    back_href: str
    back_label: str
    primary_action_href: str | None
    primary_action_label: str | None
