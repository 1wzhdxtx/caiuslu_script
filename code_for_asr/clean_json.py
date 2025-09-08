import json

input_file = "/data/workspace/wxasr/pyln_vad.txt"
output_file = "clean_pyln_vad.txt"

all_texts = []

buffer = ""
braces = 0  # 记录花括号深度

with open(input_file, "r", encoding="utf-8") as f:
    content = f.read()

for ch in content:
    if ch == "{":
        braces += 1
    if braces > 0:
        buffer += ch
    if ch == "}":
        braces -= 1
        if braces == 0:
            # 一个完整的 JSON 块
            try:
                data = json.loads(buffer)
                if "res" in data and "sentences" in data["res"]:
                    for sentence_block in data["res"]["sentences"]:
                        if "text" in sentence_block:
                            all_texts.append(sentence_block["text"])
            except Exception:
                pass
            buffer = ""  # 清空，准备下一段

# 拼接
merged_text = "\n".join(all_texts)

with open(output_file, "w", encoding="utf-8") as f:
    f.write(merged_text)

print(f"合并完成，共提取 {len(all_texts)} 段文本，保存到 {output_file}")