#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频切割工具
功能：根据指定的帧号序列切割视频
"""

import cv2
import argparse
from pathlib import Path
from typing import List


class VideoCutter:
    """视频切割器类"""

    def __init__(self, input_video: str, frame_numbers: List[int], output_folder: str = "output_video"):
        """
        初始化

        Args:
            input_video: 输入视频文件路径
            frame_numbers: 帧号序列（用于切割点）
            output_folder: 输出文件夹路径
        """
        self.input_video = Path(input_video)
        self.frame_numbers = sorted(frame_numbers)  # 确保帧号按顺序排列
        self.output_folder = Path(output_folder)

        # 确保输出文件夹存在
        self.output_folder.mkdir(exist_ok=True)

    def cut_video(self) -> None:
        """切割视频"""
        if not self.input_video.exists():
            print(f"错误: 找不到视频文件 '{self.input_video}'")
            return

        if len(self.frame_numbers) < 2:
            print("错误: 至少需要 2 个帧号来切割视频")
            return

        # 打开视频文件
        cap = cv2.VideoCapture(str(self.input_video))

        if not cap.isOpened():
            print(f"错误: 无法打开视频文件 '{self.input_video}'")
            return

        # 获取视频信息
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))

        print(f"视频信息:")
        print(f"  分辨率: {width}x{height}")
        print(f"  帧率: {fps:.2f} fps")
        print(f"  总帧数: {total_frames}")
        print(f"\n切割点: {' -> '.join(map(str, self.frame_numbers))}")

        video_name = self.input_video.stem

        # 切割视频段
        segment_count = len(self.frame_numbers) - 1
        print(f"\n将生成 {segment_count} 个视频段:\n")

        for i in range(segment_count):
            start_frame = self.frame_numbers[i]
            end_frame = self.frame_numbers[i + 1]

            print(f"正在处理视频段 {i + 1}/{segment_count}: 帧 {start_frame} - {end_frame}")

            # 定位到起始帧
            cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

            # 创建输出视频文件
            output_filename = f"{video_name}_part{i + 1}_{start_frame}-{end_frame}.mp4"
            output_path = self.output_folder / output_filename

            # 创建视频写入器
            # 使用 mp4v 编码器以确保兼容性
            out = cv2.VideoWriter(
                str(output_path),
                cv2.VideoWriter_fourcc(*'mp4v'),
                fps,
                (width, height)
            )

            # 写入帧
            current_frame = start_frame
            frames_written = 0

            while current_frame < end_frame:
                ret, frame = cap.read()
                if not ret:
                    break

                out.write(frame)
                frames_written += 1
                current_frame += 1

            out.release()

            duration = frames_written / fps
            print(f"  [OK] 已保存: {output_filename}")
            print(f"       帧数: {frames_written}, 时长: {duration:.2f}秒\n")

        cap.release()

    def run(self) -> None:
        """运行切割流程"""
        print("=" * 60)
        print("视频切割工具")
        print("=" * 60)
        print(f"\n输入视频: {self.input_video}")

        # 切割视频
        self.cut_video()

        print("=" * 60)
        print("处理完成！")
        print(f"输出文件保存在: {self.output_folder.absolute()}")
        print("=" * 60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="视频切割工具 - 根据指定的帧号序列切割视频",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 切割视频（帧号用空格分隔）
  python video_cutter.py -i input/video.mp4 -f 0 100 300 600

  # 指定输出文件夹
  python video_cutter.py -i video.mp4 -f 0 100 300 -o my_output

说明:
  帧号序列定义了视频的切割点。相邻的两个帧号之间会生成一个视频段。
  例如: -f 0 100 300 600 会生成3个视频:
    - video_part1_0-100.mp4 (第0帧到第100帧)
    - video_part2_100-300.mp4 (第100帧到第300帧)
    - video_part3_300-600.mp4 (第300帧到第600帧)
        """
    )

    parser.add_argument(
        "-i", "--input",
        type=str,
        required=True,
        help="输入视频文件路径"
    )

    parser.add_argument(
        "-f", "--frames",
        type=int,
        nargs='+',
        required=True,
        help="帧号序列（用空格分隔），至少需要2个帧号"
    )

    parser.add_argument(
        "-o", "--output",
        type=str,
        default="output_video",
        help="输出文件夹路径（默认: output_video）"
    )

    args = parser.parse_args()

    # 创建切割器并运行
    cutter = VideoCutter(
        input_video=args.input,
        frame_numbers=args.frames,
        output_folder=args.output
    )
    cutter.run()


if __name__ == "__main__":
    main()
