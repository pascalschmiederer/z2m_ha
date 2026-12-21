"""Validated diagnostic preferences, independent of telemetry collection."""
from copy import deepcopy
import math
import re

# key: default, minimum, maximum, label, corresponding legacy constant
FIELDS = {
    "response_ms": (400, 0, 60000, "Typical response limit (ms)", "LATENCY_SLOW_P50_MS"),
    "response_p95_ms": (1000, 0, 60000, "95th percentile response limit (ms)", "LATENCY_SLOW_P95_MS"),
    "watch_ms": (200, 0, 60000, "Occasional delay: typical (ms)", "LATENCY_WATCH_P50_MS"),
    "watch_p95_ms": (500, 0, 60000, "Occasional delay: 95th percentile (ms)", "LATENCY_WATCH_P95_MS"),
    "retry_pct": (20, 0, 100, "Command retry limit (%)", "LATENCY_UNRELIABLE_RETRY_RATIO"),
    "link_retry_pct": (30, 0, 100, "Coordinator retry limit (%)", "LATENCY_ZS_RETRY_RATIO"),
    "failed_pct": (10, 0, 100, "Failed commands limit (%)", "LATENCY_UNRELIABLE_FAIL_RATIO"),
    "failing_pct": (50, 0, 100, "Severe failed commands limit (%)", "LATENCY_FAILING_RATIO"),
    "lost_pct": (2, 0, 100, "Lost reports limit (%)", "LATENCY_LOSING_MIN_PCT"),
    "min_rssi": (-85, -130, 0, "Minimum RSSI (dBm)", "LATENCY_ZS_WEAK_RSSI"),
    "min_lqi": (55, 0, 255, "Minimum LQI", "LATENCY_LINK_WEAK_LQI"),
    "max_hops": (4, 1, 32, "Hop limit", "LATENCY_FAR_HOPS"),
    "min_samples": (5, 1, 1000000, "Minimum samples", "LATENCY_MIN_SAMPLES"),
    "route_changes": (20, 0, 1000000, "Route changes per hour", "LATENCY_ROUTE_EVENTS_PER_HOUR"),
    "rejoins": (1, 1, 1000000, "Rejoins per health window", None),
}
WARNINGS = ["slow", "watch", "failing", "unreliable", "losing_reports", "held_back", "slow_route",
            "route_unstable", "path_varies", "far", "behind_weak_relay", "link_retries", "weak_signal",
            "dup_repeats", "rejoins", "address_changes", "silent", "offline", "not_answering"]
WARNING_LABELS = {
    "slow": "Slow to answer", "watch": "Slow at times",
    "failing": "Many failed commands", "unreliable": "Failed commands or retries",
    "losing_reports": "Lost reports", "held_back": "Reports held back",
    "slow_route": "Behind a slow relay", "route_unstable": "Route keeps changing",
    "path_varies": "Messages use different relays", "far": "Too many hops",
    "behind_weak_relay": "Behind a weak relay", "link_retries": "Coordinator retries",
    "weak_signal": "Weak signal", "dup_repeats": "Repeated messages",
    "rejoins": "Left and rejoined", "address_changes": "Changed network address",
    "silent": "Router silent since health reset", "offline": "Device offline",
    "not_answering": "Device not answering",
}
PRESETS = {"routers": "Dedicated routers", "plugs": "Smart plugs", "lights": "Lights",
           "presence": "Motion and presence sensors", "temperature": "Temperature sensors",
           "thermostats": "Thermostats"}


def initial():
    return {"defaults": {}, "profiles": {k: {"name": v, "settings": {}} for k, v in PRESETS.items()}, "devices": {}}


def validate_settings(value):
    if not isinstance(value, dict) or set(value) - (set(FIELDS) | {"background", "excluded_warnings"}):
        raise ValueError("Unknown diagnostic setting")
    out = {}
    for key, val in value.items():
        if val is None or val == "":
            continue  # empty fields inherit
        if key == "background":
            if not isinstance(val, bool):
                raise ValueError("Background checks must be enabled or disabled")
        elif key == "excluded_warnings":
            if not isinstance(val, list) or any(x not in WARNINGS for x in val):
                raise ValueError("Unknown warning exclusion")
            val = sorted(set(val))
        else:
            _, low, high, label, _ = FIELDS[key]
            if isinstance(val, bool) or not isinstance(val, (float, int)) or not math.isfinite(val) or not low <= val <= high:
                raise ValueError(f"{label} must be between {low} and {high}")
            if key in {"min_samples", "max_hops", "rejoins", "route_changes", "min_lqi"} and val != int(val):
                raise ValueError(f"{label} must be a whole number")
        out[key] = val
    return out


def validate(value):
    if not isinstance(value, dict) or set(value) - {"defaults", "profiles", "devices"}:
        raise ValueError("Invalid diagnostics configuration")
    result = {"defaults": validate_settings(value.get("defaults", {})), "profiles": {}, "devices": {}}
    profiles, devices = value.get("profiles", {}), value.get("devices", {})
    if not isinstance(profiles, dict) or not isinstance(devices, dict) or len(profiles) > 100 or len(devices) > 2000:
        raise ValueError("Too many profiles or devices")
    for key, profile in profiles.items():
        if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", key) or not isinstance(profile, dict):
            raise ValueError("Invalid profile identifier")
        name = profile.get("name")
        if set(profile) - {"name", "settings"} or not isinstance(name, str) or not name.strip() or len(name) > 100:
            raise ValueError("A profile needs a name (up to 100 characters)")
        result["profiles"][key] = {"name": name.strip(), "settings": validate_settings(profile.get("settings", {}))}
    for ieee, device in devices.items():
        if not isinstance(ieee, str) or not re.fullmatch(r"0x[0-9a-f]{16}", ieee) or not isinstance(device, dict):
            raise ValueError("Devices must be identified by IEEE address")
        profile = device.get("profile")
        if set(device) - {"profile", "settings"} or (profile is not None and (not isinstance(profile, str) or profile not in result["profiles"])):
            raise ValueError("Unknown device profile")
        result["devices"][ieee] = {"profile": profile, "settings": validate_settings(device.get("settings", {}))}
    # Validate effective combinations too; no partial update can be applied.
    for ieee in [None, *result["devices"]]:
        settings = resolve(result, ieee)
        if settings["watch_ms"] > settings["response_ms"] or settings["watch_p95_ms"] > settings["response_p95_ms"]:
            raise ValueError("Occasional delay thresholds must not exceed slow response thresholds")
        if settings["failed_pct"] > settings["failing_pct"]:
            raise ValueError("Severe failure threshold must not be below the failure threshold")
    for profile in result["profiles"].values():
        resolve_value = _resolve_layers(result["defaults"], profile["settings"])
        if resolve_value["watch_ms"] > resolve_value["response_ms"] or resolve_value["watch_p95_ms"] > resolve_value["response_p95_ms"] or resolve_value["failed_pct"] > resolve_value["failing_pct"]:
            raise ValueError("Inconsistent profile thresholds")
    return result


def _resolve_layers(*layers):
    overrides = {key: value for layer in layers for key, value in layer.items()}
    settings = {"custom_min_samples": "min_samples" in overrides,
                **{k: v[0] for k, v in FIELDS.items()}, "background": True,
                "excluded_warnings": [], **overrides}
    # A configured acceptable response time must not retain a hidden, lower yellow
    # threshold. Explicit occasional-delay settings still inherit independently.
    for watch, response in (("watch_ms", "response_ms"), ("watch_p95_ms", "response_p95_ms")):
        if response in overrides and watch not in overrides:
            settings[watch] = settings[response]
    return deepcopy(settings)


def resolve(config, ieee):
    device = config["devices"].get(ieee, {})
    profile = config["profiles"].get(device.get("profile"), {})
    return _resolve_layers(config["defaults"], profile.get("settings", {}), device.get("settings", {}))


def describe(config):
    return {**deepcopy(config), "fields": {k: {"default": v[0], "min": v[1], "max": v[2], "label": v[3]} for k, v in FIELDS.items()},
            "warnings": WARNINGS.copy(), "warning_labels": WARNING_LABELS.copy()}


def minimum(settings, legacy):
    return settings["min_samples"] if settings.get("custom_min_samples") else legacy
