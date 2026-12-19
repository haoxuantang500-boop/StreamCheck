# 输入、案例与诊断

## 选择输入层

一次检查对应一条模型响应。流式 HTTP 记录请去掉响应头、HTTP 分块编码和压缩，只保留解码后的 SSE 或 NDJSON 正文。保留原有换行、转义、JSON 空格和最后的分隔符。它们会改变字节偏移。

| `--format` | 接受的记录 | 位置与结束条件 |
| --- | --- | --- |
| `json` | 调用对象、调用数组、常见非流式响应对象 | 标准 JSON，根值结束后只允许空白 |
| `mistral` | 可选普通前缀和 `[TOOL_CALLS] [{…}, {…}]` | 同一数组中的每个调用按对象闭合位置记录 |
| `hermes` | 一组或多组 `<tool_call>…</tool_call>`，内部为对象或数组 | 标签之间可有普通文本，字符串里的标签按文本处理 |
| `sse` | OpenAI Chat、OpenAI Responses、Claude Messages 风格的事件 | 按空行派发，支持多行 data、注释、BOM、CR、LF 和 CRLF |
| `ndjson` | 每行一个 JSON 事件，支持 Ollama 以及逐行保存的上述增量事件 | 最后一行可没有换行 |
| `auto` | 默认按开头字段、标记和第一行 JSON 推断 | 歧义输入请显式指定格式 |

原始输入的内置参考解析器支持标准 JSON 参数对象、字符串形式的 JSON 参数，以及 `function` 封装。Mistral 紧凑 `[ARGS]` 语法、Gemma 专用标记和模型模板中的任意 DSL 未纳入内置语法。可通过适配器运行特定模型的解析器。

### 协议约定

- OpenAI Chat 以 `choices[].index` 和 `tool_calls[].index` 定位槽位，分别累加名称和参数。允许交错与乱序开始。结束后检查索引缺口。现代工具增量缺失 index 会告警。旧式 `function_call` 使用位置 0。SSE 要求 `[DONE]`，逐行 JSON 也接受所有分支都有 `finish_reason`。
- OpenAI Responses 以 `output_index` 定位函数输出，用 `item_id` 交叉验证。独立检查 `arguments.done`、`output_item.done` 和 `response.completed` 的快照。原始参数增量始终保留，完成快照不会回填损坏的增量。
- Claude 使用 `content_block_start`、`input_json_delta.partial_json`、`content_block_stop` 与 `message_stop`。保留原始内容块索引，文本也占用索引。初始空对象在没有参数增量且内容块正常关闭时确认为 `{}`。
- Ollama 每个工具条目是一次完整调用。若记录没有索引，依据到达顺序分配新索引。要求 `done: true`。单次输入不能混合不同的响应或协议。
- 服务端内置搜索、代码解释器、非函数工具和多轮会话不在当前支持范围。未知事件可能被拒绝，已知协议中的非工具事件可能被跳过。

协议参考包括 [SSE 事件流解析规则](https://html.spec.whatwg.org/multipage/server-sent-events.html#parsing-an-event-stream)、[OpenAI 函数调用](https://developers.openai.com/api/docs/guides/function-calling)、[Claude 流式消息](https://platform.claude.com/docs/en/build-with-claude/streaming) 和 [Ollama Chat](https://docs.ollama.com/api/chat)。

## 可复验案例

文件名以 `.case.json` 结尾时，CLI 按案例载入。其余文件直接按输入字节处理。一个最小的双调用示例如下。

```json
{
  "schema": "streamcheck/1",
  "name": "两次天气查询",
  "format": "mistral",
  "input": "[TOOL_CALLS] [{\"name\":\"weather\",\"arguments\":{\"city\":\"北京\"}},{\"name\":\"weather\",\"arguments\":{\"city\":\"上海\"}}]",
  "strategy": "bytes:3",
  "parser": "native",
  "expected": [
    {"name": "weather", "arguments": {"city": "北京"}},
    {"name": "weather", "arguments": {"city": "上海"}}
  ]
}
```

[JSON Schema](../streamcheck/case.schema.json) 适合编辑器校验。运行时还会检查字节长度、切点顺序、参数 JSON 和录制指纹。

| 字段 | 说明 |
| --- | --- |
| `input` 或 `input_b64` | 两者必须且只能提供一个。损坏的 UTF-8 字节使用 Base64，可无损重放 |
| `expected` | 可省略。接受规范调用数组、单一调用对象或支持的非流式 API 响应。显式 `[]` 表示预期没有调用 |
| `choice`、`index` | 非负整数。规范数组默认 choice 为 0，index 为数组位置。多分支、内容块穿插文本时应显式指定或传完整 API 响应 |
| `id` | 可选，提供时默认比较。使用 `--ignore-ids` 可以忽略跨请求 ID 随机性 |
| `cuts` | 升序的内部字节偏移。空列表表示不切分。优先于 `strategy`。偏移不含 0 和末尾长度 |
| `parser` | `native` 为内置参考实现。教学用 `single` 每块只消费首个闭合对象，`merge` 将 Ollama 后续调用合入第一项 |
| `recording` | 固定引擎、版本、非流式结果、流式增量及输入与边界指纹。案例不能声明可执行脚本 |
| `reproduction` | 引擎、版本、原策略、输入摘要、比较选项和诊断签名。用于 `replay`，不改变 `check` 的严格默认值 |
| `source`、`notes` | 案例来源、说明和公开 Issue 链接 |

`check --record run.case.json` 保存单次结果，也可保存通过的案例。`--repro DIR` 只保存失败，并额外生成 Python 标准库单元测试。二者默认保留确切切点。超过 100,000 块的规则分块在未使用外部适配器时通过原策略重建，避免写入过大的整数列表。复现文件内的摘要用于检查意外变化，不能证明来源可信。

## Python API

```python
from streamcheck import Case, analyze, minimize
from streamcheck.reports import export_repro
from pathlib import Path

raw = b'[{"name":"a","arguments":{}},{"name":"b","arguments":{}}]'
case = Case(raw, name="two calls", parser="single")
result = analyze(case, "full")
assert result.signature == (("MISSING_CALL", 0, 1, None),)

best, attempts = minimize(result)
path = export_repro(best, Path("artifacts"))
assert analyze(Case.read(path)).signature == result.signature
assert analyze(case, "char").ok
```

`analyze(case, strategy, adapter=..., trace=True)` 每次使用独立状态，返回 `Result`。通过 `result.report(bounds=True)` 获取 JSON 兼容的诊断和边界，`result.reproduction()` 获取可保存的案例对象。回放过程不会执行模型请求的函数。

## 解释报告

- `chunk` 从 1 开始。工具 `index`、分支 `choice` 从 0 开始。字节区间用左闭右开 `[start, end)` 表示。`end` 是已读字节数，`offset` 对于编码错误是从 0 开始的字节偏移，对于参数 JSON 错误是参数字符串内从 0 开始的字符偏移。
- `source_chunk` 表示参考解析器看见原始对象闭合或收到对应调用的分块。若能确定对象边界，`source_start`、`source_end` 给出原始区间。某些 API 将多个调用放在同一封装里，此时区间可能包含整个封装。
- `evidence=eof` 表示到流结束才能确认调用未出现。`discard` 为可观测的故障模拟丢弃位置。一个不一致的参数在最后一次相关增量处标注，具体哪一字节造成上游故障仍需结合服务日志判断。
- `oracle` 表示比较依据。可取 `explicit`、`batch`、`adapter-batch`、`final-output`、`wire-replay` 或 `none`。最终快照来自同一次响应。只有在独立生成或人工确认基准后，才能进一步检查快照本身是否正确。
- `signature` 是按位置排列的诊断代码、分支、调用索引和参数路径四元组。缩减时保留签名，允许分块编号改变。`diff` 的新增与消失按签名计数，相同代码下的具体值仍需看两侧报告。

| 类别 | 常见代码 | 优先检查 |
| --- | --- | --- |
| 解码或输入 | `INVALID_UTF8`、`INVALID_INPUT`、`INCOMPLETE_INPUT` | 原始字节、转义、标签闭合 |
| 分帧或协议 | `INVALID_FRAME`、`INCOMPLETE_FRAME`、`MISSING_TERMINATOR`、`EARLY_FINISH` | 空行、响应结束标志、生成长度限制 |
| 归并 | `MISSING_INDEX`、`INDEX_GAP`、`ID_REUSED`、`ID_CONFLICT` | 分支、调用索引与 ID 生命周期 |
| 参数 | `MISSING_ARGUMENTS`、`INVALID_ARGUMENTS`、`SNAPSHOT_MISMATCH` | 最后参数增量、单独的完成快照 |
| 调用语义 | `MISSING_CALL`、`EXTRA_CALL`、`NAME_MISMATCH`、`POSSIBLE_MERGE` | 数量、名称、额外参数与丢失调用之间的关系 |
| 字段差异 | `ARGUMENT_TYPE`、`ARGUMENT_VALUE`、`MISSING_ARGUMENT`、`EXTRA_ARGUMENT` | JSON Pointer 指向的字段，`~0` 表示波浪号，`~1` 表示斜杠 |

`POSSIBLE_MERGE` 只在额外字段完全吻合唯一一个缺失调用的参数，且原字段未改变时出现。它是线索，无法单凭这个信号认定内部实现。参数必须是 JSON 对象。比较忽略对象键顺序，保留数组顺序和整数、浮点数、布尔值及字符串的类型区别。拒绝重复 JSON 键、非有限数、孤立代理项和超深嵌套。浮点数按 Python 双精度解析。前端用浏览器的 `JSON.rawJSON` 在显示和导出时保留大整数和 1.0 的数字形式。若使用不支持这一特性的旧浏览器，涉及数字精度的场景请用 CLI 导出。

### 资源边界

单次原始输入上限 2 MiB，浏览器上限 512 KiB，案例文件上限 16 MiB。每次运行最多 4096 个调用，事件视图最多 4096 项，诊断明细最多 120 项。超长事件显示预览，可在原始输入查看完整内容。单切点穷举上限 1024 字节。外部适配器每次最多 100,000 块，浏览器缩减切点上限 64 KiB。客户端时间线的播放速度用于检查步骤，不能用来推断真实网络延迟。
