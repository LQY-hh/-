#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
打包模块
实现一键导出独立exe桌宠功能
"""

import os
import tempfile
import shutil
import subprocess
import sys

class Packager:
    def __init__(self):
        """初始化打包器"""
        pass
    
    def package_exe(self, image_path, output_dir):
        """
        打包为exe文件
        
        Args:
            image_path: 精灵图片路径
            output_dir: 输出目录
            
        Returns:
            打包后的exe路径
        """
        try:
            # 确保输出目录存在
            os.makedirs(output_dir, exist_ok=True)
            
            # 创建打包脚本
            package_script = os.path.join(output_dir, "pet_standalone.py")
            self._create_package_script(package_script, image_path)
            
            # 构建命令
            exe_path = os.path.join(output_dir, "洛克王国桌宠.exe")
            cmd = [
                sys.executable,
                '-m', 'PyInstaller',
                '--onefile',
                '--windowed',
                '--name', '洛克王国桌宠',
                '--distpath', output_dir,
                package_script
            ]
            
            # 执行命令
            try:
                subprocess.run(cmd, check=True)
            except Exception as e:
                print(f"打包命令执行失败: {e}")
                print(f"尝试的命令: {' '.join(cmd)}")
                raise
            
            # 清理临时文件
            os.remove(package_script)
            
            return exe_path
            
        except Exception as e:
            print(f"打包时出错: {e}")
            raise
    
    def _create_package_script(self, script_path, image_path):
        """
        创建打包脚本
        """
        # 读取图片并转换为base64
        import base64
        with open(image_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')
        
        script_content = f'''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
洛克王国精灵桌宠独立版
"""

import sys
import base64
from PyQt5.QtWidgets import QApplication
from PyQt5.QtWidgets import QWidget, QMenu
from PyQt5.QtGui import QPixmap, QPainter
from PyQt5.QtCore import Qt, QTimer, QPoint, QByteArray

# 精灵图片数据（base64编码）
IMAGE_DATA = """{image_data}"""

class PetEngine(QWidget):
    def __init__(self):
        super().__init__()
        
        # 加载精灵图片
        image_bytes = QByteArray.fromBase64(IMAGE_DATA.encode('utf-8'))
        self.pixmap = QPixmap()
        self.pixmap.loadFromData(image_bytes)
        
        # 窗口设置
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        
        # 设置透明背景
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, False)
        
        # 窗口大小
        self.resize(self.pixmap.width(), self.pixmap.height())
        
        # 拖拽相关
        self.dragging = False
        self.drag_start_pos = QPoint()
        
        # 微动效相关
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.animation_frame = 0
        self.animation_speed = 50
        self.timer.start(self.animation_speed)
        
        # 显示窗口
        self.show()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        
        # 添加微动效偏移
        offset_x = int(5 * abs(self.animation_frame % 20 - 10) / 10)
        offset_y = int(3 * abs(self.animation_frame % 15 - 7.5) / 7.5)
        
        painter.drawPixmap(offset_x, offset_y, self.pixmap)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_start_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
        elif event.button() == Qt.RightButton:
            self.show_context_menu(event.globalPos())
    
    def mouseMoveEvent(self, event):
        if self.dragging:
            new_pos = event.globalPos() - self.drag_start_pos
            self.move(new_pos)
            event.accept()
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = False
            event.accept()
    
    def show_context_menu(self, pos):
        menu = QMenu(self)
        hide_action = menu.addAction("隐藏")
        reset_action = menu.addAction("重置位置")
        close_action = menu.addAction("关闭")
        
        hide_action.triggered.connect(self.hide)
        reset_action.triggered.connect(self.reset_position)
        close_action.triggered.connect(self.close)
        
        menu.exec_(pos)
    
    def reset_position(self):
        screen = self.screen()
        screen_geometry = screen.geometry()
        x = screen_geometry.width() - self.width() - 10
        y = screen_geometry.height() - self.height() - 10
        self.move(x, y)
    
    def update_animation(self):
        self.animation_frame += 1
        self.update()
    
    def closeEvent(self, event):
        self.timer.stop()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    pet = PetEngine()
    sys.exit(app.exec_())'''
        
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(script_content)

if __name__ == "__main__":
    # 测试代码
    packager = Packager()
    # 这里需要替换为实际的精灵图片路径和输出目录
    # test_image = "path/to/sprite.png"
    # output_dir = "path/to/output"
    # result = packager.package_exe(test_image, output_dir)
    # print(f"打包完成，结果保存在: {result}")