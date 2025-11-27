#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
连续帧过滤工具
功能：从 CSV 结果文件中过滤连续帧，只保留每组连续帧中相似度最高的一帧
"""

import csv
import argparse
from pathlib import Path
from typing import List, Tuple


class FrameFilter:
    """帧过滤器类"""

    def __init__(self, csv_file: str):
        """
        初始化

        Args:
            csv_file: CSV 文件路径
        """
        self.csv_file = Path(csv_file)
        self.frames = []  # 存储 (帧号, 相似度) 元组列表

    def read_csv(self) -> None:
        """读取 CSV 文件"""
        if not self.csv_file.exists():
            print(f"错误: 找不到文件 '{self.csv_file}'")
            return

        with open(self.csv_file, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)

            # 跳过表头（第一行）
            next(reader, None)

            # 读取数据行
            for row in reader:
                if len(row) >= 2:
                    try:
                        frame_num = int(row[0])
                        similarity = float(row[1])
                        self.frames.append((frame_num, similarity))
                    except ValueError:
                        # 跳过无法解析的行
                        continue

        print(f"读取到 {len(self.frames)} 个帧")

    def filter_consecutive_frames(self) -> List[int]:
        """
        过滤连续帧，只保留每组连续帧中相似度最高的一帧

        Returns:
            保留的帧号列表
        """
        if not self.frames:
            return []

        # 按帧号排序
        sorted_frames = sorted(self.frames, key=lambda x: x[0])

        kept_frames = []
        current_group = [sorted_frames[0]]  # 当前连续帧组

        for i in range(1, len(sorted_frames)):
            current_frame_num, current_similarity = sorted_frames[i]
            prev_frame_num, prev_similarity = sorted_frames[i - 1]

            # 判断是否连续（帧号相差1）
            if current_frame_num == prev_frame_num + 1:
                # 是连续帧，加入当前组
                current_group.append(sorted_frames[i])
            else:
                # 不连续，处理上一个组
                best_frame = max(current_group, key=lambda x: x[1])
                kept_frames.append(best_frame[0])

                # 开始新的组
                current_group = [sorted_frames[i]]

        # 处理最后一个组
        if current_group:
            best_frame = max(current_group, key=lambda x: x[1])
            kept_frames.append(best_frame[0])

        return kept_frames

    def run(self) -> None:
        """运行过滤流程"""
        print("=" * 60)
        print("连续帧过滤工具")
        print("=" * 60)
        print(f"\n处理文件: {self.csv_file}")

        # 读取 CSV 文件
        self.read_csv()

        if not self.frames:
            print("错误: 没有读取到有效数据")
            return

        # 过滤连续帧
        kept_frames = self.filter_consecutive_frames()

        # 输出结果
        print(f"\n原始帧数: {len(self.frames)}")
        print(f"过滤后帧数: {len(kept_frames)}")
        print(f"已移除: {len(self.frames) - len(kept_frames)} 个连续帧")

        print("\n" + "=" * 60)
        print("保留的帧号:")
        print("=" * 60)

        # 打印保留的帧号（用空格分隔）
        print(" ".join(map(str, kept_frames)))

        print("\n" + "=" * 60)
        print("处理完成！")
        print("=" * 60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="连续帧过滤工具 - 从 CSV 文件中过滤连续帧，只保留相似度最高的帧",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 处理 CSV 文件
  python keep_highest_frame.py results.csv

  # 使用完整路径
  python keep_highest_frame.py output/video1_results.csv
        """
    )

    parser.add_argument(
        "csv_file",
        type=str,
        help="CSV 结果文件路径"
    )

    args = parser.parse_args()

    # 创建过滤器并运行
    filter_tool = FrameFilter(args.csv_file)
    filter_tool.run()


if __name__ == "__main__":
    main()
