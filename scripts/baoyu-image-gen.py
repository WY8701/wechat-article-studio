#!/usr/bin/env python3
"""
baoyu-image-gen 兼容适配层：把 baoyu-* skill 的生成调用路由到 NooVa 平台。

实现 baoyu-image-gen 的最小 CLI 契约，供 baoyu-cover-image /
baoyu-article-illustrator / baoyu-infographic 调用：
  --prompt <文件或文本>   --image <ABSOLUTE_output>
  --ar <ratio>            --ref <file> ...
  --provider <name>       --model <name>
  --json                  --timeout <ms>

stdout 单行 JSON（与 codex-imagegen wrapper 同契约）：
  成功 {"status":"ok","path":...,"bytes":N,"elapsed_seconds":N,...}
  失败 {"status":"error","path":...,"bytes":0,"error":"...","error_kind":"..."}

固定规则（用户既定）：模型 GPT Image 2.5 sunburst、quality=high、
--no-wait 提交后单独轮询、报错即停不重试、实测耗时。
"""
import argparse
import json
import os
import sys
import time
import urllib.request
import subprocess

NOOVA = os.path.join(
    os.path.expanduser("~"), ".workbuddy-ai", "skills",
    "noova-generation", "scripts", "noova_media.py"
)
MODEL = "GPT Image 2.5 sunburst"

# baoyu 比例 -> NooVa aspect_ratio 取值（来自运行时契约）
AR_MAP = {
    "1:1": "1024x1024",
    "16:9": "1280x720",
    "9:16": "720x1280",
    "4:3": "1152x864",
    "3:4": "864x1152",
    "3:2": "1536x1024",
    "2:3": "1024x1536",
    "2.35:1": "1456x624",   # 21:9，最接近 2.35:1
    "21:9": "1456x624",
}


def emit(obj):
    print(json.dumps(obj, ensure_ascii=False))


def run(cmd, timeout_s=300):
    """调用 noova_media.py，返回 (returncode, stdout), 报错即抛不重试。"""
    p = subprocess.run(
        [sys.executable, NOOVA] + cmd,
        capture_output=True, text=True, timeout=timeout_s, encoding="utf-8", errors="replace"
    )
    return p.returncode, p.stdout.strip()


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--prompt", default="")
    ap.add_argument("--promptfiles", default="")
    ap.add_argument("--prompt-file", default="")
    ap.add_argument("--image", required=True)
    ap.add_argument("--ar", default="")
    ap.add_argument("--aspect", default="")
    ap.add_argument("--ref", action="append", default=[])
    ap.add_argument("--provider", default="")
    ap.add_argument("--model", default="")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--timeout", type=int, default=300000)
    args = ap.parse_args()

    out = os.path.abspath(args.image)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    t0 = time.time()

    # 提示词：优先 promptfiles 文件内容，其次 --prompt 文本或文件路径
    prompt = args.prompt
    pf = args.promptfiles or args.prompt_file
    if pf:
        p = os.path.abspath(pf)
        if not os.path.isfile(p):
            emit({"status": "error", "path": out, "bytes": 0,
                  "error": "prompt file not found: " + p, "error_kind": "prompt_file_missing"})
            return 1
        prompt = open(p, encoding="utf-8").read()
    elif os.path.isfile(args.prompt):
        prompt = open(os.path.abspath(args.prompt), encoding="utf-8").read()
    if not prompt.strip():
        emit({"status": "error", "path": out, "bytes": 0,
              "error": "empty prompt", "error_kind": "invalid_args"})
        return 1

    # 比例必须由调用方显式给出，脚本不自行决定
    ar = args.ar or args.aspect
    if ar not in AR_MAP:
        emit({"status": "error", "path": out, "bytes": 0,
              "error": "missing or unsupported --ar: %r (supported: %s)" % (ar, ",".join(AR_MAP)),
              "error_kind": "invalid_args"})
        return 1

    model = args.model or MODEL
    wait_s = max(60, int(args.timeout / 1000))

    # 1) 提交任务（--no-wait，显式超时，不依赖默认 90s）
    cmd = ["image", "--prompt", prompt, "--model", model,
           "--param", "aspect_ratio=" + AR_MAP[ar],
           "--param", "quality=high",
           "--timeout", str(wait_s), "--no-wait", "--json"]
    for r in args.ref:
        cmd += ["--ref-image", os.path.abspath(r)]
    rc, stdout = run(cmd, timeout_s=wait_s)
    if rc != 0:
        emit({"status": "error", "path": out, "bytes": 0,
              "error": "noova submit failed (rc=%s): %s" % (rc, stdout[:300]),
              "error_kind": "spawn_failed"})
        return 1
    try:
        task = json.loads(stdout)
        tid = task["task_id"]
    except Exception as e:
        emit({"status": "error", "path": out, "bytes": 0,
              "error": "cannot parse submit result: %s" % str(e)[:200],
              "error_kind": "spawn_failed"})
        return 1

    # 2) 单独轮询到终态（不重试；超时按 skill 语义报 timeout，任务仍在跑）
    try:
        rc2, stdout2 = run(["wait", "--id", tid, "--type", "image",
                            "--max-wait", str(wait_s), "--json"], timeout_s=wait_s + 30)
    except subprocess.TimeoutExpired:
        emit({"status": "error", "path": out, "bytes": 0,
              "error": "wait timeout, task still running: " + tid, "error_kind": "timeout"})
        return 1
    if rc2 != 0:
        emit({"status": "error", "path": out, "bytes": 0,
              "error": "noova wait failed (rc=%s): %s" % (rc2, stdout2[:300]),
              "error_kind": "spawn_failed"})
        return 1
    try:
        res = json.loads(stdout2)
    except Exception as e:
        emit({"status": "error", "path": out, "bytes": 0,
              "error": "cannot parse wait result: %s" % str(e)[:200], "error_kind": "spawn_failed"})
        return 1
    if res.get("status") != "succeeded":
        emit({"status": "error", "path": out, "bytes": 0,
              "error": "task status=%s id=%s" % (res.get("status"), tid),
              "error_kind": "no_image_gen_tool_use"})
        return 1
    url = (res.get("results") or [{}])[0].get("url") or res.get("imageUrl")
    if not url:
        emit({"status": "error", "path": out, "bytes": 0,
              "error": "no result url in task " + tid, "error_kind": "output_missing"})
        return 1

    # 3) 下载到 baoyu 期望的输出路径
    try:
        with urllib.request.urlopen(url, timeout=120) as r, open(out, "wb") as f:
            data = r.read()
            f.write(data)
    except Exception as e:
        emit({"status": "error", "path": out, "bytes": 0,
              "error": "download failed: %s" % str(e)[:200], "error_kind": "output_missing"})
        return 1

    emit({"status": "ok", "path": out, "bytes": len(data),
          "elapsed_seconds": round(time.time() - t0, 1),
          "model": model, "aspect": ar, "task_id": tid, "backend": "noova"})
    return 0


if __name__ == "__main__":
    sys.exit(main())
