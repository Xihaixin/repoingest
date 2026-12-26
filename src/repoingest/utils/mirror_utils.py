"""GitHub 镜像源解析。

把「规范 GitHub URL」解析为「按优先级排列的克隆候选 URL 列表」。

设计要点：
- 规范 URL（如 ``https://github.com/owner/repo``）是缓存 id、slug、下载路径的
  依据，**不得改变**；本模块只负责在网络操作（clone / ls-remote / 探测）时
  把规范 URL 映射为镜像 transport URL。
- 候选列表的最后一项始终是原始 URL，作为兜底直连。
- 通过环境变量 ``REPOINGEST_GITHUB_MIRRORS`` 配置，逗号分隔，支持占位符：
  ``{url}``（完整 URL）、``{owner}``、``{repo}``、``{owner_repo}``。
  例如::

      REPOINGEST_GITHUB_MIRRORS=https://gh-proxy.com/{url},https://ghfast.top/{url}
"""

import os
from urllib.parse import urlparse

from repoingest.utils.logger import get_logger

logger = get_logger("mirror_utils")

# 默认留空：不改变「直连 GitHub」的原始行为，由环境变量按需开启。
DEFAULT_MIRRORS = ""

# 已在部署环境实测可用（2026-12-13）的前缀代理镜像，仅作配置参考：
#   gh-proxy.com  —— ~4s，稳定
#   ghfast.top    —— ~4s，稳定
# 其他候选（其中 kkgithub.com、ghproxy.net、github.moeyy.xyz、gitclone.com 等）
# 在测试时出现 404 / 超时 / 证书错误，故不列入默认推荐。
# 启用方式：把下面这行复制到 `.env` 的 REPOINGEST_GITHUB_MIRRORS。
RECOMMENDED_MIRRORS = (
    "https://gh-proxy.com/{url},"
    "https://ghfast.top/{url}"
)


def _mirror_templates() -> list[str]:
    """返回配置的镜像模板列表（已去除空白项）。"""
    raw = os.getenv("REPOINGEST_GITHUB_MIRRORS", DEFAULT_MIRRORS)
    return [template.strip() for template in raw.split(",") if template.strip()]


def _is_github_host(host: str) -> bool:
    return host in ("github.com", "www.github.com")


def github_clone_urls(url: str) -> list[str]:
    """返回按优先级排列的克隆候选 URL，最后一项为原始 URL。

    非 GitHub 主机、SSH 形式或无法解析的 URL 直接原样返回。
    """
    if url.startswith("git@") or url.startswith("ssh://"):
        return [url]

    parsed = urlparse(url)
    if parsed.scheme not in ("https", "http") or not _is_github_host(
        parsed.netloc.lower()
    ):
        return [url]

    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if len(parts) < 2:
        return [url]

    owner, repo = parts[0], parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    owner_repo = f"{owner}/{repo}"

    candidates: list[str] = []
    for template in _mirror_templates():
        try:
            mirror = template.format(
                url=url, owner=owner, repo=repo, owner_repo=owner_repo
            )
        except (KeyError, IndexError, ValueError):
            logger.warning("Invalid mirror template, skipped: {}", template)
            continue

        mirror_parsed = urlparse(mirror)
        if mirror_parsed.scheme not in ("https", "http") or not mirror_parsed.netloc:
            logger.warning("Mirror resolved to invalid URL, skipped: {}", mirror)
            continue

        if mirror not in candidates:
            candidates.append(mirror)

    # 兜底：始终保留原始 GitHub URL
    if url not in candidates:
        candidates.append(url)

    return candidates
