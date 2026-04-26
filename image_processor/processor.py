#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片AI预处理核心模块
实现洛克王国精灵专属抠图功能
"""

import os
import sys
import tempfile
from PIL import Image, ImageFilter, ImageEnhance
import numpy as np

class ImageProcessor:
    def __init__(self):
        """初始化图片处理器"""
        # 洛克王国精灵专属参数
        self.rock_kingdom_params = {
            'target_size': (250, 250),  # 标准精灵尺寸
            'border_crop': 20,  # 裁剪边框大小
            'blur_radius': 1,  # 边缘模糊半径
            'contrast_factor': 1.2,  # 对比度增强
            'brightness_factor': 1.1,  # 亮度增强
            'bg_threshold': 200  # 背景阈值
        }
    
    def process_image(self, image_path, output_path=None, bg_threshold=None):
        """
        处理图片：导入→裁剪→标准化→保存
        
        Args:
            image_path: 输入图片路径
            output_path: 输出图片路径，默认与输入同目录
            bg_threshold: 背景阈值，默认为200，值越大保留越多背景
            
        Returns:
            处理后的图片路径
        """
        try:
            # 检查文件是否存在
            if not os.path.exists(image_path):
                raise FileNotFoundError(f"图片文件不存在: {image_path}")
            
            # 检查文件大小
            if os.path.getsize(image_path) == 0:
                raise ValueError("图片文件为空")
            
            # 1. 读取图片
            img = Image.open(image_path)
            print(f"原始图片尺寸: {img.size}, 模式: {img.mode}")
            
            # 2. 预处理：裁剪冗余UI
            img = self._crop_ui_elements(img)
            print(f"裁剪后图片尺寸: {img.size}")
            
            # 3. 智能背景移除（优化版）
            threshold = bg_threshold if bg_threshold is not None else self.rock_kingdom_params['bg_threshold']
            img = self._smart_remove_background(img, threshold)
            print(f"移除背景后图片模式: {img.mode}")
            
            # 4. 标准化处理
            img = self._normalize_image(img)
            print(f"标准化后图片尺寸: {img.size}")
            
            # 5. 保存结果
            if output_path is None:
                # 创建临时文件保存处理结果
                temp_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                output_path = temp_file.name
                temp_file.close()
            
            # 确保输出目录存在
            output_dir = os.path.dirname(output_path)
            if not os.path.exists(output_dir):
                os.makedirs(output_dir, exist_ok=True)
            
            img.save(output_path, format='PNG')
            print(f"处理完成，结果保存在: {output_path}")
            return output_path
            
        except FileNotFoundError as e:
            print(f"文件错误: {e}")
            raise
        except ValueError as e:
            print(f"值错误: {e}")
            raise
        except Exception as e:
            print(f"处理图片时出错: {e}")
            raise
    
    def _crop_ui_elements(self, img):
        """
        裁剪游戏UI元素（血条、名字等）
        
        Args:
            img: PIL Image对象
            
        Returns:
            裁剪后的图片
        """
        width, height = img.size
        
        # 裁剪顶部和底部的UI元素
        # 假设血条和名字在顶部，底部可能有其他UI
        crop_top = int(height * 0.1)  # 裁剪顶部10%
        crop_bottom = int(height * 0.9)  # 保留底部90%
        
        # 裁剪左右边框
        crop_left = self.rock_kingdom_params['border_crop']
        crop_right = width - self.rock_kingdom_params['border_crop']
        
        img = img.crop((crop_left, crop_top, crop_right, crop_bottom))
        return img
    
    def _smart_remove_background(self, img, threshold=200):
        """
        智能背景移除算法
        
        Args:
            img: PIL Image对象
            threshold: 背景阈值，值越大保留越多背景
            
        Returns:
            透明背景图片
        """
        # 转换为RGBA
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        
        # 获取像素数据
        data = img.getdata()
        width, height = img.size
        new_data = []
        
        # 计算图像的平均颜色，用于判断背景色
        r_total = 0
        g_total = 0
        b_total = 0
        pixel_count = 0
        
        # 采样边缘像素来判断背景色
        edge_pixels = []
        # 顶部边缘
        for x in range(width):
            edge_pixels.append(data[x])
        # 底部边缘
        for x in range(width):
            edge_pixels.append(data[(height-1)*width + x])
        # 左侧边缘
        for y in range(height):
            edge_pixels.append(data[y*width])
        # 右侧边缘
        for y in range(height):
            edge_pixels.append(data[y*width + width-1])
        
        # 计算边缘像素的平均颜色
        for pixel in edge_pixels:
            if len(pixel) >= 3:
                r_total += pixel[0]
                g_total += pixel[1]
                b_total += pixel[2]
                pixel_count += 1
        
        if pixel_count > 0:
            bg_r = r_total // pixel_count
            bg_g = g_total // pixel_count
            bg_b = b_total // pixel_count
        else:
            bg_r, bg_g, bg_b = 255, 255, 255
        
        # 智能背景移除：考虑颜色差异和亮度
        for item in data:
            r, g, b, a = item if len(item) == 4 else (item[0], item[1], item[2], 255)
            
            # 计算与背景色的差异
            color_diff = abs(r - bg_r) + abs(g - bg_g) + abs(b - bg_b)
            
            # 计算亮度
            brightness = (r * 0.299 + g * 0.587 + b * 0.114)
            
            # 综合判断：如果颜色接近背景且亮度高，则设为透明
            if color_diff < 80 and brightness > threshold - 20:
                new_data.append((255, 255, 255, 0))
            else:
                # 保留原图像素
                new_data.append(item)
        
        # 更新图片数据
        img.putdata(new_data)
        
        # 优化边缘，使用更精细的模糊处理
        img = img.filter(ImageFilter.GaussianBlur(0.2))
        
        # 增强边缘清晰度
        img = img.filter(ImageFilter.SHARPEN)
        
        # 二次边缘优化：使用边缘检测算法
        img = self._optimize_edges(img)
        
        return img
    
    def _optimize_edges(self, img):
        """
        优化边缘，提升半透明和渐变边缘的处理效果
        
        Args:
            img: PIL Image对象
            
        Returns:
            优化边缘后的图片
        """
        # 获取像素数据
        data = img.getdata()
        width, height = img.size
        new_data = []
        
        # 边缘优化：对透明度进行平滑处理
        for i, item in enumerate(data):
            r, g, b, a = item
            
            # 只处理半透明像素
            if 0 < a < 255:
                # 计算周围像素的平均透明度
                neighbors = []
                x = i % width
                y = i // width
                
                # 检查周围8个像素
                for dx in [-1, 0, 1]:
                    for dy in [-1, 0, 1]:
                        if dx == 0 and dy == 0:
                            continue
                        nx = x + dx
                        ny = y + dy
                        if 0 <= nx < width and 0 <= ny < height:
                            n_idx = ny * width + nx
                            nr, ng, nb, na = data[n_idx]
                            neighbors.append(na)
                
                # 计算平均透明度
                if neighbors:
                    avg_alpha = sum(neighbors) / len(neighbors)
                    # 平滑透明度
                    new_alpha = int((a + avg_alpha) / 2)
                    new_data.append((r, g, b, new_alpha))
                else:
                    new_data.append(item)
            else:
                new_data.append(item)
        
        # 更新图片数据
        img.putdata(new_data)
        
        # 再次轻微模糊，确保边缘平滑
        img = img.filter(ImageFilter.GaussianBlur(0.1))
        
        return img
    
    def _normalize_image(self, img):
        """
        标准化图片：调整尺寸、增强对比度、优化边缘
        
        Args:
            img: PIL Image对象
            
        Returns:
            标准化后的图片
        """
        # 调整尺寸，使用高质量的LANCZOS重采样
        img = img.resize(self.rock_kingdom_params['target_size'], Image.Resampling.LANCZOS)
        
        # 增强对比度和亮度
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(self.rock_kingdom_params['contrast_factor'])
        
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(self.rock_kingdom_params['brightness_factor'])
        
        # 优化边缘：先轻微模糊，再锐化，保留细节的同时减少锯齿
        img = img.filter(ImageFilter.GaussianBlur(0.3))
        img = img.filter(ImageFilter.SHARPEN)
        
        # 再次微调对比度，确保边缘清晰
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(1.1)
        
        return img

if __name__ == "__main__":
    # 测试代码
    processor = ImageProcessor()
    # 这里可以添加测试图片路径进行测试
    # test_image = "path/to/test_image.jpg"
    # result = processor.process_image(test_image)
    # print(f"处理完成，结果保存在: {result}")