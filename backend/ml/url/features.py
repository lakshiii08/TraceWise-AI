from __future__ import annotations

import ipaddress
import math
import re
from collections import Counter
from urllib.parse import parse_qsl, urlsplit

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin


KEYWORDS = (
    "account", "bank", "confirm", "login", "password", "payment", "secure",
    "signin", "update", "verify", "wallet",
)
FEATURE_NAMES = (
    "url_length", "host_length", "path_length", "query_length", "fragment_length",
    "dot_count", "hyphen_count", "underscore_count", "at_count", "digit_count",
    "special_count", "subdomain_count_approx", "query_parameter_count",
    "keyword_count", "uses_https", "has_ip_host", "has_port", "host_entropy",
    "percent_escape_count",
)


def lexical_row(value: str) -> list[float]:
    text = str(value).strip()
    candidate = text if "://" in text else "//" + text
    try:
        parts = urlsplit(candidate)
        host = (parts.hostname or "").lower()
        labels = [part for part in host.split(".") if part]
        try:
            ipaddress.ip_address(host)
            has_ip = 1.0
        except ValueError:
            has_ip = 0.0
        counts = Counter(host)
        entropy = -sum((n / max(1, len(host))) * math.log2(n / max(1, len(host))) for n in counts.values())
        try:
            has_port = float(parts.port is not None)
        except ValueError:
            has_port = 0.0
        return [
            float(len(text)), float(len(host)), float(len(parts.path)), float(len(parts.query)),
            float(len(parts.fragment)), float(text.count(".")), float(text.count("-")),
            float(text.count("_")), float(text.count("@")),
            float(sum(char.isdigit() for char in text)),
            float(sum(not char.isalnum() for char in text)),
            float(max(0, len(labels) - 2)), float(len(parse_qsl(parts.query, keep_blank_values=True))),
            float(sum(word in text.casefold() for word in KEYWORDS)),
            float(parts.scheme.casefold() == "https"), has_ip, has_port, float(entropy),
            float(len(re.findall(r"%[0-9a-fA-F]{2}", text))),
        ]
    except (ValueError, TypeError):
        return [float(len(text)), 0.0, 0.0, 0.0, 0.0, float(text.count(".")),
                float(text.count("-")), float(text.count("_")), float(text.count("@")),
                float(sum(char.isdigit() for char in text)),
                float(sum(not char.isalnum() for char in text)), 0.0, 0.0,
                float(sum(word in text.casefold() for word in KEYWORDS)), 0.0, 0.0,
                0.0, 0.0, float(len(re.findall(r"%[0-9a-fA-F]{2}", text)))]


class URLLexicalFeatures(BaseEstimator, TransformerMixin):
    """Small numeric URL signals; input is raw URL strings only."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        values = np.asarray(X, dtype=object).reshape(-1)
        return np.asarray([lexical_row(value) for value in values], dtype=np.float32)

    def get_feature_names_out(self, input_features=None):
        return np.asarray(FEATURE_NAMES, dtype=object)
