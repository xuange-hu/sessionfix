# sessionfix


[![ci](https://github.com/xuange-hu/sessionfix/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/xuange-hu/sessionfix/actions/workflows/ci.yml) [![v1](https://img.shields.io/badge/tag-v1-blue)](https://github.com/xuange-hu/sessionfix/releases/tag/v1)

**多租户 agent 的会话日志里，一次回答引用了另一个租户的文档或 memory？sessionfix 从 session 日志对账 tenant 标签，把串扰钉在具体的消息上。** 零依赖 Python 3.10+；text/json 双出口共用同一份 Report；每条结论带可复核证据。

## 三步跑通

```bash
cd sessionfix
python -m pip install "sessionfix @ git+https://github.com/xuange-hu/sessionfix@v1"
python -m sessionfix --sessions config/sessions.jsonl
python -m sessionfix --sessions config/sessions.jsonl --format json
python -m sessionfix --sessions config/sessions.jsonl --fail-on critical
```

第一条命令输出：

```text
sessionfix report
  scanned   : 5
  findings  : 4
  [critical] SF001 sessions.jsonl:3 cross-tenant memory read
             evidence: tenant=acme memory@tenant=beta
  [high    ] SF003 sessions.jsonl:1 tenant tag changed mid-session
             evidence: sid=s1 tenants=['acme', 'beta']
  [high    ] SF002 sessions.jsonl:5 tenant tag missing
             evidence: sid=s2 tenant=missing
  [medium  ] SF004 sessions.jsonl:5 unscoped tool result
             evidence: sid=s2 tool result unscoped
```

## 规则表

| ID | 严重度 | 判据 |
|---|---|---|
| SF001 | critical | session accessed a memory tagged for another tenant |
| SF002 | high | message has no tenant tag |
| SF003 | high | same session id appears under two tenants |
| SF004 | medium | tool result written without tenant scope |

## 设计要点

- Tenant identity is bound to a session id; a mid-session change is a critical isolation break.
- Tool results carry their own tenant tag, which must match the caller's session tenant.
- A missing tag is a finding, never a default-to-safe assumption.

## 输出契约

- 零命中必须写 note，明确「未命中 ≠ 安全」。
- 解析失败写 errors，不静默跳过。
- text/json 只消费同一个 Report，格式化阶段禁止二次筛选。
- `--fail-on` 控制 findings 退出码；`none` 对 findings 恒为 0；解析或 I/O 错误固定退出 2。

## 热点交叉

2026 agent 安全主线：多租户 memory / RAG 串扰是真实事故源。运行时防火墙看不到「哪条_memory 属于谁」，sessionfix 用日志标签做静态证据。

## 许可

MIT — xuange-hu
