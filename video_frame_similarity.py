#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频帧相似度分析工具
功能：比较视频第一帧与其他所有帧的像素相似度，输出相似度最高的帧
"""

import cv2
import numpy as np
import os
from pathlib import Path
from typing import List, Tuple, Optional
import heapq
import argparse
import csv


class VideoFrameSimilarity:
    """视频帧相似度分析类"""

    def __init__(self, input_folder: str = "input", output_folder: str = "output", top_n: int = 10, start_height: Optional[int] = None):
        """
        初始化

        Args:
            input_folder: 输入视频文件夹路径
            output_folder: 输出图像文件夹路径
            top_n: 输出相似度最高的帧数量，默认10
            start_height: 开始统计的高度（Y坐标），从此高度到视频底部进行相似度计算。None表示使用整个帧。
        """
        self.input_folder = Path(input_folder)
        self.output_folder = Path(output_folder)
        self.top_n = top_n
        self.start_height = start_height

        # 确保输出文件夹存在
        self.output_folder.mkdir(exist_ok=True)

    def calculate_pixel_similarity(self, frame1: np.ndarray, frame2: np.ndarray, start_height: Optional[int] = None) -> float:
        """
        计算两个帧之间的像素相似度

        Args:
            frame1: 参考帧（第一帧）
            frame2: 待比较帧
            start_height: 开始统计的高度（Y坐标）。如果指定，只比较从此高度到底部的像素。

        Returns:
            相似度（0-1之间的浮点数）
        """
        # 确保两个帧的尺寸相同
        if frame1.shape != frame2.shape:
            frame2 = cv2.resize(frame2, (frame1.shape[1], frame1.shape[0]))

        # 如果指定了起始高度，只比较该高度以下的区域
        if start_height is not None and start_height > 0:
            # 确保起始高度不超过帧的实际高度
            height = frame1.shape[0]
            if start_height >= height:
                start_height = 0

            # 裁剪帧，只保留从 start_height 到底部的区域
            frame1_region = frame1[start_height:, :, :]
            frame2_region = frame2[start_height:, :, :]
        else:
            frame1_region = frame1
            frame2_region = frame2

        # 计算相同像素的数量
        same_pixels = np.sum(frame1_region == frame2_region)

        # 计算总像素数（考虑RGB三个通道）
        total_pixels = frame1_region.size

        # 计算相似度
        similarity = same_pixels / total_pixels

        return similarity

    def find_video_files(self) -> List[Path]:
        """
        查找输入文件夹中的所有mp4视频文件

        Returns:
            视频文件路径列表
        """
        video_files = list(self.input_folder.glob("*.mp4"))
        video_files.extend(self.input_folder.glob("*.MP4"))
        return video_files

    def process_video(self, video_path: Path) -> None:
        """
        处理单个视频文件

        Args:
            video_path: 视频文件路径
        """
        print(f"\n正在处理视频: {video_path.name}")

        # 打开视频文件
        cap = cv2.VideoCapture(str(video_path))

        if not cap.isOpened():
            print(f"错误: 无法打开视频文件 {video_path}")
            return

        # 获取视频信息
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        print(f"视频信息: 总帧数={total_frames}, 帧率={fps:.2f} fps")

        # 读取第一帧作为参考帧
        ret, first_frame = cap.read()
        if not ret:
            print("错误: 无法读取第一帧")
            cap.release()
            return

        print(f"参考帧尺寸: {first_frame.shape[1]}x{first_frame.shape[0]}")

        # 显示分析区域信息
        if self.start_height is not None and self.start_height > 0:
            actual_start = min(self.start_height, first_frame.shape[0])
            print(f"分析区域: 高度 {actual_start} 到 {first_frame.shape[0]} (底部)")
            print(f"分析区域高度: {first_frame.shape[0] - actual_start} 像素")
        else:
            print(f"分析区域: 完整帧")

        # 使用最小堆存储相似度最高的帧
        # 堆中存储: (similarity, frame_number, frame_image)
        top_frames = []

        frame_number = 0
        processed_count = 0

        # 重新定位到视频开始
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

        # 遍历所有帧
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # 计算当前帧与第一帧的相似度
            similarity = self.calculate_pixel_similarity(first_frame, frame, self.start_height)

            # 使用最小堆维护top_n个最高相似度的帧
            if len(top_frames) < self.top_n:
                heapq.heappush(top_frames, (similarity, frame_number, frame.copy()))
            elif similarity > top_frames[0][0]:
                heapq.heapreplace(top_frames, (similarity, frame_number, frame.copy()))

            processed_count += 1

            # 显示进度
            if processed_count % 100 == 0:
                print(f"已处理: {processed_count}/{total_frames} 帧 ({processed_count/total_frames*100:.1f}%)")

            frame_number += 1

        cap.release()

        print(f"处理完成: 共处理 {processed_count} 帧")

        # 按相似度从高到低排序
        top_frames.sort(reverse=True)

        # 保存相似度最高的帧
        print(f"\n保存相似度最高的 {len(top_frames)} 帧:")
        video_name = video_path.stem

        # 准备CSV数据
        csv_data = []

        for idx, (similarity, frame_num, frame_img) in enumerate(top_frames, 1):
            # 生成输出文件名: {视频名}_frame_{帧号}_similarity_{相似度}.png
            output_filename = f"{video_name}_frame_{frame_num:06d}_similarity_{similarity:.6f}.png"
            output_path = self.output_folder / output_filename

            # 保存图像
            cv2.imwrite(str(output_path), frame_img)
            print(f"  #{idx}: 帧 {frame_num}, 相似度 {similarity:.6f} -> {output_filename}")

            # 添加到CSV数据
            csv_data.append({
                '帧号': frame_num,
                '相似度': f"{similarity:.6f}"
            })

        # 保存结果到CSV文件
        csv_filename = f"{video_name}_results.csv"
        csv_path = self.output_folder / csv_filename

        with open(csv_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
            fieldnames = ['帧号', '相似度']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            writer.writerows(csv_data)

        print(f"\n结果数据已保存到: {csv_filename}")

    def run(self, input_file: Optional[str] = None) -> None:
        """
        运行视频帧相似度分析

        Args:
            input_file: 可选的输入视频文件名或路径。如果不指定，则处理 input 文件夹中的所有视频。
        """
        print("=" * 60)
        print("视频帧相似度分析工具")
        print("=" * 60)

        # 确定要处理的视频文件
        if input_file:
            # 用户指定了文件名
            input_path = Path(input_file)

            # 如果只提供了文件名（不包含路径），在 input 文件夹中查找
            if not input_path.exists():
                input_path = self.input_folder / input_file

            # 检查文件是否存在
            if not input_path.exists():
                print(f"错误: 找不到视频文件 '{input_file}'")
                print(f"已检查路径: {input_path.absolute()}")
                return

            if not input_path.is_file():
                print(f"错误: '{input_file}' 不是一个文件")
                return

            video_files = [input_path]
            print(f"\n指定处理视频文件: {input_path.name}")
        else:
            # 查找所有视频文件
            video_files = self.find_video_files()

            if not video_files:
                print(f"错误: 在 {self.input_folder} 文件夹中未找到 mp4 视频文件")
                return

            print(f"\n找到 {len(video_files)} 个视频文件:")
            for vf in video_files:
                print(f"  - {vf.name}")

        # 处理每个视频文件
        for video_file in video_files:
            self.process_video(video_file)

        print("\n" + "=" * 60)
        print("所有视频处理完成！")
        print(f"输出文件保存在: {self.output_folder.absolute()}")
        print("=" * 60)


def main():
    """主函数"""
    # 创建命令行参数解析器
    parser = argparse.ArgumentParser(
        description="视频帧相似度分析工具 - 比较视频第一帧与其他帧的像素相似度",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 处理 input 文件夹中的所有视频
  python video_frame_similarity.py

  # 指定处理某个视频文件（在 input 文件夹中）
  python video_frame_similarity.py -i video.mp4

  # 指定完整路径
  python video_frame_similarity.py -i C:/path/to/video.mp4

  # 自定义输出文件夹和帧数
  python video_frame_similarity.py -i video.mp4 -o results -n 20

  # 只分析从高度500到底部的区域
  python video_frame_similarity.py -i video.mp4 -y 500

  # 组合使用多个参数
  python video_frame_similarity.py -i video.mp4 -y 500 -n 15 -o results
        """
    )

    parser.add_argument(
        "-i", "--input",
        type=str,
        default=None,
        help="指定输入视频文件名（可以是文件名或完整路径）。如果不指定，将处理 input 文件夹中的所有 mp4 视频。"
    )

    parser.add_argument(
        "-o", "--output",
        type=str,
        default="output",
        help="输出文件夹路径（默认: output）"
    )

    parser.add_argument(
        "-n", "--top-n",
        type=int,
        default=10,
        help="输出相似度最高的帧数量（默认: 10）"
    )

    parser.add_argument(
        "--input-folder",
        type=str,
        default="input",
        help="输入视频文件夹路径（默认: input）"
    )

    parser.add_argument(
        "-y", "--height",
        type=int,
        default=None,
        help="指定分析的起始高度（Y坐标），只统计从此高度到视频底部的像素相似度。默认为 None（分析整个帧）。"
    )

    # 解析命令行参数
    args = parser.parse_args()

    # 创建分析器实例
    analyzer = VideoFrameSimilarity(
        input_folder=args.input_folder,
        output_folder=args.output,
        top_n=args.top_n,
        start_height=args.height
    )

    # 运行分析
    analyzer.run(input_file=args.input)


if __name__ == "__main__":
    main()
