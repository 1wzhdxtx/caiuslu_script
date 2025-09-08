import sys
from pathlib import Path

def parse_textgrid(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    tiers = {}
    current_tier = None
    xmin, xmax = None, None

    for line in lines:
        line = line.strip()

        if line.startswith("name ="):
            current_tier = line.split("=")[1].strip().strip('"')
            tiers[current_tier] = []

        elif line.startswith("xmin ="):
            xmin = float(line.split("=")[1].strip())

        elif line.startswith("xmax ="):
            xmax = float(line.split("=")[1].strip())

        elif line.startswith("text ="):
            text = line.split("=", 1)[1].strip().strip('"')
            if text and current_tier and xmin is not None and xmax is not None:
                tiers[current_tier].append((xmin, xmax))
            xmin, xmax = None, None  # reset 防止串行

    return tiers


def export_audacity_labels(tiers, output_file):
    # 给每个说话人编号
    speaker_map = {spk: f"user_{i+1}" for i, spk in enumerate(tiers.keys())}

    all_intervals = []
    for spk, intervals in tiers.items():
        for xmin, xmax in intervals:
            all_intervals.append((xmin, xmax, speaker_map[spk]))

    # 按时间排序
    all_intervals.sort(key=lambda x: x[0])

    with open(output_file, "w", encoding="utf-8") as f:
        for xmin, xmax, label in all_intervals:
            f.write(f"{xmin:.3f}\t{xmax:.3f}\t{label}\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python textgrid_to_audacity_users.py input.TextGrid")
        sys.exit(1)

    input_file = Path(sys.argv[1])
    output_file = input_file.with_name(input_file.stem + "_users_labels.txt")

    tiers = parse_textgrid(input_file)
    export_audacity_labels(tiers, output_file)

    print("转换完成 ")
    for i, spk in enumerate(tiers.keys(), 1):
        print(f"{spk} -> user_{i}")
    print(f"输出文件: {output_file}")