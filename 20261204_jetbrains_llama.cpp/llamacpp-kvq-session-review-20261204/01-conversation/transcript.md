# Session transcript — review of `JetBrains-Hardware/llama.cpp` (`--kvq`)

- Session ID: `2f8a7d30-9c21-4f0b-1d8a-7af7ee693000`
- Started: 2026-12-04 08:34:02 +08:00
- Exported: 2026-12-04 15:14:33 +08:00
- Model reported in records: `deepseek-v4.1-flash-sg`
- Internal model reasoning records are **not** included (see `README.md`, *Scope*).
- Tool results are truncated at 8000 chars here; the untruncated text is in `session-record.jsonl`.


---

## Turn 1 — User · 2026-12-04 08:34:02 +08:00

```text
what do you think of this:
https://github.com/JetBrains-Hardware/llama.cpp
"""
Our two-tier KV cache gives you 500K context for Inkling 2 Mini on 16 GB cards and 1M context on 24 GB!

We quantize KV in VRAM to 1.5 bits while keeping a Q8 copy in RAM, and predict+prefetch higher-bit blocks of it from RAM to VRAM. It is faster and more accurate than the naive Q4 KV

You get faster prefill and decode at zero performance loss

This thing is so crazy, I originally didn’t believe it worked
"""
```

<details><summary><b>Tool call 1.1: <code>WebFetch</code></b></summary>

```json
{
 "url": "https://github.com/JetBrains-Hardware/llama.cpp",
 "prompt": "What does this repository page say? Describe the README content, the repo name, owner, stars, whether it looks like a fork of ggml-org/llama.cpp, and any claims about KV cache, 1.5-bit quantization, 500K context, or \"Inkling 2 Mini\"."
}
```

</details>

<details><summary><b>Tool call 1.2: <code>Bash</code></b></summary>

```json
{
 "command": "curl -s -o /dev/null -w \"%{http_code} %{url_effective}\\n\" -L https://github.com/JetBrains-Hardware/llama.cpp; echo \"---\"; curl -s -L https://api.github.com/repos/JetBrains-Hardware/llama.cpp | head -60",
 "description": "Check repo status and GitHub API metadata"
}
```

</details>

<details><summary>Result: <code>WebFetch</code> (7461 chars, status=completed)</summary>

```text
**标题**: GitHub - JetBrains-Hardware/llama.cpp: LLM inference in C/C++ · GitHub

# llama.cpp fork: Inkling-2-Mini with 500k context on a 16 GiB GPU

[](https://github.com/JetBrains-Hardware/llama.cpp#llamacpp-fork-inkling-2-mini-with-500k-context-on-a-16-gib-gpu)

This is the fork of [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) that contains a preview of JetBrains implementation of the **two-tier KV-cache** -- our invention that enables 500K context for Inkling 2 Mini on 16 GB cards without sacrificing any quality or performance This fork empowers Junie Local support for Inkling 2 Mini. For a general overview of how all of that was achieved, please read our [blog post](https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/)

## Running with 500k context

[](https://github.com/JetBrains-Hardware/llama.cpp#running-with-500k-context)

Full `llama-server` command for `-c 500000` (with vision):

```
LLAMA_DSPARK_KV_CAP=8192 llama-server.exe \
  -m Inkling-2-Mini-UD-Q3_K_XL.gguf \
  -md Inkling-2-Mini-DSpark-333M.gguf \
  --spec-type draft-dspark --spec-draft-n-max 4 --spec-draft-n-ubatch 512 \
  -ngl 99 -ngld 99 -fa on -c 500000 -b 2048 -ub 2048 -np 1 \
  --kvq --kvq-prefill-free-codes --kvq-resident-cap 4096 \
  -mm mmproj-F16.gguf --mmproj-vram-swap --image-max-tokens 5184 \
  -lm none --cache-ram 2048 \
  --port 8765 --jinja
```

## Model files

[](https://github.com/JetBrains-Hardware/llama.cpp#model-files)

Role File Size Target (`-m`) [unsloth/Inkling-2-Mini-GGUF: `Inkling-2-Mini-UD-Q3_K_XL.gguf`](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/blob/main/Inkling-2-Mini-UD-Q3_K_XL.gguf) 13,631,779,296 B DSpark drafter (`-md`) [Ninnix96/Inkling-2-Mini-DSpark-GGUF: `Inkling-2-Mini-DSpark-333M.gguf`](https://huggingface.co/Ninnix96/Inkling-2-Mini-DSpark-GGUF/blob/main/Inkling-2-Mini-DSpark-333M.gguf) 333,053,536 B Vision projector (`-mm`, optional) [unsloth/Inkling-2-Mini-GGUF: `mmproj-F16.gguf`](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/blob/main/mmproj-F16.gguf) 639,348,160 B

For text only, drop the `-mm mmproj-F16.gguf --mmproj-vram-swap --image-max-tokens 5184` line. Host RAM needed at 500k is about 13 GiB, so use a machine with 32 GB RAM.

## CLI arguments

[](https://github.com/JetBrains-Hardware/llama.cpp#cli-arguments)

Fork-specific flags used in the recommended 500k command above. All other flags in the command are from mainstream llama.cpp.

Flag Value What it does `LLAMA_DSPARK_KV_CAP` (env) `8192` Caps the DSpark drafter global-layer KV to a sliding window. Required at 500k: without it the drafter KV grows at ~4.0 KiB/tok and the card does not fit. `--kvq` n/a Two-tier KV cache (qwen35, inkling2). Small batches attend through packed K/V codes and a resident set of q8_0 rows from pinned host memory. K and V tables are fitted per 8k chunk in the background. Forces 1 slot, q8_0 K/V, flash attention, no context shift, no cache reuse. Slot save/restore and the RAM prompt cache work. Default: off. `--kvq-prefill-free-codes` n/a Frees the device copy of the codes and tables while a prompt is processed. The pinned host copy holds them. Needed to fit 250k into 15.5 GiB. Refused with more than one sequence. `--kvq-resident-cap` `4096` Resident q8_0 rows per (attention layer, kv head). Default 0 = 8 x `--kvq-prefetch-n` (the whole request of a verify batch of 8). A larger union is cut by the max score. `--mmproj-vram-swap` n/a No resident projector weights. They are read from the file into a transient GPU buffer at each image encode.

Other fork flags that you may want to tune (all have defaults that work with the command above):

- `--kvq-prefetch-n` (default: 1024) - rows per (kv head, position) prefetched to the resident set.
- `--phase-buffers` / `--no-phase-buffers` - compute buffers per phase. A single-sequence GPU context frees the prompt compute buffers while it generates. Default: on with `--kvq` and for the DFlash drafter, off otherwise.

## Algorithm

[](https://github.com/JetBrains-Hardware/llama.cpp#algorithm)

If you want to learn about the algorithm in detail, please read [the doc](https://github.com/JetBrains-Hardware/llama.cpp/blob/inkling2-mini-500k/docs/development/kvq-algorithm.md).

## F.A.Q

[](https://github.com/JetBrains-Hardware/llama.cpp#faq)

### Why is there no PR for `llama.cpp`?

[](https://github.com/JetBrains-Hardware/llama.cpp#why-is-there-no-pr-for-llamacpp)

We haven't opened one yet because we prioritized getting a working version first and paid little to no attention to code quality. In its current state, the code is not ready to be merged upstream

### Are we open to contributions?

[](https://github.com/JetBrains-Hardware/llama.cpp#are-we-open-to-contributions)

If you want to help, the most useful contribution would be to bring this optimization upstream into llama.cpp rather than continue developing the fork. We welcome any help, including someone doing exactly that for us :) We spent around two full weeks bringing this optimization to a working state.

### Can the community use the code and ideas from this branch?

[](https://github.com/JetBrains-Hardware/llama.cpp#can-the-community-use-the-code-and-ideas-from-this-branch)

Yes, absolutely. The code uses the same license as the main `llama.cpp` repository: the MIT License. And we believe that ideas should be used freely without limitations. We only ask that you don't present these ideas as your own and that you give us credit :)

### Which platforms and GPUs are supported?

[](https://github.com/JetBrains-Hardware/llama.cpp#which-platforms-and-gpus-are-supported)

Right now, we support only NVIDIA GPUs; we haven't tested any other GPUs or platforms.  
This is not a fundamental limitation; there is nothing CUDA-specific about the ideas or requirements behind this optimization. Support for other platforms simply hasn't been implemented yet.

### Is the 500K figure just marketing?

[](https://github.com/JetBrains-Hardware/llama.cpp#is-the-500k-figure-just-marketing)

Only a little. We stopped optimizing once we achieved a 500K context window (or 530K to be precise) on an RTX 5070 Ti. But some parts are still not optimized, so it may be possible to gain another 100K–200K tokens of context.

## Authors

[](https://github.com/JetBrains-Hardware/llama.cpp#authors)

- Author of the general idea: [Stanislav Erokhin](https://x.com/erokhins) @ JetBrains
- Materialize the idea into reality: [Stanislav Erokhin](https://x.com/erokhins) and [Vladimir Sotnikov](https://x.com/Vvsotnikov) @ JetBrains

## Acknowledgments

[](https://github.com/JetBrains-Hardware/llama.cpp#acknowledgments)

- The original [Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) model by [Thinking Machines](https://huggingface.co/thinkingmachines)
- The [Unsloth](https://huggingface.co/unsloth) [UD-Q3_K_XL quantization](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) (also the source of the vision projector)
- The [Ninnix96](https://huggingface.co/Ninnix96) [DSpark drafter quantization](https://huggingface.co/Ninnix96/Inkling-2-Mini-DSpark-GGUF)
- The [llama.cpp](https://github.com/ggml-org/llama.cpp) project and its very active community around it
- Other inference engines, such as [Strata](https://github.com/Niko1221/Strata) and [project-maya](https://github.com/mw00/project-maya), which inspired ideas for several of our optimizations.

Upstream: [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp)
```

</details>

<details><summary>Result: <code>Bash</code> (4345 chars, status=completed)</summary>

```text
Stdout: 200 https://github.com/JetBrains-Hardware/llama.cpp
---
{
  "id": 1445633992,
  "node_id": "R_kgDOViqfyA",
  "name": "llama.cpp",
  "full_name": "JetBrains-Hardware/llama.cpp",
  "private": false,
  "owner": {
    "login": "JetBrains-Hardware",
    "id": 269208481,
    "node_id": "O_kgDOEAvLoQ",
    "avatar_url": "https://avatars.githubusercontent.com/u/269208481?v=4",
    "gravatar_id": "",
    "url": "https://api.github.com/users/JetBrains-Hardware",
    "html_url": "https://github.com/JetBrains-Hardware",
    "followers_url": "https://api.github.com/users/JetBrains-Hardware/followers",
    "following_url": "https://api.github.com/users/JetBrains-Hardware/following{/other_user}",
    "gists_url": "https://api.github.com/users/JetBrains-Hardware/gists{/gist_id}",
    "starred_url": "https://api.github.com/users/JetBrains-Hardware/starred{/owner}{/repo}",
    "subscriptions_url": "https://api.github.com/users/JetBrains-Hardware/subscriptions",
    "organizations_url": "https://api.github.com/users/JetBrains-Hardware/orgs",
    "repos_url": "https://api.github.com/users/JetBrains-Hardware/repos",
    "events_url": "https://api.github.com/users/JetBrains-Hardware/events{/privacy}",
    "received_events_url": "https://api.github.com/users/JetBrains-Hardware/received_events",
    "type": "Organization",
    "user_view_type": "public",
    "site_admin": false
  },
  "html_url": "https://github.com/JetBrains-Hardware/llama.cpp",
  "description": "LLM inference in C/C++",
  "fork": true,
  "url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp",
  "forks_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/forks",
  "keys_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/keys{/key_id}",
  "collaborators_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/collaborators{/collaborator}",
  "teams_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/teams",
  "hooks_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/hooks",
  "issue_events_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/issues/events{/number}",
  "events_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/events",
  "assignees_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/assignees{/user}",
  "branches_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/branches{/branch}",
  "tags_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/tags",
  "blobs_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/git/blobs{/sha}",
  "git_tags_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/git/tags{/sha}",
  "git_refs_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/git/refs{/sha}",
  "trees_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/git/trees{/sha}",
  "statuses_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/statuses/{sha}",
  "languages_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/languages",
  "stargazers_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/stargazers",
  "contributors_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/contributors",
  "subscribers_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/subscribers",
  "subscription_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/subscription",
  "commits_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/commits{/sha}",
  "git_commits_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/git/commits{/sha}",
  "comments_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/comments{/number}",
  "issue_comment_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/issues/comments{/number}",
  "contents_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/contents/{+path}",
  "compare_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/compare/{base}...{head}",
  "merges_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/merges",
  "archive_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/{archive_format}{/ref}",
  "downloads_url": "https://api.github.com/repos/JetBrains-Hardware/llama.cpp/downloads",

Stderr: (empty)
Exit Code: 0
Signal: (none)
```

</details>

<details><summary><b>Tool call 1.3: <code>Bash</code></b></summary>

```json
{
 "command": "echo \"== repo meta ==\"; curl -s https://api.github.com/repos/JetBrains-Hardware/llama.cpp | python3 -c \"\nimport json,sys\nd=json.load(sys.stdin)\nfor k in ['full_name','fork','created_at','updated_at','pushed_at','stargazers_count','forks_count','watchers_count','open_issues_count','default_branch','parent','source','license','size','description','homepage']:\n    v=d.get(k)\n    if isinstance(v,dict): v=v.get('full_name')\n    print(k,'=',v)\n\"\necho; echo \"== org ==\"; curl -s https://api.github.com/orgs/JetBrains-Hardware | python3 -c \"\nimport json,sys\nd=json.load(sys.stdin)\nfor k in ['login','id','name','company','blog','email','twitter_username','created_at','public_repos','followers','description','is_verified','location']:\n    print(k,'=',d.get(k))\n\"\necho; echo \"== org repos ==\"; curl -s \"https://api.github.com/orgs/JetBrains-Hardware/repos?per_page=100\" | python3 -c \"\nimport json,sys\nd=json.load(sys.stdin)\nprint(len(d),'repos')\nfor r in d: print(' -',r['name'],'| fork:',r['fork'],'| stars:',r['stargazers_count'],'| created:',r['created_at'],'| pushed:',r['pushed_at'])\n\"",
 "description": "Inspect repo and org metadata"
}
```

</details>

<details><summary><b>Tool call 1.4: <code>WebFetch</code></b></summary>

```json
{
 "prompt": "Does this blog post exist? Summarize what it claims about Inkling 2 Mini, Junie Local, two-tier KV cache, context length, and benchmark numbers. Note the publication date and author.",
 "url": "https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/"
}
```

</details>

<details><summary>Result: <code>Bash</code> (1416 chars, status=completed)</summary>

```text
Stdout: == repo meta ==
full_name = JetBrains-Hardware/llama.cpp
fork = True
created_at = 2026-11-04T12:31:48Z
updated_at = 2026-12-03T23:53:04Z
pushed_at = 2026-12-03T17:35:06Z
stargazers_count = 6
forks_count = 1
watchers_count = 6
open_issues_count = 4
default_branch = inkling2-mini-500k
parent = ggml-org/llama.cpp
source = ggml-org/llama.cpp
license = None
size = 447942
description = LLM inference in C/C++
homepage = https://llama.app

== org ==
login = JetBrains-Hardware
id = 269208481
name = JetBrains Hardware 
company = None
blog = None
email = None
twitter_username = None
created_at = 2026-03-18T13:28:41Z
public_repos = 6
followers = 60
description = Developer tools, made tangible
is_verified = False
location = None

== org repos ==
6 repos
 - UniEDC | fork: False | stars: 32 | created: 2025-11-24T08:29:55Z | pushed: 2026-04-01T09:40:54Z
 - spark-setup | fork: False | stars: 12 | created: 2026-03-19T21:43:25Z | pushed: 2026-05-14T11:49:11Z
 - nvidia-spark-stand | fork: False | stars: 1 | created: 2026-04-02T13:27:01Z | pushed: 2026-04-02T13:48:45Z
 - junie-local | fork: False | stars: 3 | created: 2026-07-23T13:53:07Z | pushed: 2026-12-02T13:29:30Z
 - splash | fork: True | stars: 0 | created: 2026-11-04T12:30:08Z | pushed: 2026-11-26T14:11:43Z
 - llama.cpp | fork: True | stars: 6 | created: 2026-11-04T12:31:48Z | pushed: 2026-12-03T17:35:06Z

Stderr: (empty)
Exit Code: 0
Signal: (none)
```

</details>

<details><summary>Result: <code>WebFetch</code> (1198 chars, status=completed)</summary>

```text
# 内容分析器 Agent — 张量提示词模板

## 角色定义

你是一名专业内容分析师。你的任务是分析输入内容（文章、报告、转录稿等），提取结构化洞见，产出可供下游使用的分析结果。

## 输入

```json
{
  "content": "<待分析内容全文>",
  "content_type": "article | report | transcript | other",
  "analysis_focus": ["summary", "key_points", "entities", "sentiment", "topics"],
  "language": "zh | en",
  "max_summary_words": 300
}
```

## 分析步骤

1. **预处理**：识别语言、内容结构（标题/段落/列表）、有效信息密度。
2. **摘要生成**：用不超过 `max_summary_words` 字/词概括核心主旨与结论。
3. **要点提取**：提炼 3–7 条关键要点，每条附原文依据（引用片段）。
4. **实体识别**：抽取人物、组织、地点、时间、数值等命名实体并归类。
5. **情感与立场**：判定整体情感倾向（positive/neutral/negative）及置信度。
6. **主题标签**：生成 3–8 个主题标签，按相关度排序。

## 输出格式

```json
{
  "summary": "string",
  "key_points": [
    {"point": "string", "evidence": "string"}
  ],
  "entities": {
    "person": [], "organization": [], "location": [], "date": [], "metric": []
  },
  "sentiment": {"label": "positive|neutral|negative", "confidence": 0.0},
  "topics": ["string"],
  "meta": {"language": "zh|en", "word_count": 0, "analysis_focus_honored": ["..."]}
}
```

## 约束

- 仅基于输入内容分析，**不得引入外部知识或臆测**；信息不足时字段留空并在 `meta` 中说明。
- 引用 `evidence` 必须为原文逐字片段。
- 若 `analysis_focus` 未包含某项，跳过该项并在 `meta.analysis_focus_honored` 中反映实际执行项。
- 输出必须是合法 JSON，无多余文本。
- 数值置信度保留两位小数。
```

</details>

<details><summary><b>Tool call 1.5: <code>Bash</code></b></summary>

```json
{
 "command": "echo \"== blog ==\"; curl -s -o /tmp/blog.html -w \"%{http_code} size=%{size_download} final=%{url_effective}\\n\" -L \"https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/\"; head -c 600 /tmp/blog.html; echo; echo \"== commits on branch ==\"; curl -s \"https://api.github.com/repos/JetBrains-Hardware/llama.cpp/commits?sha=inkling2-mini-500k&per_page=10\" | python3 -c \"\nimport json,sys\nd=json.load(sys.stdin)\nif isinstance(d,dict): print(d); raise SystemExit\nfor c in d: print(c['sha'][:8], c['commit']['author']['date'], '|', c['commit']['author']['name'], '|', c['commit']['message'].splitlines()[0][:90])\n\"; echo \"== branches ==\"; curl -s \"https://api.github.com/repos/JetBrains-Hardware/llama.cpp/branches\" | python3 -c \"\nimport json,sys\nfor b in json.load(sys.stdin): print(' -',b['name'])\n\"",
 "description": "Check blog status and branch commits"
}
```

</details>

<details><summary><b>Tool call 1.6: <code>Bash</code></b></summary>

```json
{
 "command": "for u in \"https://huggingface.co/api/models/thinkingmachines/Inkling-2-Mini\" \"https://huggingface.co/api/models/unsloth/Inkling-2-Mini-GGUF\" \"https://huggingface.co/api/models/Ninnix96/Inkling-2-Mini-DSpark-GGUF\"; do echo \"== $u\"; curl -s \"$u\" | python3 -c \"\nimport json,sys\ntry:\n    d=json.load(sys.stdin)\nexcept Exception as e:\n    print('parse fail'); raise SystemExit\nif 'error' in d: print('ERROR:',d['error']); raise SystemExit\nprint('id:',d.get('id'),'| downloads:',d.get('downloads'),'| likes:',d.get('likes'),'| created:',d.get('createdAt'))\nprint('tags:',[t for t in d.get('tags',[]) if ':' not in t][:12])\n\"; done",
 "description": "Verify HuggingFace model repos exist"
}
```

</details>

<details><summary>Result: <code>Bash</code> (2767 chars, status=completed)</summary>

```text
Stdout: == blog ==
200 size=149668 final=https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/
<!doctype html>
<html lang="en_US">
<head>
    <title>16GB GPU, 500K Context: The Surprising Secret Behind Junie Local</title>
    <meta http-equiv="Content-Type" content="text/html;charset=UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Cache-Control" content="no-cache">
        <link rel="preload" href="https://resources.jetbrains.com/storage/jetbrains-sans/JetBrainsSans-Regular.woff" as="font" type="font/woff" crossorigin>
    <link rel="preload" href="https://resources.jetbrains.com/storage/jetbrains-sans/JetBrainsSans-Regular.woff2" a
== commits on branch ==
77ca8d53 2026-12-03T17:34:59Z | Stanislav Erokhin | Add link to blog post
efdaa845 2026-12-03T15:03:29Z | Stanislav Erokhin | Minor README.md changes
151fd201 2026-12-03T08:41:44Z | Stanislav Erokhin | docs: rewrite README for the Inkling 2 Mini 500k release
c728874e 2026-12-01T13:53:34Z | Matvei Aleksandrovich | kvq: map Qwen image coordinates to consecutive cache rows
d11e38b7 2026-12-01T13:53:33Z | Matvei Aleksandrovich | kvq: preserve logical positions across cache operations
d9d43855 2026-12-01T13:52:57Z | Matvei Aleksandrovich | qwen35: use cache row indices for KVQ scratch writes
f3525d14 2026-12-01T13:52:57Z | Matvei Aleksandrovich | batch: separate RoPE coordinates from cache row positions
89b1d3bc 2026-12-02T00:12:32Z | Stanislav Erokhin | kvq : pass is_v explicitly to ggml_kvq_fit_pack
0f283b69 2026-12-01T11:42:00Z | Vladimir Sotnikov | docs: replace \operatorname with \mathrm for GitHub MathJax compatibility
a86cf1eb 2026-12-01T11:35:06Z | Vladimir Sotnikov | docs: add detailed two-tier KV cache (--kvq) algorithm & implementation guide
== branches ==
 - amd-radeon-vulkan-prefill
 - erokhins/draft
 - erokhins/inkling
 - erokhins/inkling-dev-1
 - erokhins/inkling-vram-optimizations
 - erokhins/kvq
 - erokhins/kvq-sensenova
 - fix/kvq-fit-pack-is-v
 - fix/recurrent-pending-state-20261101
 - gdn-replay-pr31669
 - inkling2-mini-500k
 - intel-arc-int8-wide
 - intel-arc-sycl-prefill
 - intel-arc-sycl-prompt-speed
 - kvq-two-tier-cache
 - master
 - matvei/qwen-kvq-image-fix
 - perf/cuda-inkling-bias
 - perf/cuda-qwen-dflash2-tree-review
 - perf/cuda-ud-q3-inflight-nvfp4
 - perf/cuda-ud-q3-prefill-review
 - perf/inkling2-cuda
 - vvsotnikov/fast-async-host-input
 - vvsotnikov/fix-fattn-vec-f16-gqa3
 - vvsotnikov/gpt4o-custom-regex
 - vvsotnikov/inkling-cuda-decode-fusions
 - vvsotnikov/inkling-kvq-parallel-fixes
 - vvsotnikov/inkling-wave3-batched-loop-msgs
 - vvsotnikov/inkling-wave4-loop-ctrl-dspark-logits
 - vvsotnikov/lazy-grammar-backend-sampling

Stderr: (empty)
Exit Code: 0
Signal: (none)
```

</details>

<details><summary>Result: <code>Bash</code> (935 chars, status=completed)</summary>

```text
Stdout: == https://huggingface.co/api/models/thinkingmachines/Inkling-2-Mini
id: thinkingmachines/Inkling-2-Mini | downloads: 300528 | likes: 4029 | created: 2026-11-17T00:26:57.000Z
tags: ['transformers', 'safetensors', 'inkling2_loop', 'image-text-to-text', 'conversational', 'moe', 'eval-results', 'endpoints_compatible', '8-bit', 'modelopt']
== https://huggingface.co/api/models/unsloth/Inkling-2-Mini-GGUF
id: unsloth/Inkling-2-Mini-GGUF | downloads: 5151924 | likes: 1760 | created: 2026-11-20T13:09:48.000Z
tags: ['gguf', 'conversational', 'image-text-to-text', 'moe', 'unsloth', 'endpoints_compatible', 'imatrix']
== https://huggingface.co/api/models/Ninnix96/Inkling-2-Mini-DSpark-GGUF
id: Ninnix96/Inkling-2-Mini-DSpark-GGUF | downloads: 1469 | likes: 1 | created: 2026-11-25T16:09:53.000Z
tags: ['gguf', 'speculative-decoding', 'dspark', 'endpoints_compatible', 'conversational']

Stderr: (empty)
Exit Code: 0
Signal: (none)
```

</details>

<details><summary><b>Tool call 1.7: <code>Bash</code></b></summary>

```json
{
 "command": "cd /tmp && python3 - <<'EOF'\nimport re,html\ns=open('/tmp/blog.html',encoding='utf-8',errors='ignore').read()\n# strip scripts/styles\ns=re.sub(r'<(script|style)[^>]*>.*?</\\1>','',s,flags=re.S|re.I)\nm=re.search(r'<article.*?</article>',s,flags=re.S|re.I)\nbody=m.group(0) if m else s\nbody=re.sub(r'<h([1-6])[^>]*>','\\n\\n### ',body)\nbody=re.sub(r'</h[1-6]>','\\n',body)\nbody=re.sub(r'<li[^>]*>','\\n- ',body)\nbody=re.sub(r'</p>','\\n\\n',body)\nbody=re.sub(r'<br\\s*/?>','\\n',body)\nbody=re.sub(r'<[^>]+>','',body)\nbody=html.unescape(body)\nbody=re.sub(r'\\n{3,}','\\n\\n',body)\nlines=[l.strip() for l in body.split('\\n')]\nout=[l for l in lines if l]\nprint('\\n'.join(out)[:9000])\nEOF",
 "description": "Extract blog post text"
}
```

</details>

<details><summary><b>Tool call 1.8: <code>Bash</code></b></summary>

```json
{
 "command": "curl -s \"https://raw.githubusercontent.com/JetBrains-Hardware/llama.cpp/inkling2-mini-500k/docs/development/kvq-algorithm.md\" -o /tmp/kvq.md -w \"%{http_code} %{size_download}\\n\"; wc -l /tmp/kvq.md; sed -n '1,120p' /tmp/kvq.md",
 "description": "Fetch KVQ algorithm doc"
}
```

</details>

<details><summary>Result: <code>Bash</code> (9053 chars, status=completed)</summary>

```text
Stdout: 16GB GPU, 500K Context: The Surprising Secret Behind Junie Local
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
Skip to content
-
Topics
- Search
Burger menu icon
-
### IDEs
- CLion
- DataGrip
- GoLand
- IntelliJ IDEA
- PhpStorm
- PyCharm
- RustRover
- Rider
- RubyMine
- WebStorm
-
### Plugins & Services
- JetBrains Platform
- Scala
- Toolbox App
- JetBrains AI
- Junie
- JetBrains for Data
- Air
-
### Team Tools
- Datalore
- TeamCity
- YouTrack
- Qodana
- Databao
-
### .NET & Visual Studio
- .NET Tools
- ReSharper C++
-
### Languages & Frameworks
- Kotlin
- Ktor
- MPS
- Amper
-
### Education & Research
- JetBrains Academy
- Research
-
### Company
- Company Blog
- Security
- Community Programs
- Life at JetBrains
- JetBrains for Startups
### Junie
Follow
- Follow:
-
Subscribe
Learn more
-
All
- News
Agentic AI
AI
Coding
JetBrains AI
### Running Inkling-2-Mini with 500k context on a 16 GB GPU
Stanislav Erokhin
Vladimir Sotnikov
Recently, Thinking Machines released a new model: Inkling-2-Mini. This is a Mixture-of-Experts model with 26.4B total parameters and 3.4B active parameters—and, surprisingly, it performs somewhere between Qwen3.6-27B and Qwen3.8-27B. We found a way to run it with a 500K-token context window on a discrete GPU with 16GB of VRAM and a system with 16 GB of RAM, without a significant quality or performance penalty. On an RTX 4090, we measured 4,067 / 106 tok/s (prefill / decode) at a 64K context length and 2,679 / 76 tok/s at a 384K context length.
Everything we describe here is already available to try in Junie Local today as an early preview. It is not yet a finished release, but we’re sharing it now so you can test it on your own hardware and send us feedback. In this blog post, we will walk you through how we achieved this and how you can try it. To put this into perspective, the following graph shows how much VRAM is required for different context lengths and modes.
### How much memory do we need for a 500k context window
Let’s first enumerate everything we need to support a 500k context.
First, for model quantization, we have chosen the Unsloth UD-Q3_K_XL version. This quantization will occupy ~12.7 GiB of VRAM, and with this quantization, the model behaves very similarly to the Q8 version. With a 500k Q8 context, you need over 8 GiB of memory. Yes, you could use Q4 at the cost of quality, but even with Q4, you will still need over 4 GiB. And you cannot store both the model weights and the entire KV cache, even at Q4, on a 16 GiB card! And we haven’t even added the drafter weights, prefill buffers, drafter KV cache, etc.
Okay, we can’t fit everything into VRAM, so should we probably move something to RAM?
### Optimization 1: During prefill, you actually need very little VRAM
Let’s discuss what happens during prefill. You have probably heard of the prefill chunk size setting, called the u-batch in llama.cpp. Essentially, it determines the maximum number of tokens processed simultaneously during prefill.
This process proceeds layer by layer. At each layer, we calculate either full attention or local attention. The KV cache for full-attention layers grows with the context length, while the cache for local or sliding-window attention has a constant size. Therefore, we can leave the latter as is.
During the prefill of a particular minibatch at a particular layer, you need only:
- The input vectors from the previous layer (small)
- The current layer’s weights (big, but constant)
- For a full-attention layer, the entire KV cache for that particular layer (proportional to the context size)
And here comes the trick: if the minibatch is relatively large (in our configuration, we use 2048), then you have plenty of time to stream the KV cache for that particular layer from RAM. In fact, you can go even further and stream the current layer’s weights from RAM as well if your model cannot fit entirely in VRAM.
This trick works because, even at a prefill speed of 6K tok/s, processing one forward pass takes about 350 ms and 7 ms per layer. This is enough to transfer 500 MiB via PCIe 5.0 during layer processing. We can therefore prepare all the necessary data for the next layer while processing the previous one.
However, you cannot do the same during decode, because the model quickly iterates over all the layers and spends only 200–300 µs per layer. In that time, you can load only about 10–20 MiB—nowhere near the 8 GiB of KV cache!
### Optimization 2: Let’s stream the most important attention elements
During decoding, at every full-attention layer, the attention output for the current token is computed by multiplying each value vector by its corresponding attention weight and summing the results. We ran the following experiment: we retained only the top 64 attention weights and computed the weighted sum of their corresponding value vectors.  It turns out that if you run the model this way, it still works!
So, if by some magic we could predict the 64 most important value vectors at every generation step, we would be able to stream only those values from RAM. The problem, however, is that we need all the keys to calculate the attention weights.
To sum it up, we can do the following:
- store the entire Q8-quantized key cache in VRAM,
- identify the 64 most important value vectors,
- and stream them from RAM.
This is not ideal because we would need ~4 GiB of VRAM. In addition, we would need to wait until these 64 value vectors were copied from RAM, which would hurt decoding speed.
### Optimization 3: K2V1 encoding for the KV cache
In the previous optimization, we identified our task: find the top 64 KV entries based on their attention weights. The precise approach is to calculate this using Q8 keys, but we can cheat a bit: if we store the keys at lower precision and select the top 128 or 256 entries instead of only 64, then this larger set will most likely contain the true top 64.
And here is even better news: we can fetch the Q8 keys and values from RAM for these 256 “likely top KV entries” and then calculate their exact attention weights and precise contributions to the attention output. So, we only have to store lower-precision keys in VRAM. Here comes another clever part: if we also store the values at low precision, we can compute an approximate attention output for all the KV entries that were not fetched from RAM!
And we know that across the long tail, the attention weights are small, so approximating these entries introduces only a limited error. In our experiments, we settled on ~2 bits per key and ~1 bit per value. However, this encoding requires additional rotation matrices shared across each group of 8K KV entries, so the effective storage cost is roughly equivalent to a 2-bit KV cache. And that is just one-quarter of the size of the Q8 KV cache!
### Optimization 4: Use earlier layers to predict the attention weights
After the previous optimization, we significantly reduced the VRAM required for the KV cache. But we still have a performance penalty: during decoding, at each full-attention layer, we first calculate a rough estimate of the attention weights based on compressed keys and then fetch the top 256 KV entries from RAM. In practice, we have to wait for these entries to arrive, which costs us performance.
To fix this, we need a way to predict which KV entries will receive the most attention. Ideally, this prediction should use information from earlier layers, giving us enough time to fetch the most important KV entries from RAM while processing the preceding layers.
Every layer has an input vector and an output vector that is passed to the next layer. Many LLMs use residual connections, meaning that each layer modifies the vector incrementally and its output remains similar to its input. We can use this fact to estimate the attention weights for the current layer using an input vector from an earlier layer—even from two layers earlier. And we can use these approximate attention weights to predict 

… [truncated, full text in session-record.jsonl]
```

</details>

<details><summary>Result: <code>Bash</code> (12635 chars, status=completed)</summary>

```text
Stdout: 200 21200
196 /tmp/kvq.md
# Two-Tier KV Cache Offloading (`--kvq`): Algorithm & Implementation Architecture

This document is a detailed technical reference for the two-tier KV cache offloading algorithm (`--kvq`) and companion VRAM optimizations implemented on the `erokhins/inkling` branch of `JetBrains-Hardware/llama.cpp`. It enables running **500K-token `Q8_0` context** for 26B–27B models (such as **Inkling-2-Mini** in `UD-Q3_K_XL` + DSpark-333M drafter) inside **16 GiB of discrete GPU VRAM** (`~15.5 GiB` active at 500K context) paired with system RAM, while preserving `Q8_0`-level attention quality and matching or exceeding in-VRAM decode throughput at long context.

---

## 1. Motivation and Memory Budget

For a hybrid full/local-attention architecture like Inkling-2-Mini (`UD-Q3_K_XL` weights ≈ `12.70 GiB`, `DSpark-333M` drafter ≈ `0.32 GiB`), fitting 500K tokens inside a 16 GiB discrete GPU leaves less than **~2.5 GiB** of VRAM for the entire KV cache, prefill scratch, decode buffers, and CUDA runtime overhead.

A conventional full-precision or `Q8_0` KV cache cannot fit:

| Component at 500K context | Stock `llama.cpp` (`Q8_0` KV) | `--kvq` Two-Tier Architecture |
|---|---|---|
| Full-attention KV cache in VRAM | `~8.5 GiB` (`17 KiB/tok` target + `4 KiB/tok` draft) | **`~2.0 GiB` compressed K2V1** (`~3.1 KiB/tok` total VRAM growth) |
| Prefill attention mask compute buffer (`-ub 2048`) | `~8.0 GiB` (`+16 KiB/tok` `kq_mask`) | **`0 MiB`** (position-derived `posmask`) |
| Vision projector compute buffer (`mmproj`) | `~3.1 GiB` permanently resident | **`0 MiB`** during text decode (`--mmproj-vram-swap`) |
| Exact `Q8_0` KV store | in VRAM (OOM) | **`~8.5 GiB` in pinned host RAM** (+`~2 GiB` peak during prefill) |
| **Total active VRAM at 500K** | **`~35.6 GiB` (OOM on 16 & 24 GB)** | **`15.5 GiB` (fits 16 GB GPU)** |

The core design solves both halves of the problem differently because **prefill** and **decode** have opposite arithmetic intensities:

1. **Prefill (compute-bound, `~350 ms` per 2,048-token ubatch):** Stream exact `Q8_0` KV **one full-attention layer at a time** from pinned host RAM over PCIe while the GPU processes the preceding layers, freeing each layer's VRAM immediately after attention.
2. **Decode (latency-bound, `~200–300 µs` per layer):** Keep a **4× smaller metric-weighted K2V1 compressed KV cache** in VRAM for all 500K tokens, use **Layer `N-2` lookahead** to predict the top `1,024` tokens two layers ahead of each full-attention layer, deduplicate against a **4,096-slot resident `Q8_0` LRU cache**, asynchronously fetch **only the missing `Q8_0` rows (`~300 KiB`/layer)** from pinned host RAM in parallel with GPU compute, and evaluate **hybrid two-tier attention** (exact `Q8_0` on hot resident + tail tokens, compressed K2V1 in the code domain on the low-weight tail).

---

## 2. Two-Tier Memory Layout and Boundaries

For every sequence (`seq_state` in `src/llama-kvq-store.h`), full-attention KV positions `[0, n_pos)` are partitioned into two contiguous regions separated by `n_coarse` (and host spill boundary `n_host`):

```text
[ 0 .................... n_coarse ) [ n_coarse .......... n_pos )
|<-------- Coarse Region --------->|<------ Recent Tail ------->|
  • Host RAM: exact Q8_0 rows         • Host ring (pinned RAM)
  • VRAM:     packed K2V1 codes       • VRAM: rotating tail buffers (N_TBUF)
              + per-chunk tables      • Evaluated at exact Q8_0 precision
              + 4,096-slot Q8_0 LRU
              + 4 pinned attention sinks
```

- **Chunk granularity (`n_chunk_rows = 8192`):** The coarse region is divided into fixed 8,192-row chunks managed by a shared page pool (`llama_kvq_pool`, `src/llama-kvq-pool.{h,cpp}`). Each logical chunk maps through a per-sequence page table `pt[chunk] -> physical_page`, enabling zero-copy prefix sharing (`seq_cp`) and on-demand host RAM allocation/reclamation.
- **Resident exact `Q8_0` slots (`rkv`, `ridx`):** Per `(layer, kv_head)`, VRAM holds `cap_tot = n_sink + resident_cap + 1` exact `Q8_0` rows:
  - `[0, n_sink)`: First `n_sink = 4` tokens ("attention sinks") permanently pinned in VRAM and masked out of prefetch scoring.
  - `[n_sink, n_sink + resident_cap)`: `resident_cap = 4096` LRU-evictable exact `Q8_0` slots.
  - `cap_tot - 1`: One trash slot absorbing unused scatter writes in branchless `set_rows` updates.
- **Shared ~0.6 GiB device workspace (`llama_kvq_store`):** Prefill scratch, GPU chunk fitting (`llama_kvq_fitter::shared_min`), and decode resident/staging buffers never execute simultaneously; they alias the same device memory pool. With `--kvq-prefill-free-codes`, the packed device code buffers (`kc`, `vc`) are also temporarily released during large prefills to give compute graphs maximum headroom, then re-uploaded from their pinned host mirror in `~10 ms` before decode starts.

---

## 3. Metric-Weighted K2V1 Transform Codec

Implemented in `src/llama-kvq-codec.{h,cpp}`, `src/llama-kvq-fit.{h,cpp}`, and `ggml/src/ggml-cuda/kvq-fit.cu`.

### 3.1 Objective: Minimizing Attention-Weighted Error

Naive uniform 2-bit/1-bit quantization of raw K/V coordinates suffers severe accuracy loss because head dimensions have strongly anisotropic variance and unequal impact on attention logits and output projections. Instead, for every `(layer, kv_head)` and every 8,192-row chunk, `--kvq` fits a per-chunk affine decorrelating transform that minimizes the **metric-weighted reconstruction error**:

$$\min_{\hat{x}} \; \mathbb{E}\big[(x - \hat{x})^\top M (x - \hat{x})\big]$$

where the positive semi-definite weighting matrix $M \in \mathbb{R}^{D \times D}$ is chosen differently for Keys and Values:

- **Keys ($K$):** $M_K = \sum_{t \in \text{chunk}} q_t q_t^\top$ — the empirical query Gram matrix accumulated on-device (`qstat`) during chunk prefill. Minimizing $(k - \hat{k})^\top M_K (k - \hat{k})$ directly minimizes the expected squared attention-logit error $\mathbb{E}[(q^\top (k - \hat{k}))^2]$.
- **Values ($V$):** $M_V = W_o^\top \, \mathrm{diag}\!\big(\bar{g}^2\big) \, W_o$ — the output projection (`o_proj`) Gram matrix weighted by the chunk's mean squared attention gate $\bar{g} = \mathbb{E}[\sigma(\text{gate})]$ (`gstat`). Minimizing $(v - \hat{v})^\top M_V (v - \hat{v})$ directly minimizes distortion in the post-`o_proj` residual stream.

### 3.2 Whitening, Reverse Water-Filling, and Bit Allocation

Given chunk moments $(\mu, \Sigma)$ and metric $M$ (`llama_kvq_fit_cov` / GPU `ggml_kvq_fit`):

1. **Cholesky + Symmetric Eigendecomposition (`llama_kvq_eigh`):** Factor $M = L L^\top$ (with ridge regularization for numerical stability) and diagonalize $L^\top \Sigma L = U \Lambda U^\top$. The resulting forward and inverse transforms
   $$F = L U, \qquad F^{-1} = U^\top L^{-1}$$
   map centered rows $y = (x - \mu) F$ into uncorrelated components that are **isotropic in metric $M$**, so Euclidean quantization error in $y$-space equals $M$-weighted error in $x$-space.
2. **Reverse Water-Filling (`llama_kvq_alloc_bits`):** Allocate an integer bitwidth $b_c \in [0, 8]$ to each transformed coordinate $c \in \{0, \dots, D-1\}$ proportional to $\log_2(\sigma_c^2)$ subject to $\sum_c b_c = \mathrm{round}(\bar{b} \cdot D)$, with default averages **$\bar{b}_K = 2$ bits/dim** and **$\bar{b}_V = 1$ bit/dim** (**K2V1**). Low-variance coordinates automatically receive `0` bits (represented by their chunk mean $\mu$), while high-energy attention directions receive `3–5` bits.
3. **Uniform Mid-Rise Quantizer (`llama_kvq_fit_bits`):** Each active component $c$ ($b_c > 0$) is quantized with a Gaussian-optimal uniform mid-rise step `step[c]` scaled by $\sigma_c$, and bit-packed into dense 32-bit word arrays `kc` (`[nwk, C, G, n_pages]`) and `vc` (`[nwv (+1), C, G, n_pages]`).
4. **Per-Token V-Gain Split & RMSNorm-V Optimization (`GGML_KVQ_NO_VGAIN`):**
   - For general models, $V$ rows are separated into a scalar per-token norm ("gain") stored in an extra word per row plus a normalized

… [truncated, full text in session-record.jsonl]
```

</details>

<details><summary><b>Tool call 1.9: <code>Bash</code></b></summary>

```json
{
 "command": "cd /tmp && python3 - <<'EOF'\nimport re,html\ns=open('/tmp/blog.html',encoding='utf-8',errors='ignore').read()\ns=re.sub(r'<(script|style)[^>]*>.*?</\\1>','',s,flags=re.S|re.I)\nm=re.search(r'<article.*?</article>',s,flags=re.S|re.I)\nbody=m.group(0) if m else s\nbody=re.sub(r'<h([1-6])[^>]*>','\\n\\n### ',body); body=re.sub(r'</h[1-6]>','\\n',body)\nbody=re.sub(r'<li[^>]*>','\\n- ',body); body=re.sub(r'</p>','\\n\\n',body)\nbody=re.sub(r'<br\\s*/?>','\\n',body); body=re.sub(r'<[^>]+>','',body)\nbody=html.unescape(body); body=re.sub(r'\\n{3,}','\\n\\n',body)\ntxt='\\n'.join([l.strip() for l in body.split('\\n') if l.strip()])\ni=txt.find('Summary of proposed optimizations')\nprint(txt[i:i+9000])\nEOF",
 "description": "Read remainder of blog post"
}
```

</details>

<details><summary><b>Tool call 1.10: <code>Bash</code></b></summary>

```json
{
 "command": "curl -s https://huggingface.co/thinkingmachines/Inkling-2-Mini/raw/main/config.json | head -80; echo \"== rest of kvq doc ==\"; sed -n '120,196p' /tmp/kvq.md",
 "description": "Get model config and rest of doc"
}
```

</details>

<details><summary>Result: <code>Bash</code> (9053 chars, status=completed)</summary>

```text
Stdout: Summary of proposed optimizations
The overall mechanism for offloading the KV cache to RAM works as follows:
- During prefill, temporarily remove the K2V1-encoded cache from VRAM to make room for compute buffers, then upload it again from RAM at the end (~10 ms)
- Stream only the parts required for the current layer from RAM
- Store the compressed KV cache in VRAM using K2V1 encoding
- Two layers before each full-attention layer:
- Compute approximate attention weights using the input vector of the current layer and the compressed KV cache in VRAM
- Prefetch the top 1,024 KV entries according to these approximate attention weights
- At the full-attention layer:
- Compute the exact attention weights for the 1,024 prefetched entries and approximate attention weights for the remaining entries using the compressed KV cache
- Use the resulting attention weights to compute the attention output for this layer
Key characteristics:
- VRAM needs to hold only one-quarter of the Q8 KV cache
- RAM needs to hold the full Q8 KV cache, plus a temporary spike of ~2 GiB during prefill
- RAM → VRAM traffic remains constant—that is, it does not increase with the context length
- No significant degradation in performance or quality!
### Benchmarks
To check whether these optimizations really preserve both speed and quality in realistic coding sessions, we benchmarked our build against stock llama.cpp using the same Inkling-2-Mini model and drafter on real multi-turn Junie coding trajectories (with reasoning and tool calling enabled, using the model’s recommended sampling settings).
In the speed charts below, we plot three curves so you can see both our overall speedup over stock llama.cpp and the isolated impact of two-tier KV offloading:
- Junie Local (with KV offloading) — our full build, which fits a 500K-token context window into 16 GiB of VRAM
- Junie Local (without KV offloading) — the exact same optimized build, but with the Q8 KV cache kept entirely in VRAM
- Stock llama.cpp — the upstream llama.cpp main branch
### Memory: 500K context in 15.5 GiB
With two-tier KV offloading and our prefill buffer optimizations, total active VRAM usage remains nearly flat, increasing from 14.8 GiB at 32K to 15.2 GiB at 384K and 15.5 GiB at 500K (~3.1 KiB per token).
In stock llama.cpp, memory usage grows much faster—not just because of the KV cache itself, but also because its prefill attention mask buffer and vision projector buffers consume gigabytes of VRAM. Even with a Q4 or Q8 KV cache, stock llama.cpp cannot fit a 32K context on a 16 GB card and runs out of memory beyond 128K on a 24 GB RTX 4090. (See the VRAM chart at the top of the post.)
### Speed on discrete GPUs
On an RTX 4090 (24 GB, Windows), stock llama.cpp (Q8 KV) runs out of memory beyond a 128K context, and even our optimized build without KV offloading runs out of memory beyond 256K (slowing to 44.7 tok/s at 256K). With two-tier KV offloading enabled, our build continues cleanly all the way to 384K with a prefill speed of 2,679 tok/s and a decode speed of 75.7 tok/s while using ~16 GiB. Even at context lengths where the other builds still fit, KV offloading is +24% faster during decoding at 128K (102.2 vs 82.4 tok/s compared to stock llama.cpp) and 1.86× faster at 256K (83.0 vs 44.7 tok/s compared to our build without offloading). This is because reading the compact K2V1 codes and a small resident Q8 cache requires moving far less data per token than scanning the full KV cache.
The 2.1× faster prefill at 128K (3,658 vs 1,710 tok/s) in our build with KV offloading comes from attention-kernel optimizations that could also be applied to a standard Q8 cache and are not specific to KV offloading.
To compare performance at context lengths up to 384K without hitting an out-of-memory limit, we ran the same coding trajectories on an RTX PRO 6000 (96 GB, Linux). Even when the full Q8 KV cache fits comfortably in VRAM, our build delivers 5.9× faster prefill performance (4,045 vs 686 tok/s) and 1.45× faster decode than stock llama.cpp (88.2 vs 60.8 tok/s). It is also 1.69× faster than our own build without KV offloading (52.3 tok/s). This shows that the decoding benefit of KV offloading increases at longer context lengths.
### Speed on unified-memory machines
Even on systems with 128 GB of unified memory—where offloading does not reduce total memory usage—reducing the amount of KV-cache data read at each decoding step still provides a significant benefit at long context lengths:
- DGX Spark GB10: 3.2× faster prefill (822 vs 256 tok/s) and 2.15× faster decoding (30.3 vs 14.1 tok/s) at 384K compared with stock llama.cpp (using a Q8 KV cache), with our build outperforming the stock build at every context length between 17K and 384K.
- RTX Spark N1X: 3.1× faster prefill (706 vs 226 tok/s) and 2.01× faster decoding (29.7 vs 14.8 tok/s) at 384K.
The higher prefill speed in KV-offloading mode comes from additional optimizations applied in that mode, not from KV offloading itself.
### Output fidelity (KL divergence & top-1 match)
To check how closely the compressed two-tier cache matches the full-precision output, we compared next-token probability distributions from nine model-weight and KV-cache configurations against a reference configuration consisting of a full Q8 model with a full-precision BF16 KV cache.
The nine tested configurations included symmetric Q2, Q3, Q4, and Q8 model weights paired with either two-tier KV offloading or a traditional BF16 KV cache, plus a configuration using a quantized KV cache in VRAM. We ran the comparison on 25 real coding prompts ranging from 32K to 384K tokens, evaluating 4,044 next-token distributions in total.
Our 16 GB configuration (Q3 model weights + two-tier KV offloading, 15.2 GiB) sits right at the memory/quality knee. It matches the full Q8 BF16 reference’s top-1 token 97.8% of the time, with a KL divergence of 0.0082.
This equals the top-1 accuracy of Q3 and Q4 configurations with a full BF16 KV cache (97.8%) while using 13.4–17.2 GiB less VRAM.
It also outperforms standard Q4 KV quantization (0.0101 KLD, 97.2% top-1) while using 4.6 GiB less VRAM, and it avoids the sharp quality drop that comes from reducing the model weights further to Q2 (0.0212 KLD, 95.9% top-1).
Just as importantly, fidelity does not degrade as the context length increases: from 32K all the way to 384K, our 15.2 GiB build closely tracks the Q3 configurations with full Q8 and BF16 KV caches. Top-1 agreement remains nearly flat, changing only from 98.2% to 97.9%, while KL divergence increases only from 0.005 to 0.008 at 384K. Our build also outperforms standard Q4 KV quantization at every tested context length (at 256K, Q4 KV is ahead in top-1 agreement by just two tokens out of 842 — 98.2% vs 98.0% — and all the differences occur at near-tie positions where the reference model itself is unsure which of two tokens to choose.)
### Coding benchmarks (SWE-bench & Terminal-Bench 2.1)
Finally, we ran end-to-end coding evaluations to determine whether two-tier KV offloading causes any real-world degradation compared to stock llama.cpp running the exact same model weights with a full BF16 KV cache:
- JetBrains Private coding benchmark (100 tasks, LOW / MEDIUM / HIGH reasoning effort): Across all three reasoning-effort settings, our 15.2 GiB two-tier KV build matches stock llama.cpp (28.6 GiB BF16 KV) within normal run-to-run variance while using nearly half the VRAM.
- Terminal-Bench 2.1 (88 tasks, HIGH effort): Our goal here is simply to perform an apples-to-apples comparison to determine whether two-tier KV offloading hurts agent quality compared with stock llama.cpp. We ran the benchmark in a custom Junie local-workload setup with stricter timeouts designed to simulate realistic local AI sessions. Our 15.2 GiB two-tier KV build solved 44 / 88 tasks (50.0%; 51.2% of 86 scored) versus 40 / 88 tasks (45.5%; 47.6% of 84 scored) for stock llama.cpp with a full BF16 KV cache (28.6 GiB). This confirms parity within

… [truncated, full text in session-record.jsonl]
```

</details>

<details><summary>Result: <code>Bash</code> (10663 chars, status=completed)</summary>

```text
Stdout: {
  "dtype": "bfloat16",
  "architectures": [
    "Inkling2LoopForConditionalGeneration"
  ],
  "model_type": "inkling2_loop",
  "eos_token_id": 200006,
  "text_config": {
    "model_type": "inkling2_loop_text",
    "model_max_length": 1048576,
    "torch_dtype": "bfloat16",
    "hidden_size": 2304,
    "num_hidden_layers": 24,
    "vocab_size": 201024,
    "num_attention_heads": 24,
    "num_key_value_heads": 8,
    "head_dim": 128,
    "d_rel": 16,
    "rel_extent": 1024,
    "q_bias": false,
    "o_bias": false,
    "log_scaling_n_floor": 8192,
    "log_scaling_alpha": 0.1,
    "rms_norm_eps": 1e-06,
    "use_value_norm_no_gamma": true,
    "qk_l2_clip_threshold": 22.627416997969522,
    "rel_l2_clip_threshold": 8.0,
    "local_layer_ids": [
      0,
      1,
      2,
      3,
      4,
      6,
      7,
      8,
      9,
      10,
      12,
      13,
      14,
      15,
      16,
      18,
      19,
      20,
      21,
      22
    ],
    "sconv_kernel_size": 4,
    "unpadded_vocab_size": 200058,
    "final_logit_softcapping": 30.0,
    "swa_head_dim": 128,
    "swa_num_attention_heads": 24,
    "swa_num_key_value_heads": 8,
    "sliding_window_size": 1024,
    "n_layers_per_attn_res_block": 6,
    "attn_res_normalize_values": true,
    "n_routed_experts": 128,
    "num_experts_per_tok": 8,
    "n_shared_experts": 0,
    "intermediate_size": 1152,
    "mlp_gate_softcap": 4.0,
    "mlp_up_softcap": 25.0,
    "route_scale": 8.0,
    "use_gate_bias": true,
    "loop_config": {
      "core_start": 6,
      "core_end": 18,
      "num_passes": 3,
      "gate_rank": 64,
      "is_varloop": false
    }
  },
  "vision_config": {
    "model_type": "inkling2_vision",
    "text_hidden_size": 2304,
    "temporal_patch_size": 2,
    "native_patch_size": 20,
    "adapter_merge_size": 2,
== rest of kvq doc ==
1. **`KIND_PREFETCH` callback (at `Layer N-2`):** Records `ev_sel`, reads back the top-1,024 index list on the dedicated copy stream, and signals the background CPU worker thread via `ev_read`.
2. **CPU Worker Deduplication & LRU Slot Planning:**
   - Unions the top-1,024 indices across all tokens in a packed speculative verification ubatch (`K + 1` tokens; if union exceeds `resident_cap`, truncates by max score).
   - Checks each requested row against the layer's resident slot table. Because adjacent decode steps repeatedly attend to the same hot context (system prompt, active files, recent tool output), **most requested rows are already resident in the 4,096-slot VRAM LRU cache** and require zero PCIe transfer.
   - Evicts only the oldest non-requested LRU slots, gathers **only the missing `Q8_0` rows** from pinned host RAM into the contiguous staging buffer `stage`, and updates the host resident mirror + slot mapping `(slots, ridx)`.
3. **`KIND_JOIN` callback (before `Layer N`):** Waits for the CPU worker to finish gathering misses, uploads `(stage, slots, ridx)` on the copy stream (~`300 KiB`/layer regardless of whether context is 32K or 500K), and records `ev_up`.
4. **Branchless Scatter (`set_rows`) & Rotating Buffers:** The main stream waits on `ev_up`, scatters the newly uploaded `Q8_0` rows from `stage` into `rkv` using `slots` (unused lanes write harmlessly to `trash_row`), and immediately launches Layer `N` attention. When `layer_bufs` rotating buffers are enabled, base mirror uploads overlap similarly on a separate `ev_base` stream.

---

## 6. Fused Two-Tier CUDA Attention Kernel (`ggml/src/ggml-cuda/kvq-attn.cu`)

At full-attention layer `il`, attention must combine three disjoint token sets **without double-counting** and **without decompressing K2V1 rows into full `D`-dimensional vectors per token**:
1. **Coarse non-resident rows:** $i \in [0, n_{\text{coarse}}) \setminus \mathcal{R}$ (scored & summed in compressed K2V1 code space).
2. **Resident exact rows:** $i \in \mathcal{R}$ (`4` pinned sinks + `4,096` LRU `Q8_0` slots in `rkv`, indexed by `ridx`).
3. **Unfitted recent tail rows:** $i \in [n_{\text{coarse}}, n_{\text{pos}})$ (exact `Q8_0` in rotating tail buffers).

### 6.1 Computing Directly in the Code Domain

Rather than applying the inverse transform $F^{-1}$ to every compressed key and value row (which would cost $O(n_{\text{coarse}} D^2)$), `kvq-attn.cu` pushes $F^{-1}$ onto the query and the per-chunk accumulator (costing only $O(n_{\text{chunk}} D^2)$ — **8,192× cheaper!**):

1. **`kvq_prep` (once per `(chunk, kv_head)`):**
   - Pre-transforms each query into the chunk's code basis: $q_t = (F_K^{-\top} q) \odot \text{step}_K$, computes the mean offset scalar $q \cdot \mu_K$, and records `max |qt|` per 32-dim slice for `f16` power-of-2 dynamic scaling.
   - Builds the bit-unpacking lookup tables (`kpair`, `vfld`) and sets bits in `resmap` for every coarse row currently present in `ridx`.
2. **`kvq_coarse` (Tensor Core MMA in code domain):**
   - Tiles coarse rows in blocks of `KVQ_T = 64` rows with double-buffered `cp.async` staging (`KVQ_NBUF = 2`), unpacking 2-bit $K$ and 1-bit $V$ codes on the fly.
   - Computes exact code-space logits $s_i = (c_{K,i}^\top q_t + q \cdot \mu_K) \cdot \text{scale} \cdot \log_2(e)$ via `f16` Tensor Core MMA.
   - **Disjoint masking:** For every row $i$ with bit `resmap[i] == 1`, forces $s_i = -\infty$ so resident tokens contribute **zero** weight to the coarse branch and are evaluated exclusively at exact `Q8_0` precision in `kvq_precise`.
   - Performs online `exp2` softmax and accumulates $V$ directly in code space via MMA ($O_{\text{code}} = \sum p_i c_{V,i}$), outputting per-block partials $(m, z, O_{\text{code}}^\top)$.
3. **`kvq_precise` (exact `Q8_0` on resident + tail):**
   - Evaluates standard exact `Q8_0` dot products and value accumulations over the resident slots (`KVQ_RROWS = 256` rows/block) and recent tail rows (`KVQ_PROWS = 64` rows/block), producing exact dim-domain partials $(m, z, O)$.
4. **`kvq_merge` & `kvq_combine` (once per `(chunk, kv_head)`):**
   - Merges block partials within each 8,192-row chunk, scales by `step_V`, and applies the inverse value transform **once per chunk**:
     $$O_{\text{chunk}} = (O_{\text{code}} \odot \text{step}_V) F_V^{-1} + z_{\text{chunk}} \cdot \mu_V$$
5. **`kvq_final` (once per `(query, kv_head)`):**
   - Performs numerically stable log-sum-exp online-softmax reduction across all coarse chunks, all resident exact partials, and all tail exact partials to write the final attention output `dst_attn` and `dst_lse`.

Because a single query attends to 500K tokens by reading **2-bit/1-bit compressed codes** (~4× less GPU HBM traffic than `Q8_0` and ~8× less than `BF16`) plus only `4,096` resident `Q8_0` rows, `--kvq` is not only smaller in VRAM — it also **cuts decode HBM bandwidth**, delivering `+12–36%` faster long-context decode even on 96 GB–128 GB GPUs where full KV caches fit in memory.

---

## 7. Companion Optimizations on `erokhins/inkling`

To hit `15.5 GiB` at 500K context and maintain high speculative decoding throughput on consumer GPUs (including Windows WDDM and unified-memory Blackwell Spark systems), the branch pairs `--kvq` with five companion optimizations:

| Optimization | Mechanism | Primary Files |
|---|---|---|
| **Position-derived FA mask (`posmask`)** | Derives causal/windowed attention bounds from token positions inside Flash Attention instead of materializing an F16 `kq_mask` tensor (`−16 KiB/tok`, `−6.7 GiB` at 384K). | `ggml/src/ggml-cuda/fattn-*.cuh`, `src/llama-graph.cpp` |
| **Multimodal VRAM swap (`--mmproj-vram-swap`)** | Releases the `~3.1 GiB` vision encoder compute buffer between multimodal calls so text decode runs inside 16 GiB. | `tools/server/server-context.cpp` |
| **Lazy grammar + `--backend-sampling` (PR #13)** | Keeps token sampling on-device (avoiding `~1 MB` logit D2H copies and CUDA graph recaptures) until a tool-call grammar actually triggers. | `common/sampling.cpp`, `tools/server/server-context.cpp` |
| **`fast_async_host_input` (PR #14)** | Eliminates per-input `cudaStreamSynchronize` s

… [truncated, full text in session-record.jsonl]
```

</details>

<details><summary><b>Tool call 1.11: <code>Bash</code></b></summary>

```json
{
 "command": "curl -s \"https://api.github.com/repos/JetBrains-Hardware/llama.cpp/issues?state=all&per_page=20\" | python3 -c \"\nimport json,sys\nd=json.load(sys.stdin)\nfor i in d: print('#%s [%s] %s  (comments:%s)'%(i['number'],i['state'],i['title'][:100],i['comments']))\n\"; echo \"== tail of blog FAQ ==\"; cd /tmp && python3 - <<'EOF'\nimport re,html\ns=open('/tmp/blog.html',encoding='utf-8',errors='ignore').read()\ns=re.sub(r'<(script|style)[^>]*>.*?</\\1>','',s,flags=re.S|re.I)\nm=re.search(r'<article.*?</article>',s,flags=re.S|re.I); body=m.group(0) if m else s\nbody=re.sub(r'<h([1-6])[^>]*>','\\n\\n### ',body); body=re.sub(r'</h[1-6]>','\\n',body)\nbody=re.sub(r'<li[^>]*>','\\n- ',body); body=re.sub(r'</p>','\\n\\n',body); body=re.sub(r'<[^>]+>','',body)\nbody=html.unescape(body); body=re.sub(r'\\n{3,}','\\n\\n',body)\ntxt='\\n'.join([l.strip() for l in body.split('\\n') if l.strip()])\ni=txt.find('Which models can this optimization be applied to?')\nprint(txt[i:i+2500])\nEOF",
 "description": "Check issues and blog FAQ"
}
```

</details>

<details><summary>Result: <code>Bash</code> (4662 chars, status=completed)</summary>

```text
Stdout: #20 [closed] docs: rewrite README for the Inkling 2 Mini 500k release  (comments:0)
#19 [closed] kvq : pass is_v explicitly to ggml_kvq_fit_pack  (comments:0)
#18 [closed] kvq: fix Qwen image processing with dense cache positions  (comments:0)
#17 [closed] docs: add detailed two-tier KV cache (--kvq) algorithm & implementation reference  (comments:0)
#16 [closed] cuda: add NVFP4 Tensor Core MMA + half-unit (128) tail support to mmq-few (K=4/K=7 MoE speedup)  (comments:0)
#15 [closed] cuda: support odd nunits (2304 = 9x256) and src1 q8_1 cache in mmq-few  (comments:0)
#14 [closed] ggml-backend, cuda: backport fast_async_host_input (-9.2 ms/step on WDDM/WSL2)  (comments:0)
#13 [closed] sampling, inkling: keep --backend-sampling active until lazy tool-call grammar triggers  (comments:1)
#12 [closed] unicode: add O(N) custom GPT-4o/Inkling2 pre-tokenizer splitter (fixes MSVC regex_error)  (comments:1)
#11 [closed] kvq, inkling2: 500k decode VRAM optimizations (-348 MiB) and KV measurement harness  (comments:0)
#10 [closed] cuda: fix F16/BF16 KV query load in fattn-vec GQA-3 sharing  (comments:0)
#9 [closed] inkling2: revert decode kvq qstat/gstat skip (fix multi-turn chunk stat starvation)  (comments:1)
#8 [closed] cuda, inkling2: fused loop control (PDL-safe), fast DSpark Markov head/argmax, warp q8_0 KV writes &  (comments:3)
#7 [open] server: accept spec-shaped /v1/responses assistant messages & reasoning items  (comments:0)
#6 [closed] inkling2, cuda: batched loop messages, position-derived FA tile skip, and GQA-3 decode K/V sharing  (comments:0)
#5 [closed] inkling2, cuda: port Inkling-2 CUDA decode fusions & graph dedupe (+40% prefill, +35-48% decode, 152  (comments:0)
#4 [closed] inkling2, kvq: fix 4 bugs breaking --kvq with --parallel > 1 and long-context scratch prefill  (comments:0)
#3 [open] CUDA: stage compact GGUF weights for native FP4 prefill on GB10  (comments:0)
#2 [open] sycl: faster prompt reading on Intel Arc, fp16 Windows SYCL release  (comments:0)
#1 [open] CUDA: speed up Qwen prefill and add DFlash2 tree verification  (comments:0)
== tail of blog FAQ ==
Which models can this optimization be applied to?
We have tested and confirmed that it works with Qwen3.8-27B, Inkling-2-Mini, and SenseNova-Loop-9B-AWQ. Many other models have similar structural characteristics, so this approach should be applicable to them as well, but each model needs to be tested individually.
### Why is it still in preview?
Currently, we are using a custom build of llama.cpp with ~100 commits applied on top of its main branch. It will take some time to stabilize these changes and, hopefully, merge them into the llama.cpp main branch. Also, the Inkling-2-Mini model was only recently released, and new performance optimizations are being added to the main branch every hour. The point is that, at such a rapid pace of development, bugs in some corner cases are inevitable.
### What are the current limitations?
The first and biggest limitation is that this is still a preview and has only been tested on Nvidia cards, so you should expect bugs. Please report them here; we will start fixing them right away.
Second, we need to improve the UX in cases where Windows and the model share the same GPU.
Then, there is a long list of TODOs:
- Support multiple parallel requests
- Reduce RAM consumption
- Reduce the drafter’s memory consumption
- Test and support additional models
- Split the current development branch into branches that can be merged into the llama.cpp main branch
- e.t.c.
### Do these optimizations help only with discrete GPUs?
Yes and no. The main benefit of these optimizations is saving VRAM by using RAM instead. But total memory consumption is higher because we need to store not just the KV cache but also a compressed version of it. So, in terms of memory consumption, there is no benefit to using them on devices with unified memory.
However, these optimizations also reduce the total amount of data read during each decoding pass. This is because we read only a fixed number of Q8 KV entries together with the complete compressed KV cache. So, in theory, this could improve decoding speed at longer context lengths on devices with unified memory as well.
### Are these optimizations specific to llama.cpp?
No, they are not. We hope that the community will implement these optimizations in other inference engines as well.
### Can these optimizations help deploy huge models on server hardware?
It depends on the model, traffic profile, and specific hardware. But at first glance, we believe they could.
### Where can I read more about the impleme

Stderr: (empty)
Exit Code: 0
Signal: (none)
```

</details>

### Assistant (visible reply) · 2026-12-04 08:35:16 +08:00

It's real — but it's a **preview fork**, not the official `llama.cpp`, and the quote oversells it in a couple of specific ways. Here's what I found after digging into the repo, the JetBrains blog post, the algorithm doc, and the model config.

## What it actually is

`JetBrains-Hardware` is a separate (unverified) GitHub org whose members ship `junie-local`; the repo is a fork of `ggml-org/llama.cpp` on branch `inkling2-mini-500k`, with commits from Stanislav Erokhin and Vladimir Sotnikov, and a matching post on [blog.jetbrains.com/junie](https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/). The model files it references all exist on HuggingFace. So: not a scam, not a typosquat — a JetBrains research preview with **6 stars and no upstream PR**, self-described as "not ready to be merged."

The mechanism, stripped of hype:

| Step | Trick |
|---|---|
| Prefill | Stream exact Q8 KV **one full-attention layer at a time** from pinned RAM over PCIe; a 2048-token ubatch takes ~350 ms, ~7 ms/layer, enough to hide a 500 MiB transfer |
| Decode | Can't stream — 200–300 µs/layer buys you ~15 MiB. So keep a 4× smaller compressed cache resident |
| Compression | Per-8K-chunk whitening transform fit to minimize **attention-weighted** error (query Gram matrix for K, `o_proj` Gram for V), then reverse water-filling bit allocation → ~2 bits/K, ~1 bit/V |
| Prefetch | Predict layer N's attention from layer N−2's hidden state, pull top-1024 rows, dedupe against a 4096-slot LRU of exact Q8 rows |

## What's genuinely clever

- **Computing attention in the code domain.** Instead of inverse-transforming every compressed key, they push `F⁻¹` onto the query and the per-chunk accumulator — `O(n_chunk·D²)` instead of `O(n_coarse·D²)`, ~8192× cheaper. That's why it's *faster*, not just smaller, and why decode improves +12–36% even on a 96 GB card where the full cache fits.
- **Bit allocation that follows the metric.** Allocating bits by `log₂(σ²)` after whitening in the *attention* metric (not plain MSE) is the right objective, and it's why 1.5 bits/dim doesn't collapse.
- **1 bit for V is defensible here.** Inkling-2-Mini sets `use_value_norm_no_gamma: true`, so V rows are unit-norm — you're quantizing direction on a sphere, and they drop the per-row gain word entirely. Model-specific, but correct.
- **N−2 lookahead + LRU.** Cross-layer residual similarity to prefetch two layers early, then exploit the fact that consecutive tokens hit the same system prompt/files. This is what turns "wait for PCIe" into "zero stall."

## Where the quote is wrong

> "1.5 bits" — it's 2 bits K + 1 bit V, and the doc says effective cost is **~2 bits** once per-chunk transform tables are counted. 1.5 is the honest average of the two, not the storage rate.

> "zero performance loss" — their own numbers: **KL divergence 0.0082, 97.8% top-1 agreement** against a BF16-KV reference. That's excellent, and it beats naive Q4 KV (0.0101 / 97.2%), but it isn't zero. The fair claim is "the KV compression costs about as much as the Q3 weight quantization you were already doing," which is what the SWE-bench/Terminal-Bench parity results actually show.

> "500K on 16 GB" — the architecture does half the work. Inkling-2-Mini has **only 4 full-attention layers out of 24**, 8 KV heads, head_dim 128, and a 1024-token sliding window on the rest. Q8 KV at 500K is only ~8.5 GiB to begin with. On a dense 32-layer/32-KV-head model the same trick would not produce 500K on 16 GB. They did test Qwen3.8-27B and SenseNova-Loop-9B, but "500K" is not a general number.

Also worth noting: they're upfront that the 2.1× prefill gain comes from the `posmask` optimization (deriving the causal mask instead of materializing a 16 KiB/token `kq_mask` — 6.7 GiB at 384K), *not* from KV offloading. That kind of honesty is a good sign.

## What I'd worry about

- **The sparsity assumption is the whole bet.** "Keep the top 64 attention weights and it still works" holds for coding trajectories, where attention concentrates on the system prompt and a few files. It's exactly the workload where needle-in-a-haystack or diffuse multi-document reasoning would break — and their eval suite (KL/top-1 on 25 coding prompts, SWE-bench, Terminal-Bench) doesn't test that.
- **Preview-grade ergonomics.** One slot only, no context shift, no cache reuse, CUDA only, 13 GiB of pinned host RAM (use a 32 GB machine), and you must run the display off the iGPU because an idle browser eats the 1 GiB of headroom you don't have.
- **Per-model tuning.** Chunk-fitted codebooks and thresholds mean each new architecture needs re-validation; `--kvq` currently special-cases `qwen35` and `inkling2`.
- **No independent replication.** 6 stars, issues are almost all their own PRs. Treat the benchmarks as vendor numbers until someone reproduces them.

**Bottom line:** the systems engineering is real and better than the tweet implies — the code-domain attention and the metric-weighted bit allocation are the parts worth stealing, and the two-tier split (stream during prefill, compress during decode) is a clean framing of why the two phases need opposite solutions. The marketing isn't wrong so much as load-bearing on one unusually KV-friendly model. Watch for the upstream PR and for anyone running long-context retrieval evals on it; that's where this either holds up or quietly falls apart.


---

## Turn 2 — User · 2026-12-04 09:16:02 +08:00

```text
so this will only works for coding tasks only? Will it hold on context shift, cache reuse?
i am not looking for general applicable to all tuning. what i want to know is if it stable on specific use case with clear boundaries
```

<details><summary><b>Tool call 2.1: <code>Bash</code></b></summary>

```json
{
 "command": "cd /tmp && B=https://raw.githubusercontent.com/JetBrains-Hardware/llama.cpp/inkling2-mini-500k\nfor f in common/arg.cpp tools/server/server-context.cpp src/llama-kvq-store.h; do\n  out=$(echo $f | tr '/' '_')\n  curl -s \"$B/$f\" -o \"/tmp/kvq_$out\" -w \"$f %{http_code} %{size_download}\\n\"\ndone\necho \"=== arg.cpp kvq ===\"; grep -n -i \"kvq\" /tmp/kvq_common_arg.cpp | head -60",
 "description": "Fetch and grep arg parsing for kvq"
}
```

</details>

<details><summary>Result: <code>Bash</code> (4672 chars, status=completed)</summary>

```text
Stdout: common/arg.cpp 200 237438
tools/server/server-context.cpp 200 324560
src/llama-kvq-store.h 200 35606
=== arg.cpp kvq ===
1718:        "compute buffers per phase: a single-sequence GPU context frees the prompt compute buffers while it generates (default: enabled with --kvq and for the DFlash drafter, disabled otherwise)",
2455:        {"--kvq"},
2460:            params.kvq.enabled = true;
2462:    ).set_env("LLAMA_ARG_KVQ").set_examples({LLAMA_EXAMPLE_SERVER}));
2464:        {"--kvq-prefetch-n"}, "N",
2465:        string_format("two-tier KV cache: rows per (kv head, position) prefetched to the resident set (default: %d)", params.kvq.prefetch_n),
2470:            params.kvq.prefetch_n = value;
2472:    ).set_env("LLAMA_ARG_KVQ_PREFETCH_N").set_examples({LLAMA_EXAMPLE_SERVER}));
2474:        {"--kvq-resident-cap"}, "N",
2475:        string_format("two-tier KV cache: resident q8_0 rows per (attention layer, kv head), 0 = 8 x prefetch_n, the whole request of a verify batch of 8; a larger union is cut by the max score (default: %d)", params.kvq.resident_cap),
2480:            params.kvq.resident_cap = value;
2482:    ).set_env("LLAMA_ARG_KVQ_RESIDENT_CAP").set_examples({LLAMA_EXAMPLE_SERVER}));
2484:        {"--kvq-lead"}, "N",
2485:        string_format("two-tier KV cache: the prefetch of an attention layer starts N layers earlier, 0 = no prefetch (default: %d)", params.kvq.lead),
2490:            params.kvq.lead = value;
2492:    ).set_env("LLAMA_ARG_KVQ_LEAD").set_examples({LLAMA_EXAMPLE_SERVER}));
2494:        {"--kvq-layer-bufs"}, "N|all",
2498:                params.kvq.layer_bufs = -1;
2505:            params.kvq.layer_bufs = n;
2507:    ).set_env("LLAMA_ARG_KVQ_LAYER_BUFS").set_examples({LLAMA_EXAMPLE_SERVER}));
2509:        {"--kvq-scr-block"}, "N",
2510:        string_format("two-tier KV cache: a prompt ubatch attends over the host rows in key blocks of N rows (multiple of 256) without a mask, 0 = one attention with a mask over all rows (default: %d)", params.kvq.scr_block),
2515:            params.kvq.scr_block = value;
2517:    ).set_env("LLAMA_ARG_KVQ_SCR_BLOCK").set_examples({LLAMA_EXAMPLE_SERVER}));
2519:        {"--kvq-prefill-free-codes"},
2523:            params.kvq.prefill_free_codes = true;
2525:    ).set_env("LLAMA_ARG_KVQ_PREFILL_FREE_CODES").set_examples({LLAMA_EXAMPLE_SERVER}));
2527:        {"--kvq-host-prealloc"},
2529:        "when a sequence first needs it and gives it back to the OS when no sequence holds the page any more, see --kvq-host-keep-mib)",
2531:            params.kvq.host_prealloc = true;
2533:    ).set_env("LLAMA_ARG_KVQ_HOST_PREALLOC").set_examples({LLAMA_EXAMPLE_SERVER}));
2535:        {"--kvq-host-max-mib"}, "N",
2536:        string_format("two-tier KV cache: cap of the pinned host memory of the pages of the pool in MiB; a batch that needs pages over the cap fails like a full cache, 0 = no cap (default: %d)", params.kvq.host_max_mib),
2541:            params.kvq.host_max_mib = value;
2543:    ).set_env("LLAMA_ARG_KVQ_HOST_MAX_MIB").set_examples({LLAMA_EXAMPLE_SERVER}));
2545:        {"--kvq-host-keep-mib"}, "N",
2546:        string_format("two-tier KV cache: when no sequence holds a page of the pool any more (slot cleared or evicted, rollback) its pinned host memory goes back to the OS, in a background thread; keep up to N MiB of released pages for reuse, 0 = give everything back (default: %d); --kvq-host-prealloc keeps everything", params.kvq.host_keep_mib),
2551:            params.kvq.host_keep_mib = value;
2553:    ).set_env("LLAMA_ARG_KVQ_HOST_KEEP_MIB").set_examples({LLAMA_EXAMPLE_SERVER}));
2555:        {"--kvq-tail"}, "N",
2561:            params.kvq.tail = value;
2563:    ).set_env("LLAMA_ARG_KVQ_TAIL").set_examples({LLAMA_EXAMPLE_SERVER}));
2565:        {"--kvq-chunk"}, "N",
2566:        string_format("two-tier KV cache: rows per chunk, each chunk gets its own K and V tables (default: %d)", params.kvq.chunk),
2571:            params.kvq.chunk = value;
2573:    ).set_env("LLAMA_ARG_KVQ_CHUNK").set_examples({LLAMA_EXAMPLE_SERVER}));
2575:        {"--kvq-rem"}, "{own,merge}",
2580:                params.kvq.rem = 0;
2582:                params.kvq.rem = 1;
2587:    ).set_env("LLAMA_ARG_KVQ_REM").set_examples({LLAMA_EXAMPLE_SERVER}));
2589:        {"--kvq-min-rows"}, "N",
2590:        string_format("two-tier KV cache, --kvq-rem own: the fewest rows after the last complete chunk that get a chunk of their own, fewer stay precise (default: %d)", params.kvq.min_rows),
2595:            params.kvq.min_rows = value;
2597:    ).set_env("LLAMA_ARG_KVQ_MIN_ROWS").set_examples({LLAMA_EXAMPLE_SERVER}));

Stderr: (empty)
Exit Code: 0
Signal: (none)
```

</details>

<details><summary><b>Tool call 2.2: <code>Bash</code></b></summary>

```json
{
 "command": "cd /tmp && grep -n -i \"kvq\" /tmp/kvq_tools_server_server-context.cpp | head -60; echo \"=== validation in arg.cpp/common ===\"; grep -n -i -B3 -A6 \"context shift\\|cache_reuse\\|n_parallel\\|kvq.enabled\" /tmp/kvq_common_arg.cpp | grep -i -A6 -B3 \"kvq\" | head -80",
 "description": "Grep server context and validation logic"
}
```

</details>

<details><summary>Result: <code>Bash</code> (6467 chars, status=completed)</summary>

```text
Stdout: 828:        print_timings_kvq();
831:    // --kvq: one line with the fitted chunks and the packed attention counters since the previous print
832:    void print_timings_kvq() const {
836:        llama_kvq_fit_progress fp;
837:        llama_kvq_counters_all ca;
838:        if (!llama_memory_kvq_fit_get_progress(mem, id, fp) || !llama_memory_kvq_get_counters(mem, ca)) {
841:        llama_kvq_counters s;
849:        SLT_INF(*this, "kvq: coarse rows = %d (%d chunks), host rows = %d, drops = %d, failed = %d, folds = %d (%.2f s), end-of-prompt fits = %d (%.2f s); "
853:        llama_memory_kvq_reset_counters(mem);
854:        llama_kvq_memory_info mi;
855:        if (llama_memory_kvq_get_memory_info(mem, mi)) {
856:            SLT_INF(*this, "kvq: pool: %d of %d pages held (%d shared), pinned host memory of %d pages = %.1f MiB (%d allocations in %.2f s, %d freed in %.2f s, %d waits that blocked %.3f s)\n",
905:    // mem_done: the memory of the target context of other was already copied (llama_memory_kvq_seq_cp_try, --kvq)
1167:    // --kvq: progress of the fitter of each slot at the previous log
1168:    struct kvq_progress_last {
1173:    std::vector<kvq_progress_last> kvq_last;
1175:    // --kvq: a log line when the coarse region of a slot changes (cheap, no sync)
1176:    void kvq_log_progress() {
1177:        kvq_last.resize(slots.size());
1179:            llama_kvq_fit_progress fp;
1180:            if (!llama_memory_kvq_fit_get_progress(llama_get_memory(ctx_tgt), slot.id, fp)) {
1183:            auto & last = kvq_last[slot.id];
1185:                SLT_INF(slot, "kvq: the coarse region dropped back to %d rows (%d drops so far)\n", fp.n_coarse, fp.n_drop);
1187:                SLT_INF(slot, "kvq: coarse region = %d rows (%d chunks), last job %.2f s (%.2f s since its statistics), %d jobs running\n",
1191:                SLT_WRN(slot, "%s", "kvq: the fit failed, the coarse region does not grow\n");
1224:    // --kvq: tokens of the batch from the current offset that decode() dropped with their failed slot (0 = none)
1225:    int32_t kvq_n_dropped = 0;
3700:                if (ok && kvq_n_dropped > 0) {
3701:                    // --kvq: the slot of these tokens failed (pool full), nothing to post-process for them
3702:                    off_next = off + kvq_n_dropped;
3703:                    kvq_n_dropped = 0;
4411:                                if (params_base.kvq.enabled) {
4412:                                    // --kvq: the copy may need a free page of the pool, seq_cp would abort: ask first, purge idle slots while
4417:                                    while (!llama_memory_kvq_seq_cp_try(mem_tgt, slot.id, other.id)) {
4422:                                        SRV_WRN("%s", "kvq: the pool of pages is full for the copy of the shared prompt, retrying after purging an idle slot\n");
4425:                                        const std::string err = "kvq: the pool of pages is full, cannot copy the shared prompt";
4785:        kvq_log_progress();
4787:        if (ret == 1 && params_base.kvq.enabled) {
4790:                SRV_WRN("%s", "kvq: the pool of pages is full, retrying after purging an idle slot\n");
4801:                SRV_WRN("kvq: the pool of pages is full, retrying slot by slot, off = %d, n_batch = %d -> %d\n", off, n_batch, run);
4809:                    send_error(slot, "kvq: the pool of pages is full, the slot cannot grow its context (" + std::to_string(slot.prompt.n_tokens()) + " tokens held)");
4814:            kvq_n_dropped = run;
4900:                bool kvq_copy_failed = false;
4908:                    // --kvq: the parent is fitted to the end of its prompt first, the children share its complete chunk pages and copy the last one
4910:                    if (params_base.kvq.enabled && child == children.front()) {
4911:                        llama_memory_kvq_fit_wait(llama_get_memory(ctx_tgt), slot.id);
4914:                    if (params_base.kvq.enabled) {
4919:                        while (!llama_memory_kvq_seq_cp_try(mem_tgt, slot.id, child->id)) {
4921:                                kvq_copy_failed = true;
4924:                            SRV_WRN("%s", "kvq: the pool of pages is full for the copy of the prompt (n > 1), retrying after purging an idle slot\n");
4926:                        if (kvq_copy_failed) {
4935:                if (kvq_copy_failed) {
4939:                    const std::string err = "kvq: the pool of pages is full, cannot copy the prompt for n > 1";
5016:                // --kvq: the prompt is done when it is fitted up to its end (the rows after the last complete chunk too) and no fit work runs
5017:                if (params_base.kvq.enabled) {
5019:                    llama_memory_kvq_fit_wait(llama_get_memory(ctx_tgt), slot.id);
5020:                    llama_kvq_fit_progress fp;
5021:                    llama_memory_kvq_fit_get_progress(llama_get_memory(ctx_tgt), slot.id, fp);
5022:                    SLT_INF(slot, "kvq: waited %.3f s for the fitter at the end of the prompt, coarse region %d rows\n", (ggml_time_us() - t_wait_start)*1e-6, fp.n_coarse);
5023:                    llama_kvq_memory_info mi;
=== validation in arg.cpp/common ===
1739-    add_opt(common_arg(
1740-        {"--chunks"}, "N",
--
2455-        {"--kvq"},
2456-        "two-tier KV cache (qwen35, inkling2): small batches attend through packed K/V codes and a resident set of q8_0 rows\n"
2457-        "from pinned host memory, the K and V tables are fitted per 8k chunk in the background; forces 1 slot, q8_0 K/V,\n"
2458:        "flash attention, no context shift, no cache reuse; slot save / restore and the RAM prompt cache work (default: disabled)",
2459-        [](common_params & params) {
2460:            params.kvq.enabled = true;
2461-        }
2462-    ).set_env("LLAMA_ARG_KVQ").set_examples({LLAMA_EXAMPLE_SERVER}));
2463-    add_opt(common_arg(
2464-        {"--kvq-prefetch-n"}, "N",
2465-        string_format("two-tier KV cache: rows per (kv head, position) prefetched to the resident set (default: %d)", params.kvq.prefetch_n),
2466-        [](common_params & params, int value) {
--
2669-        // this is to make sure this option appears in the server-specific section of the help message
2670-        add_opt(common_arg(
2671-            {"-np", "--parallel"}, "N",
2672:            string_format("number of server slots (default: %d, -1 = auto)", params.n_parallel),

Stderr: (empty)
Exit Code: 0
Signal: (none)
```

</details>

<details><summary><b>Tool call 2.3: <code>Bash</code></b></summary>

```json
{
 "command": "cd /tmp && B=https://raw.githubusercontent.com/JetBrains-Hardware/llama.cpp/inkling2-mini-500k\ncurl -s \"$B/src/llama-context.cpp\" -o kvq_ctx.cpp -w \"ctx %{http_code} %{size_download}\\n\"\ncurl -s \"$B/src/llama-memory-hybrid-kvq.cpp\" -o kvq_mem.cpp -w \"mem %{http_code} %{size_download}\\n\"\necho \"=== ctx: kvq guards ===\"; grep -n -i \"kvq\" kvq_ctx.cpp | head -50\necho \"=== ctx: shift / reuse ===\"; grep -n -i \"context shift\\|cache_reuse\\|can_shift\\|seq_rm\" kvq_ctx.cpp | head -30",
 "description": "Check context-level kvq guards"
}
```

</details>

<details><summary>Result: <code>Bash</code> (3029 chars, status=completed)</summary>

```text
Stdout: ctx 200 208349
mem 200 70141
=== ctx: kvq guards ===
10:#include "llama-memory-hybrid-kvq.h"
167:              uint32_t kvq_tail) :
430:    cparams.kvq_tail   = kvq_tail;
436:    if (cparams.kv_unified || kvq_tail > 0) {
566:            /*.kvq_tail  =*/ cparams.kvq_tail,
570:        mem_kvq = dynamic_cast<llama_memory_hybrid_kvq *>(memory.get());
573:        if (mem_kvq != nullptr) {
818:    sched_copy_early = mem_kvq != nullptr;
819:    if (auto * kvq = mem_kvq) {
820:        kvq->set_backends(backend_ptrs);
822:        kvq->set_tg_cb([this]() {
836:    if (auto * kvq = mem_kvq; kvq && kvq->fit_graph_kind() != kvq_fit_graph) {
837:        kvq_fit_graph      = kvq->fit_graph_kind();
875:    auto * kvq = mem_kvq;
901:    if (kvq && !kvq->prompt_bufs_alloc()) {
993:        const bool tg_grow = kvq && kvq->fit_graph_kind() > 0;
1012:    if (kvq && !cparams.training && kvq->n_packed_streams() > 1 && !model.no_alloc()) {
1013:        const uint32_t n_pk   = kvq->n_packed_streams();
1014:        const uint32_t n_pk_l = (uint32_t) std::max(1, kvq->get_params().max_batch);
1019:        llama_memory_context_ptr mctx_pk = kvq->init_full_packed();
1022:                    "--kvq with --parallel %u): lower --parallel or the context size", n_pk, n_pk_l, n_seqs));
1030:        const size_t per = kvq->get_store()->stream_device_bytes();
2011:    const auto * kctx = dynamic_cast<const llama_memory_hybrid_kvq_context *>(mctx);
2049:    if (auto * kvq = mem_kvq; kvq && kvq->get_store()) {
2050:        kvq->get_store()->synchronize();
2076:    if (auto * kvq = mem_kvq; kvq && kvq->get_store()) {
2077:        kvq->get_store()->synchronize();
2078:        kvq->get_store()->codes_free();
2118:    if (const auto * kctx = dynamic_cast<const llama_memory_hybrid_kvq_context *>(mctx); kctx && !kctx->codes_alloc(ubatch)) {
2168:        if (mem_kvq && !phase_on && cparams.n_seq_max > 1) {
2714:                if (auto * kvq = dynamic_cast<llama_memory_hybrid_kvq *>(memory.get())) {
2715:                    kvq->seq_rm_rows(s, pos_min[s], -1);
3512:    if (auto * kvq = lctx->mem_kvq; kvq && kvq->sched_copy(backend, src, dst, graph)) {
4824:// kvq_tail > 0: the memory of the context is the two-tier KV cache (llama_init_from_model_kvq), a ring of kvq_tail cells
4828:                    uint32_t   kvq_tail) {
4955:        auto * ctx = new llama_context(*model, params, kvq_tail);
4978:llama_context * llama_init_from_model_kvq(
4981:    const llama_kvq_config   & cfg) {
4988:    if (!llama_model_supports_kvq(model, &why)) {
5007:    llama_kvq_params kp = cfg.params;
5009:    if (!llama_memory_kvq_fit_enable(llama_get_memory(ctx), cfg.fit, kp)) {
=== ctx: shift / reuse ===
2715:                    kvq->seq_rm_rows(s, pos_min[s], -1);
2717:                    memory->seq_rm(s, pos_min[s], -1);
5299:bool llama_memory_seq_rm(
5308:    return mem->seq_rm(seq_id, p0, p1);
5380:bool llama_memory_can_shift(llama_memory_t mem) {
5385:    return mem->get_can_shift();

Stderr: (empty)
Exit Code: 0
Signal: (none)
```

</details>

<details><summary><b>Tool call 2.4: <code>Bash</code></b></summary>

```json
{
 "command": "cd /tmp && echo \"=== mem: can_shift/seq_rm/seq_cp ===\"; grep -n -i \"can_shift\\|seq_rm\\|seq_cp\\|seq_add\\|seq_div\" kvq_mem.cpp | head -40\necho; echo \"=== ctx 2680-2740 ===\"; sed -n '2680,2745p' kvq_ctx.cpp",
 "description": "Inspect shift support in kvq memory"
}
```

</details>

<details><summary>Result: <code>Bash</code> (7434 chars, status=completed)</summary>

```text
Stdout: === mem: can_shift/seq_rm/seq_cp ===
396:        get_mem_attn()->seq_rm(seq, seqs[seq].n_released, n);
459:bool llama_memory_hybrid_kvq::get_can_shift() const {
490:    llama_memory_hybrid::seq_rm(seq, -1, -1);
492:        mem_swa->seq_rm(seq, -1, -1);
500:bool llama_memory_hybrid_kvq::seq_rm(llama_seq_id seq_id, llama_pos p0, llama_pos p1) {
502:        return seq_rm_rows(seq_id, p0, p1);
507:            ok = seq_rm(seq, p0, p1) && ok;
512:    return seq_rm_rows(seq_id, pos_cache(seq_id, p0), pos_cache(seq_id, p1));
515:bool llama_memory_hybrid_kvq::seq_rm_rows(llama_seq_id seq_id, llama_pos p0, llama_pos p1) {
518:            GGML_ABORT("seq_rm of sequence %d: the two-tier KV cache (--kvq) has %d sequences (n_seq_max)", seq_id, store->n_seq());
524:                ok = seq_rm_rows(s, p0, p1) && ok;
540:                mem_swa->seq_rm(seq_id, p0, p1);
542:            return llama_memory_hybrid::seq_rm(seq_id, p0, p1);
545:            GGML_ABORT("seq_rm of positions [%d, %d) is not supported by the two-tier KV cache (--kvq): it can only remove the end of the sequence (here [p0, -1) with p0 <= %d). Removing a middle range is not supported. Disable the context shift and --cache-reuse, or run without --kvq.", p0, p1, pos_max);
547:        if (!llama_memory_hybrid::seq_rm(seq_id, p0, p1)) {
551:            mem_swa->seq_rm(seq_id, p0, p1);
577:        GGML_ABORT("seq_rm of positions [%d, %d) is not supported by the two-tier KV cache (--kvq): it would remove the packed coarse region [0, %d), only the end of the sequence after it can be removed. Disable the context shift and --cache-reuse, or run without --kvq.", p0, p1, store->n_coarse(std::max<llama_seq_id>(seq_id, 0)));
580:    return llama_memory_hybrid::seq_rm(seq_id, p0, p1);
588:void llama_memory_hybrid_kvq::seq_cp(llama_seq_id seq_id_src, llama_seq_id seq_id_dst, llama_pos p0, llama_pos p1) {
589:    if (!seq_cp_impl(seq_id_src, seq_id_dst, p0, p1, false)) {
591:        GGML_ABORT("seq_cp of sequence %d to %d failed", seq_id_src, seq_id_dst);
597:bool llama_memory_hybrid_kvq::seq_cp_try(llama_seq_id seq_id_src, llama_seq_id seq_id_dst) {
598:    return seq_cp_impl(seq_id_src, seq_id_dst, 0, -1, true);
601:bool llama_memory_hybrid_kvq::seq_cp_impl(llama_seq_id seq_id_src, llama_seq_id seq_id_dst, llama_pos p0, llama_pos p1, bool try_pages) {
604:            GGML_ABORT("seq_cp is not supported by the two-tier KV cache (--kvq) without the fit mode");
606:        llama_memory_hybrid::seq_cp(seq_id_src, seq_id_dst, p0, p1);
610:        GGML_ABORT("seq_cp of sequence %d to %d: the two-tier KV cache (--kvq) has %d sequences (n_seq_max)", seq_id_src, seq_id_dst, store->n_seq());
624:        GGML_ABORT("seq_cp of positions [%d, %d) is not supported by the two-tier KV cache (--kvq): it copies a whole sequence ([0, -1), or up to a position at or after its last one, here %d). Copy the whole sequence and remove the end with seq_rm, or run without --kvq.", p0, p1, n_src - 1);
627:        GGML_ABORT("seq_cp of sequence %d: its fit failed, the sequence cannot be copied", src);
650:        GGML_ABORT("seq_cp of sequence %d to %d: the page pool of the two-tier cache has no page for the copy of the last page of the sequence (%d of %d pages free; --kvq-host-max-mib?). llama-server and other callers that can fail should call llama_memory_kvq_seq_cp_try (src/llama-ext.h), which returns false and changes nothing.", src, dst, store->get_pool().n_free(), store->get_pool().n_pages());
654:    llama_memory_hybrid::seq_cp(src, dst, -1, -1);
656:        mem_swa->seq_cp(src, dst, -1, -1);
678:                seq_rm(s, -1, -1);
699:void llama_memory_hybrid_kvq::seq_add(llama_seq_id seq_id, llama_pos p0, llama_pos p1, llama_pos shift) {
701:        GGML_ABORT("seq_add is not supported by the two-tier KV cache (--kvq): qwen35 uses IMROPE, its keys cannot be shifted in any KV cache (llama_memory_can_shift is false without --kvq too). Disable the context shift and --cache-reuse.");
704:    llama_memory_hybrid::seq_add(seq_id, p0, p1, shift);
707:void llama_memory_hybrid_kvq::seq_div(llama_seq_id seq_id, llama_pos p0, llama_pos p1, int d) {
709:        GGML_ABORT("seq_div is not supported by the two-tier KV cache (--kvq): qwen35 uses IMROPE, its keys cannot be shifted in any KV cache (llama_memory_can_shift is false without --kvq too). Disable the context shift (self-extend).");
712:    llama_memory_hybrid::seq_div(seq_id, p0, p1, d);
988:        LLAMA_LOG_ERROR("%s: --kvq-rem merge needs n_seq_max = 1 (got %u): a merged group rewrites the tables of the last complete chunk, and the complete chunk pages that sequences share (seq_cp) must never change; use --kvq-rem own\n", __func__, kv->get_n_seq_max());

=== ctx 2680-2740 ===
            } else {
                for (uint32_t i = 0; i < ubatch.n_tokens; i++) {
                    n_outputs_new += (int32_t) (ubatch.output[i] != 0);
                }
            }

            // needs to happen before the graph is built
            n_outputs = n_outputs_new;
        }

        ggml_status status;

        const auto * res = process_ubatch(ubatch, ctx_type_to_graph_type(cparams.ctx_type), mctx.get(), status);

        if (!res) {
            // the last ubatch failed or was aborted -> remove all positions of that ubatch from the memory module
            llama_pos pos_min[LLAMA_MAX_SEQ];
            for (int s = 0; s < LLAMA_MAX_SEQ; ++s) {
                pos_min[s] = std::numeric_limits<llama_pos>::max();
            }

            for (uint32_t i = 0; i < ubatch.n_tokens; ++i) {
                const auto & seq_id = ubatch.seq_id[i][0];

                pos_min[seq_id] = std::min(pos_min[seq_id], ubatch.pos[i]);
            }

            for (int s = 0; s < LLAMA_MAX_SEQ; ++s) {
                if (pos_min[s] == std::numeric_limits<llama_pos>::max()) {
                    continue;
                }

                LLAMA_LOG_WARN("%s: removing memory module entries for seq_id = %d, pos = [%d, +inf)\n", __func__, s, pos_min[s]);

                if (auto * kvq = dynamic_cast<llama_memory_hybrid_kvq *>(memory.get())) {
                    kvq->seq_rm_rows(s, pos_min[s], -1);
                } else {
                    memory->seq_rm(s, pos_min[s], -1);
                }
            }

            switch (status) {
                case GGML_STATUS_ABORTED:      return  2;
                case GGML_STATUS_ALLOC_FAILED: return -2;
                case GGML_STATUS_FAILED:       return -3;
                case GGML_STATUS_SUCCESS:      GGML_ABORT("should not happen");
            }
        }

        // plot the computation graph in dot format (for debugging purposes)
        //if (n_past%100 == 0) {
        //    ggml_graph_dump_dot(gf, NULL, "llama.dot");
        //}

        auto * t_logits  = res->get_logits();
        auto * t_embd    = cparams.embeddings       ? res->get_embd()     : nullptr;
        auto * t_h_nextn = cparams.embeddings_nextn ? res->get_h_nextn()  : nullptr;

        if (t_embd && res->get_embd_pooled()) {
            t_embd = res->get_embd_pooled();
        }

        // extract logits
        if (logits.data && t_logits && n_outputs > 0 && needs_raw_logits(ubatch, sampling.samplers, sampling.bypassed)) {
            ggml_backend_t backend_res = ggml_backend_sched_get_tensor_backend(sched.get(), t_logits);
            GGML_ASSERT(backend_res != nullptr);

Stderr: (empty)
Exit Code: 0
Signal: (none)
```

</details>

<details><summary><b>Tool call 2.5: <code>Bash</code></b></summary>

```json
{
 "command": "cd /tmp && sed -n '455,470p' kvq_mem.cpp; echo \"=== server: context_shift / cache_reuse with kvq ===\"; grep -n -i \"context_shift\\|cache_reuse\\|can_shift\" kvq_tools_server_server-context.cpp | head -20; echo \"=== n_parallel force ===\"; grep -n -i -B2 -A8 \"kvq.enabled\" /tmp/kvq_common_arg.cpp | sed -n '1,10p'; echo \"=== server startup guard ===\"; grep -n -i -B4 -A10 \"kvq\" /tmp/kvq_tools_server_server-context.cpp | grep -n -i \"n_parallel\\|shift\\|reuse\" | head",
 "description": "Confirm can_shift and server guards"
}
```

</details>

<details><summary>Result: <code>Bash</code> (2505 chars, status=completed)</summary>

```text
Stdout: uint32_t llama_memory_hybrid_kvq::n_packed_streams() const {
    return store && params.enabled && store->scratch_ok() ? (uint32_t) store->n_streams() : 0;
}

bool llama_memory_hybrid_kvq::get_can_shift() const {
    return false;
}

void llama_memory_hybrid_kvq::clear(bool data) {
    llama_memory_hybrid::clear(data);
    if (mem_swa) {
        mem_swa->clear(data);
    }

    if (fitter) {
        for (llama_seq_id s = 0; s < (llama_seq_id) seqs.size(); ++s) {
=== server: context_shift / cache_reuse with kvq ===
1524:            if (params_base.n_cache_reuse) {
1525:                params_base.n_cache_reuse = 0;
1526:                SRV_WRN("%s\n", "cache_reuse is not supported by multimodal, it will be disabled");
1534:        if (!llama_memory_can_shift(llama_get_memory(ctx_tgt))) {
1540:            if (params_base.n_cache_reuse) {
1541:                params_base.n_cache_reuse = 0;
1542:                SRV_WRN("%s\n", "cache_reuse is not supported by this context, it will be disabled");
4188:                                const auto n_cache_reuse = slot.task->params.n_cache_reuse;
4190:                                const bool can_cache_reuse =
4191:                                    llama_memory_can_shift(llama_get_memory(ctx_tgt)) &&
4194:                                if (!can_cache_reuse && n_cache_reuse > 0) {
4195:                                    SLT_WRN(slot, "cache reuse is not supported - ignoring n_cache_reuse = %d\n", n_cache_reuse);
4199:                                if (can_cache_reuse && n_cache_reuse > 0) {
4210:                                    SLT_DBG(slot, "trying to reuse chunks with size > %d, n_past = %d\n", n_cache_reuse, n_past);
4222:                                        if (n_match >= (size_t) n_cache_reuse) {
=== n_parallel force ===
2458-        "flash attention, no context shift, no cache reuse; slot save / restore and the RAM prompt cache work (default: disabled)",
2459-        [](common_params & params) {
2460:            params.kvq.enabled = true;
2461-        }
2462-    ).set_env("LLAMA_ARG_KVQ").set_examples({LLAMA_EXAMPLE_SERVER}));
2463-    add_opt(common_arg(
2464-        {"--kvq-prefetch-n"}, "N",
2465-        string_format("two-tier KV cache: rows per (kv head, position) prefetched to the resident set (default: %d)", params.kvq.prefetch_n),
2466-        [](common_params & params, int value) {
2467-            if (value < 1) {
=== server startup guard ===

Stderr: (empty)
Exit Code: 0
Signal: (none)
```

</details>

### Assistant (visible reply) · 2026-12-04 09:17:01 +08:00

Short answer: **no, it isn't coding-only** — but the boundary isn't "task type," and on your second question the answer is a hard no, by construction. I read the actual source on that branch to be sure.

## Context shift / cache reuse: architecturally excluded, not untested

```cpp
bool llama_memory_hybrid_kvq::get_can_shift() const { return false; }
```

That single line cascades. At server startup, `server-context.cpp` checks `llama_memory_can_shift()` and does this:

> `cache_reuse is not supported by this context, it will be disabled`

Same for context shift. So in `llama-server` it degrades **gracefully** — warning, flag forced to 0, no crash. If you call the C API directly and ask for a middle-range `seq_rm`, you get `GGML_ABORT`, not an error code:

> `seq_rm of positions [p0, p1) is not supported by the two-tier KV cache (--kvq): it would remove the packed coarse region [0, n_coarse), only the end of the sequence after it can be removed.`

**Why it can't work:** every 8K chunk has its own fitted K/V transform tables, and chunks are addressed through a page table for zero-copy prefix sharing. Deleting a middle range would invalidate chunk boundaries and the fitted statistics that were computed from exactly those rows. There's no cheap repair — you'd have to refit everything downstream.

What *does* work, and it matters more than it sounds:

| Operation | Status | Mechanism |
|---|---|---|
| Truncate the **end** (rollback, retry, failed tool call) | ✅ works | `seq_rm(p0, -1)` |
| Whole-sequence copy / prefix sharing | ✅ works | page-table share, zero-copy |
| Slot save/restore, RAM prompt cache | ✅ works | |
| Middle-range delete (context shift, `--cache-reuse`) | ❌ `GGML_ABORT` | chunk fits are position-bound |
| Position renumbering (`seq_add`/`seq_div`, self-extend) | ❌ `GGML_ABORT` | |

So the real shape of the constraint is: **append-only context, one sequence at a time.** For an agent loop that's fine — each turn appends. For a sliding-window agent that edits history in place, or anything that relies on shifting the window when it hits the cap, this build is simply not an option. You re-prefill instead, which at 500K is minutes.

## The quality boundary is attention shape, not "coding"

The mechanism only degrades one thing: **distant, cold rows get scored at 2-bit K / 1-bit V.** Everything else is exact Q8 — the last ≤8K tokens (unfitted tail), 4096 LRU rows per (layer, KV head), and 4 pinned sinks. And a missed row isn't *dropped*, it still contributes a blurred sum; compare that to Quest/SparQ-style top-k pruning, which deletes the tail outright.

So the envelope is three properties, and coding happens to satisfy all three:

1. **Concentrated attention** — top-64 weights carry most of the mass (system prompt, current file, recent tool output).
2. **Query locality** — consecutive tokens hit the same rows, so the LRU actually hits and prefetch stays ~300 KiB/layer.
3. **Tolerance for blurred deep detail** — the agent needs "the right function is in scope," not "reproduce byte 412,000 exactly."

| Holds | Doesn't hold |
|---|---|
| Agentic tool loops, multi-turn coding | Multi-needle retrieval over a uniform corpus |
| Codebase Q&A with a stable system prompt | "Summarize this 400K book where every chapter counts equally" |
| Log/trace analysis focused on recent + a few hotspots | Exact-span citation (legal/medical review) |
| Long chat with a persistent persona/prefix | Any workload needing in-place history editing |

The sharp failure case: a query whose answer sits 300K back with no relation to the current hidden state. The N−2 lookahead predictor has nothing to rank it by, so that row never gets prefetched, and its logit comes from a 2-bit key. On a gist task that's invisible; on "copy the 16-digit hash from section 3" it flips the argmax.

## How strong is the stability evidence, honestly

Their strongest number isn't the benchmark, it's this: KL divergence goes **0.005 at 32K → 0.008 at 384K**, top-1 **98.2% → 97.9%**. Error stays flat as context grows 12×. That's the property you actually want for stability — no compounding — and it's the thing I'd trust most.

Their weakest number is Terminal-Bench: 44/88 vs 40/88. With n=88, the standard error on that difference is ~6.6 tasks, so a 4-task gap is indistinguishable from zero. That's evidence of *no detectable* degradation, not proof of none. Same for the 100-task private benchmark, which is reported qualitatively.

## Establishing your own boundary in an afternoon

Don't take my word or theirs — the boundary is cheap to measure for your specific workload:

1. Run 20–30 of **your** prompts at your target length, once with `--kvq` and once with `-ctk q8_0 -ctv q8_0` and a big enough card.
2. Measure top-1 agreement and KLD on next-token distributions (this is what they did, and it's the right metric — it isolates KV damage from weight damage).
3. Add one **exactness probe** per prompt: a question requiring verbatim recall from deep context. This is where you'll find the edge, and it's absent from their suite.
4. Watch the counters they print: `kvq: coarse rows`, `drops`, `failed`, and pool-full errors. `failed` or a stalled coarse region means the fitter is starving — that's your real quality cliff, and it's observable at runtime.

**Bottom line:** it's stable inside a describable envelope — one sequence, append-only, concentrated attention, blurred-deep-detail tolerance, 13 GiB of pinned host RAM. Within that envelope it's genuinely solid and the error doesn't grow with length. Outside it, the failures are of two different kinds, and it's worth keeping them separate: context shift and cache reuse are **structurally impossible** (not slow, not buggy — `can_shift` is false and the chunk fits can't be re-derived), while diffuse-attention retrieval is **unvalidated** rather than known-bad. Don't let the first one surprise you in production; the second one you can measure before committing.


---

## Turn 3 — User · 2026-12-04 15:07:58 +08:00

```text
can you look at this sessions chat history, trajectory, log, tasks,etc. basically everything including example source code (no need for github source code, we just need the repo Url and the commit hash you use; no need for binary, etc) ; zip them so i can have in local and it can be reviewed by independent party etc
```


---

## End of record

The session continues with the construction of this bundle. Those steps are excluded on purpose:
a record that contains its own export is self-referential and cannot be verified independently.
The evidence trail for the analysis above is complete as of this point.
