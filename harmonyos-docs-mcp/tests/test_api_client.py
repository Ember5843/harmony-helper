"""Tests for Huawei documentation API client response normalization."""

import json

from harmonyos_docs_mcp import api_client


class _Response:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return json.dumps({
            "code": "00000",
            "rtnCode": "0",
            "searchResult": [{
                "developerInfos": [{
                    "url": "//developer.huawei.com/consumer/cn/doc/harmonyos-guides/arkts-overview",
                    "name": "<em>ArkTS</em>简介",
                    "description": "HarmonyOS <em>ArkTS</em>",
                    "timestamp": "20260527050008",
                    "ext": json.dumps({
                        "kitName": "基础入门",
                        "nodeNames": ["ArkTS"],
                        "anchorList": [{"anchorId": "intro", "title": "简介"}],
                    }, ensure_ascii=False),
                    "highlightInfos": [{"type": 1, "content": "<em>ArkTS</em>简介"}],
                }]
            }],
        }, ensure_ascii=False).encode("utf-8")


def test_search_online_normalizes_results(monkeypatch):
    monkeypatch.setattr(api_client, "urlopen", lambda req, timeout: _Response())

    results = api_client.search_online("ArkTS", page_size=1)

    assert len(results) == 1
    assert results[0]["title"] == "ArkTS简介"
    assert results[0]["slug"] == "arkts-overview"
    assert results[0]["category"] == "harmonyos-guides"
    assert results[0]["kit"] == "基础入门"
    assert results[0]["anchors"][0]["anchorId"] == "intro"
