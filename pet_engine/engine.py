#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
轻量化桌面宠物基础引擎
实现悬浮、拖拽、微动效等功能
"""

from PyQt5.QtWidgets import QWidget, QMenu
from PyQt5.QtGui import QPixmap, QPainter, QCursor
from PyQt5.QtCore import Qt, QTimer, QPoint
import sys

class PetEngine(QWidget):
    def __init__(self, image_path):
        """
        初始化桌宠引擎
        
        Args:
            image_path: 精灵图片路径
        """
        super().__init__()
        
        try:
            # 加载精灵图片
            self.pixmap = QPixmap(image_path)
            
            # 检查图片是否加载成功
            if self.pixmap.isNull():
                raise ValueError("图片加载失败")
            
            # 窗口设置
            self.setWindowFlags(
                Qt.FramelessWindowHint |  # 无边框
                Qt.WindowStaysOnTopHint |  # 置顶
                Qt.Tool |  # 工具窗口
                Qt.X11BypassWindowManagerHint  # 绕过窗口管理器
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
            self.animation_speed = 50  # 动画速度（毫秒）
            self.timer.start(self.animation_speed)
            
            # 透明度相关
            self.opacity = 1.0  # 默认不透明
            self.setWindowOpacity(self.opacity)
            
            # 点击次数，用于触发不同的交互
            self.click_count = 0
            
            # 显示窗口
            self.show()
            
            # 初始位置：屏幕右下角
            self.reset_position()
        except Exception as e:
            print(f"桌宠初始化失败: {e}")
            raise
    
    def paintEvent(self, event):
        """
        绘制精灵
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        
        # 添加微动效偏移
        offset_x = int(5 * abs(self.animation_frame % 20 - 10) / 10)
        offset_y = int(3 * abs(self.animation_frame % 15 - 7.5) / 7.5)
        
        painter.drawPixmap(offset_x, offset_y, self.pixmap)
    
    def mousePressEvent(self, event):
        """
        鼠标按下事件，开始拖拽或处理点击交互
        """
        if event.button() == Qt.LeftButton:
            # 检查是否是点击还是拖拽
            self.dragging = True
            self.drag_start_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
        elif event.button() == Qt.RightButton:
            self.show_context_menu(event.globalPos())
        elif event.button() == Qt.LeftButton and not self.dragging:
            # 处理点击交互
            self.handle_click()
            event.accept()
    
    def handle_click(self):
        """
        处理点击交互
        """
        self.click_count += 1
        
        # 根据点击次数触发不同的交互效果
        if self.click_count % 3 == 0:
            # 每3次点击切换透明度
            self.toggle_opacity()
        elif self.click_count % 2 == 0:
            # 每2次点击随机移动位置
            self.random_move()
        else:
            # 普通点击，播放动画效果
            self.play_click_animation()
    
    def mouseMoveEvent(self, event):
        """
        鼠标移动事件，处理拖拽
        """
        if self.dragging:
            new_pos = event.globalPos() - self.drag_start_pos
            self.move(new_pos)
            event.accept()
    
    def mouseReleaseEvent(self, event):
        """
        鼠标释放事件，结束拖拽
        """
        if event.button() == Qt.LeftButton:
            self.dragging = False
            event.accept()
    
    def show_context_menu(self, pos):
        """
        显示右键菜单
        """
        menu = QMenu(self)
        
        # 添加菜单项
        hide_action = menu.addAction("隐藏")
        reset_action = menu.addAction("重置位置")
        close_action = menu.addAction("关闭")
        
        # 添加透明度调节选项
        opacity_menu = menu.addMenu("透明度")
        opacity_100 = opacity_menu.addAction("100%")
        opacity_80 = opacity_menu.addAction("80%")
        opacity_60 = opacity_menu.addAction("60%")
        opacity_40 = opacity_menu.addAction("40%")
        
        # 连接信号
        hide_action.triggered.connect(self.hide)
        reset_action.triggered.connect(self.reset_position)
        close_action.triggered.connect(self.close)
        
        # 透明度调节信号
        opacity_100.triggered.connect(lambda: self.set_opacity(1.0))
        opacity_80.triggered.connect(lambda: self.set_opacity(0.8))
        opacity_60.triggered.connect(lambda: self.set_opacity(0.6))
        opacity_40.triggered.connect(lambda: self.set_opacity(0.4))
        
        # 显示菜单
        menu.exec(pos)
    
    def set_opacity(self, opacity):
        """
        设置透明度
        
        Args:
            opacity: 透明度值，范围0.0-1.0
        """
        self.opacity = opacity
        self.setWindowOpacity(self.opacity)
    
    def toggle_opacity(self):
        """
        切换透明度
        """
        if self.opacity == 1.0:
            self.set_opacity(0.7)
        else:
            self.set_opacity(1.0)
    
    def random_move(self):
        """
        随机移动位置
        """
        import random
        screen = self.screen()
        screen_geometry = screen.geometry()
        
        max_x = screen_geometry.width() - self.width()
        max_y = screen_geometry.height() - self.height()
        
        x = random.randint(0, max_x)
        y = random.randint(0, max_y)
        
        self.move(x, y)
    
    def play_click_animation(self):
        """
        播放点击动画效果
        """
        # 这里可以添加更复杂的动画效果
        # 简单实现：短暂放大再恢复
        original_size = self.size()
        new_size = original_size * 1.1
        
        # 放大
        self.resize(new_size)
        
        # 延迟恢复
        def restore_size():
            self.resize(original_size)
        
        QTimer.singleShot(200, restore_size)
    
    def reset_position(self):
        """
        重置精灵位置到屏幕右下角
        """
        screen = self.screen()
        screen_geometry = screen.geometry()
        x = screen_geometry.width() - self.width() - 10
        y = screen_geometry.height() - self.height() - 10
        self.move(x, y)
    
    def update_animation(self):
        """
        更新动画帧
        """
        self.animation_frame += 1
        self.update()
    
    def closeEvent(self, event):
        """
        关闭事件，停止定时器
        """
        self.timer.stop()
        event.accept()

if __name__ == "__main__":
    # 测试代码
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    # 这里需要替换为实际的精灵图片路径
    # pet = PetEngine("path/to/sprite.png")
    # sys.exit(app.exec_())