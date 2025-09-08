import os
import glob
import math
from funasr import AutoModel
import soundfile as sf

# 配置
INPUT_DIR = "/data/workspace/wxasr/test_wav"  # 待切分的 wav 所在目录
OUTPUT_SUBDIR = "/data/workspace/wxasr/segments"  # 输出音频存放位置
VAD_MODEL_PATH = "/data/workspace/wxasr/VAD_model/damo/speech_fsmn_vad_zh-cn-16k-common-pytorch"
VAD_MODEL_REV = "v2.0.4"
MAX_SEG_MS = 60000  
MIN_SEG_MS = 30000  

# 加载 VAD 模型
model = AutoModel(model=VAD_MODEL_PATH, vad_model_revision=VAD_MODEL_REV, disable_update=True)


def run_vad(filepath):
    res = model.generate(input=filepath, batch_size_s=300)
    base = os.path.splitext(os.path.basename(filepath))[0]
    intervals = []
    for item in res:
        if "value" in item:
            vals = item["value"]
            if isinstance(vals, list) and len(vals) > 0 and isinstance(vals[0], list):
                intervals = [(int(s), int(e)) for s, e in vals]
            break
    intervals.sort()
    merged = []
    for s, e in intervals:
        if not merged:
            merged.append([s, e])
        else:
            if s <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
    return [(int(s), int(e)) for s, e in merged]


def split_by_boundaries(span_start, span_end, inner_boundaries):
    b = [span_start] + sorted([p for p in inner_boundaries if span_start < p < span_end]) + [span_end]
    out = []
    cur_s_idx = 0
    n = len(b)
    while cur_s_idx < n - 1:
        cur_end_idx = cur_s_idx + 1
        while cur_end_idx < n and (b[cur_end_idx] - b[cur_s_idx]) <= MAX_SEG_MS:
            cur_end_idx += 1
        chosen_end_idx = cur_end_idx - 1
        if chosen_end_idx <= cur_s_idx:
            s = b[cur_s_idx]
            e = min(span_end, s + MAX_SEG_MS)
            out.append((int(s), int(e)))
            new_s = e
            if new_s >= span_end:
                break
            b = [new_s] + sorted([p for p in inner_boundaries if new_s < p < span_end]) + [span_end]
            n = len(b)
            cur_s_idx = 0
            continue
        else:
            s = b[cur_s_idx]
            e = b[chosen_end_idx]
            out.append((int(s), int(e)))
            cur_s_idx = chosen_end_idx
    return out


def make_output_paths(orig_path, idx):
    base = os.path.splitext(os.path.basename(orig_path))[0]
    dirpath = os.path.join(os.path.dirname(orig_path), OUTPUT_SUBDIR)
    os.makedirs(dirpath, exist_ok=True)
    out_name = f"{base}_seg{idx:03d}.wav"
    return os.path.join(dirpath, out_name)


def enforce_min_length(segments, min_len=MIN_SEG_MS):
    """合并过短的段，保证至少 min_len 毫秒"""
    if not segments:
        return []
    result = []
    cur_s, cur_e = segments[0]
    for s, e in segments[1:]:
        if cur_e - cur_s < min_len:
            # 不够长，继续合并
            cur_e = e
        else:
            result.append((cur_s, cur_e))
            cur_s, cur_e = s, e
    result.append((cur_s, cur_e))
    return result


def process_file(filepath):
    print(f"Processing {filepath} ...")
    intervals = run_vad(filepath)
    if not intervals:
        print(" VAD 没有检测到语音，跳过。")
        return

    # 读取音频
    audio, sr = sf.read(filepath)
    if audio.ndim > 1:
        audio = audio[:, 0]

    # 收集端点
    outputs = []
    curr_span_start = None
    curr_span_end = None
    all_endpoints = set()
    for s, e in intervals:
        all_endpoints.add(s)
        all_endpoints.add(e)

    i = 0
    while i < len(intervals):
        s, e = intervals[i]
        if curr_span_start is None:
            curr_span_start = s
            curr_span_end = e
        else:
            if e - curr_span_start <= MAX_SEG_MS:
                curr_span_end = e
            else:
                inner_bounds = sorted([p for p in all_endpoints if curr_span_start < p < curr_span_end])
                pieces = split_by_boundaries(curr_span_start, curr_span_end, inner_bounds)
                outputs.extend(pieces)
                curr_span_start = s
                curr_span_end = e
        i += 1

    if curr_span_start is not None:
        inner_bounds = sorted([p for p in all_endpoints if curr_span_start < p < curr_span_end])
        pieces = split_by_boundaries(curr_span_start, curr_span_end, inner_bounds)
        outputs.extend(pieces)

    # 再保险：拆掉超长
    final_outputs = []
    for s, e in outputs:
        dur = e - s
        if dur <= MAX_SEG_MS:
            final_outputs.append((s, e))
        else:
            cur = s
            while cur < e:
                nxt = min(e, cur + MAX_SEG_MS)
                final_outputs.append((cur, nxt))
                cur = nxt

    # 过滤并合并过短片段
    final_outputs = enforce_min_length(final_outputs, MIN_SEG_MS)

    # 写出文件
    for idx, (s_ms, e_ms) in enumerate(final_outputs, start=1):
        s_sample = int(round(s_ms * sr / 1000.0))
        e_sample = int(round(e_ms * sr / 1000.0))
        s_sample = max(0, s_sample)
        e_sample = min(len(audio), e_sample)
        if e_sample <= s_sample:
            continue
        segment = audio[s_sample:e_sample]
        out_path = make_output_paths(filepath, idx)
        sf.write(out_path, segment, sr)
        print(f" Saved segment {idx}: {s_ms} ms - {e_ms} ms -> {out_path}")


def main():
    pattern = os.path.join(INPUT_DIR, "*.wav")
    files = glob.glob(pattern)
    print(f"Found {len(files)} wav files in {INPUT_DIR}")
    for f in files:
        process_file(f)


if __name__ == "__main__":
    main()
