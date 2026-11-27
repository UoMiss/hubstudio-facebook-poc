"""读取项目 .env，进程环境变量优先。配置值按字面读取。"""
import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().with_name('.env')
ENV_KEYS = ('HUBSTUDIO_API_BASE_URL', 'HUBSTUDIO_ENVIRONMENT_ID')


def local_environment():
    values = {}
    try:
        lines = ENV_FILE.read_text(encoding='utf-8-sig').split('\n')
    except FileNotFoundError:
        lines = []
    for line in lines:
        key, separator, value = line.partition('=')
        key = key.strip()
        if separator and key in ENV_KEYS:
            values[key] = value
    values.update({key: os.environ[key] for key in ENV_KEYS if key in os.environ})
    return values
