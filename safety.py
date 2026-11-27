import logging
import re
from urllib.parse import urlsplit, urlunsplit


def safe_url(value: str) -> str:
    u = urlsplit(value)
    return urlunsplit((u.scheme, u.hostname or "", u.path, "", ""))


def redact(value: str) -> str:
    value = re.sub(r'(?i)(?:https?|wss?)://[^\s<>\"]+', '[URL_REDACTED]', value)
    value = re.sub(r'(?i)((?:cookie|authorization|password|token|secret|api[_-]?key)\s*[=:]\s*)[^\s,;]+', r'\1[REDACTED]', value)
    return re.sub(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}', '[EMAIL_REDACTED]', value)


class RedactFilter(logging.Filter):
    def filter(self, record):
        record.msg = redact(record.getMessage())
        record.args = ()
        return True
