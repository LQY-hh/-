#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可视化GUI操作界面
实现傻瓜式操作流程
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QFileDialog, QMessageBox, QProgressBar, QScrollArea, QMenuBar, QAction, QSlider
)
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt, QThread, pyqtSignal
import sys
import os
import logging
from image_processor.processor import ImageProcessor
from pet_engine.engine import PetEngine

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    filename="app.log",
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

class ProcessThread(QThread):
    """图片处理线程"""
    progress = pyqtSignal(int)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)
    
    def __init__(self, image_path, bg_threshold):
        super().__init__()
        self.image_path = image_path
        self.bg_threshold = bg_threshold
    
    def run(self):
        try:
            processor = ImageProcessor()
            
            # 模拟进度
            self.progress.emit(20)
            
            # 处理图片
            result_path = processor.process_image(self.image_path, bg_threshold=self.bg_threshold)
            
            self.progress.emit(100)
            self.finished.emit(result_path)
        except Exception as e:
            self.error.emit(str(e))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("洛克王国精灵桌宠工具")
        self.setGeometry(100, 100, 800, 600)
        self.setMinimumSize(800, 600)
        self.setMaximumSize(800, 600)
        
        # 初始化变量
        self.input_image_path = None
        self.processed_image_path = None
        self.pet_instance = None
        self.is_dark_mode = False
        self.bg_threshold = 200  # 默认背景阈值
        self.original_pixmap = None  # 存储原始图片的pixmap
        self.processed_pixmap = None  # 存储处理后图片的pixmap
        self.zoom_factors = {"original": 1.0, "processed": 1.0}  # 存储缩放因子
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 设置初始样式
        self.set_light_mode()
        
        # 创建主布局
        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # 创建操作按钮区域
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)
        
        # 导入图片按钮
        self.import_btn = QPushButton("选择/导入图片")
        self.import_btn.clicked.connect(self.import_image)
        self.import_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #4CAF50; color: white; border: none;")
        self.import_btn.setFixedHeight(40)
        button_layout.addWidget(self.import_btn)
        
        # 生成抠图按钮
        self.generate_btn = QPushButton("生成抠图效果")
        self.generate_btn.clicked.connect(self.process_image)
        self.generate_btn.setEnabled(False)
        self.generate_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #2196F3; color: white; border: none;")
        self.generate_btn.setFixedHeight(40)
        button_layout.addWidget(self.generate_btn)
        
        # 应用为桌宠按钮
        self.apply_btn = QPushButton("应用为桌宠")
        self.apply_btn.clicked.connect(self.preview_pet)
        self.apply_btn.setEnabled(False)
        self.apply_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #FF9800; color: white; border: none;")
        self.apply_btn.setFixedHeight(40)
        button_layout.addWidget(self.apply_btn)
        
        # 保存透明图按钮
        self.save_btn = QPushButton("保存透明图")
        self.save_btn.clicked.connect(self.save_result)
        self.save_btn.setEnabled(False)
        self.save_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #9C27B0; color: white; border: none;")
        self.save_btn.setFixedHeight(40)
        button_layout.addWidget(self.save_btn)
        
        main_layout.addLayout(button_layout)
        
        # 抠图强度调整
        threshold_layout = QHBoxLayout()
        threshold_label = QLabel("抠图强度:")
        threshold_layout.addWidget(threshold_label)
        
        self.threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self.threshold_slider.setMinimum(150)
        self.threshold_slider.setMaximum(255)
        self.threshold_slider.setValue(self.bg_threshold)
        self.threshold_slider.setFixedWidth(300)
        self.threshold_slider.valueChanged.connect(self.update_threshold)
        threshold_layout.addWidget(self.threshold_slider)
        
        self.threshold_value_label = QLabel(f"{self.bg_threshold}")
        threshold_layout.addWidget(self.threshold_value_label)
        
        main_layout.addLayout(threshold_layout)
        
        # 创建预览区域 - 使用GridLayout确保严格对齐
        preview_layout = QGridLayout()
        preview_layout.setSpacing(20)
        
        # 原始图片预览
        original_title = QLabel("原始图片")
        original_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(original_title, 0, 0)
        
        # 处理后图片预览标题
        processed_title = QLabel("处理后图片")
        processed_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(processed_title, 0, 1)
        
        # 原始图片说明文字
        original_desc = QLabel("可对原图进行缩放、裁剪、框选操作")
        original_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(original_desc, 1, 0)
        
        # 处理后图片说明文字
        processed_desc = QLabel("调整抠图强度，预览透明背景效果")
        processed_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(processed_desc, 1, 1)
        
        # 原始图片控制按钮
        control_layout = QHBoxLayout()
        control_layout.setSpacing(10)
        
        # 缩放控件
        self.zoom_in_btn = QPushButton("+")
        self.zoom_in_btn.setFixedSize(40, 30)
        self.zoom_in_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        self.zoom_in_btn.clicked.connect(lambda: self.zoom_image(self.original_label, 1.2))
        self.zoom_in_btn.setEnabled(False)
        control_layout.addWidget(self.zoom_in_btn)
        
        self.zoom_out_btn = QPushButton("-")
        self.zoom_out_btn.setFixedSize(40, 30)
        self.zoom_out_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        self.zoom_out_btn.clicked.connect(lambda: self.zoom_image(self.original_label, 0.8))
        self.zoom_out_btn.setEnabled(False)
        control_layout.addWidget(self.zoom_out_btn)
        
        # 裁剪控件
        self.crop_btn = QPushButton("裁剪")
        self.crop_btn.setFixedSize(60, 30)
        self.crop_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        self.crop_btn.clicked.connect(self.start_crop)
        self.crop_btn.setEnabled(False)
        control_layout.addWidget(self.crop_btn)
        
        self.auto_crop_btn = QPushButton("智能框选")
        self.auto_crop_btn.setFixedSize(80, 30)
        self.auto_crop_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        self.auto_crop_btn.clicked.connect(self.auto_crop)
        self.auto_crop_btn.setEnabled(False)
        control_layout.addWidget(self.auto_crop_btn)
        
        preview_layout.addLayout(control_layout, 2, 0)
        
        # 处理后图片控制按钮
        processed_control_layout = QVBoxLayout()
        
        # 缩放控件
        processed_zoom_layout = QHBoxLayout()
        processed_zoom_layout.setSpacing(10)
        processed_zoom_in_btn = QPushButton("+")
        processed_zoom_in_btn.setFixedSize(40, 30)
        processed_zoom_in_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        processed_zoom_in_btn.clicked.connect(lambda: self.zoom_image(self.processed_label, 1.2))
        processed_zoom_layout.addWidget(processed_zoom_in_btn)
        
        processed_zoom_out_btn = QPushButton("-")
        processed_zoom_out_btn.setFixedSize(40, 30)
        processed_zoom_out_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        processed_zoom_out_btn.clicked.connect(lambda: self.zoom_image(self.processed_label, 0.8))
        processed_zoom_layout.addWidget(processed_zoom_out_btn)
        processed_control_layout.addLayout(processed_zoom_layout)
        
        # 背景颜色切换
        bg_layout = QHBoxLayout()
        bg_layout.setSpacing(10)
        bg_label = QLabel("背景:")
        bg_layout.addWidget(bg_label)
        
        white_bg_btn = QPushButton("白色")
        white_bg_btn.setFixedSize(60, 30)
        white_bg_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        white_bg_btn.clicked.connect(lambda: self.change_preview_background(self.processed_label, "#ffffff"))
        bg_layout.addWidget(white_bg_btn)
        
        black_bg_btn = QPushButton("黑色")
        black_bg_btn.setFixedSize(60, 30)
        black_bg_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        black_bg_btn.clicked.connect(lambda: self.change_preview_background(self.processed_label, "#000000"))
        bg_layout.addWidget(black_bg_btn)
        
        grid_bg_btn = QPushButton("棋盘格")
        grid_bg_btn.setFixedSize(60, 30)
        grid_bg_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        grid_bg_btn.clicked.connect(lambda: self.change_preview_background(self.processed_label, "grid"))
        bg_layout.addWidget(grid_bg_btn)
        processed_control_layout.addLayout(bg_layout)
        
        # 抠图后微调功能
        refine_layout = QHBoxLayout()
        refine_layout.setSpacing(10)
        refine_label = QLabel("微调:")
        refine_layout.addWidget(refine_label)
        
        self.erase_btn = QPushButton("擦除背景")
        self.erase_btn.setFixedSize(80, 30)
        self.erase_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        self.erase_btn.clicked.connect(lambda: self.start_refine_mode("erase"))
        self.erase_btn.setEnabled(False)
        refine_layout.addWidget(self.erase_btn)
        processed_control_layout.addLayout(refine_layout)
        
        preview_layout.addLayout(processed_control_layout, 2, 1)
        
        # 原始图片预览框
        original_scroll = QScrollArea()
        original_scroll.setFixedSize(350, 350)
        original_scroll.setWidgetResizable(True)
        original_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        original_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        self.original_label = QLabel()
        self.original_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.original_label.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.original_label.customContextMenuRequested.connect(self.show_original_context_menu)
        # 添加背景网格
        self.original_label.setStyleSheet("background-color: #f0f0f0;")
        # 设置最小大小，确保能够显示图片
        self.original_label.setMinimumSize(350, 350)
        original_scroll.setWidget(self.original_label)
        preview_layout.addWidget(original_scroll, 3, 0)
        
        # 处理后图片预览框
        processed_scroll = QScrollArea()
        processed_scroll.setFixedSize(350, 350)
        processed_scroll.setWidgetResizable(True)
        processed_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        processed_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        self.processed_label = QLabel()
        self.processed_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # 添加背景网格
        self.processed_label.setStyleSheet("background-color: #f0f0f0;")
        # 设置最小大小，确保能够显示图片
        self.processed_label.setMinimumSize(350, 350)
        processed_scroll.setWidget(self.processed_label)
        preview_layout.addWidget(processed_scroll, 3, 1)
        
        main_layout.addLayout(preview_layout)
        
        # 裁剪相关变量
        self.crop_mode = False
        self.crop_start = None
        self.crop_end = None
        self.cropped_image = None
        
        # 微调相关变量
        self.refine_mode = False
        self.refine_mode_type = None  # 'erase' or 'restore'
        self.refine_start = None
        self.refine_end = None
        
        # 创建进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)
        
        # 创建底部状态栏
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("就绪")
        
        # 设置中央部件
        self.setCentralWidget(central_widget)
    
    def import_image(self):
        """导入图片"""
        try:
            # 打开文件对话框
            file_dialog = QFileDialog()
            file_path, _ = file_dialog.getOpenFileName(
                self, "选择图片", "", "Image Files (*.jpg *.jpeg *.png)"
            )
            
            if file_path:
                logging.info(f"开始导入图片: {file_path}")
                # 检查文件是否存在且不为空
                if not os.path.exists(file_path):
                    logging.error("文件不存在")
                    QMessageBox.critical(self, "错误", "文件不存在，请选择有效的图片文件")
                    return
                
                if os.path.getsize(file_path) == 0:
                    logging.error("文件为空")
                    QMessageBox.critical(self, "错误", "文件为空，请选择有效的图片文件")
                    return
                
                self.input_image_path = file_path
                
                try:
                    # 显示原始图片
                    pixmap = QPixmap(file_path)
                    if pixmap.isNull():
                        logging.error("图片加载失败")
                        QMessageBox.critical(self, "错误", "导入失败，请选择有效的图片文件（支持JPG/PNG/WEBP）")
                        return
                    
                    # 保存原始pixmap
                    self.original_pixmap = pixmap
                    # 重置缩放因子
                    self.zoom_factors["original"] = 1.0
                    # 根据预览区域大小自动缩放图片，保持宽高比
                    preview_width = 350  # 预览区域宽度
                    preview_height = 350  # 预览区域高度
                    scaled_pixmap = pixmap.scaled(preview_width, preview_height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    self.original_label.setPixmap(scaled_pixmap)
                    logging.info("图片显示成功")
                    
                    # 显示导入成功提示（改为状态栏提示，避免弹窗打断）
                    self.status_bar.showMessage("图片导入成功！请点击\"生成抠图效果\"按钮处理图片")
                    
                    # 启用相关按钮
                    self.generate_btn.setEnabled(True)
                    self.zoom_in_btn.setEnabled(True)
                    self.zoom_out_btn.setEnabled(True)
                    self.crop_btn.setEnabled(True)
                    self.auto_crop_btn.setEnabled(True)
                except Exception as e:
                    logging.error(f"导入图片时出错: {e}")
                    QMessageBox.critical(self, "错误", "导入失败，请选择有效的图片文件（支持JPG/PNG/WEBP）")
        except Exception as e:
            logging.error(f"导入图片时出错: {e}")
            QMessageBox.critical(self, "错误", "导入失败，请选择有效的图片文件（支持JPG/PNG/WEBP）")
    
    def process_image(self):
        """处理图片"""
        if not self.input_image_path:
            return
        
        logging.info(f"开始处理图片: {self.input_image_path}")
        logging.info(f"抠图强度: {self.bg_threshold}")
        
        # 显示进度条
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # 更新状态栏
        self.status_bar.showMessage("处理中...")
        
        # 禁用按钮并添加状态反馈
        self.import_btn.setEnabled(False)
        self.import_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #cccccc; color: white; border: none;")
        
        self.generate_btn.setEnabled(False)
        self.generate_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #cccccc; color: white; border: none;")
        
        self.apply_btn.setEnabled(False)
        self.apply_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #cccccc; color: white; border: none;")
        
        self.save_btn.setEnabled(False)
        self.save_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #cccccc; color: white; border: none;")
        
        self.erase_btn.setEnabled(False)
        self.erase_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #cccccc; color: #333; border: 1px solid #ddd;")
        
        # 创建处理线程
        self.thread = ProcessThread(self.input_image_path, self.bg_threshold)
        self.thread.progress.connect(self.update_progress)
        self.thread.finished.connect(self.on_process_finished)
        self.thread.error.connect(self.on_process_error)
        self.thread.start()
    
    def update_threshold(self, value):
        """更新抠图强度阈值"""
        self.bg_threshold = value
        self.threshold_value_label.setText(f"{value}")
        # 更新状态栏消息
        self.status_bar.showMessage(f"调整抠图强度至: {value}")
        # 移除自动重新处理图片的逻辑，仅更新参数
        # 用户需要手动点击"生成抠图效果"按钮来应用新的强度值
    
    def update_progress(self, value):
        """更新进度条"""
        self.progress_bar.setValue(value)
    
    def on_process_finished(self, result_path):
        """处理完成"""
        self.processed_image_path = result_path
        logging.info(f"处理完成，结果保存在: {result_path}")
        
        # 显示处理后图片
        pixmap = QPixmap(result_path)
        if pixmap.isNull():
            logging.error("处理后图片加载失败")
            QMessageBox.critical(self, "错误", "处理后图片加载失败")
            return
        
        # 保存原始处理后pixmap
        self.processed_pixmap = pixmap
        # 重置缩放因子
        self.zoom_factors["processed"] = 1.0
        # 根据预览区域大小自动缩放图片，保持宽高比
        preview_width = 350  # 预览区域宽度
        preview_height = 350  # 预览区域高度
        scaled_pixmap = pixmap.scaled(preview_width, preview_height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        # 显示处理后图片
        self.processed_label.setPixmap(scaled_pixmap)
        logging.info("处理后图片显示成功")
        
        # 启用按钮并恢复样式
        self.import_btn.setEnabled(True)
        self.import_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #4CAF50; color: white; border: none;")
        
        self.generate_btn.setEnabled(True)
        self.generate_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #2196F3; color: white; border: none;")
        
        self.apply_btn.setEnabled(True)
        self.apply_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #FF9800; color: white; border: none;")
        
        self.save_btn.setEnabled(True)
        self.save_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #9C27B0; color: white; border: none;")
        
        self.erase_btn.setEnabled(True)
        self.erase_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #e0e0e0; color: #333; border: 1px solid #ddd;")
        
        # 隐藏进度条
        self.progress_bar.setVisible(False)
        
        # 更新状态栏
        self.status_bar.showMessage("处理完成")
        
        # 显示成功提示，提供更多选项
        msg_box = QMessageBox()
        msg_box.setWindowTitle("成功")
        msg_box.setText("抠图完成！预览效果如下，可继续调整参数")
        
        # 使用标准按钮
        msg_box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
        
        # 为标准按钮设置文本
        ok_button = msg_box.button(QMessageBox.Ok)
        if ok_button:
            ok_button.setText("确定")
        
        cancel_button = msg_box.button(QMessageBox.Cancel)
        if cancel_button:
            cancel_button.setText("重新调整")
        
        # 添加保存按钮
        save_button = QPushButton("保存结果")
        msg_box.addButton(save_button, QMessageBox.ButtonRole.ActionRole)
        
        # 连接按钮信号
        save_button.clicked.connect(self.save_result)
        
        msg_box.exec()
    
    def on_process_error(self, error_msg):
        """处理错误"""
        logging.error(f"处理图片时出错: {error_msg}")
        # 隐藏进度条
        self.progress_bar.setVisible(False)
        
        # 启用按钮并恢复样式
        self.import_btn.setEnabled(True)
        self.import_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #4CAF50; color: white; border: none;")
        
        self.generate_btn.setEnabled(True)
        self.generate_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #2196F3; color: white; border: none;")
        
        self.apply_btn.setEnabled(False)
        self.apply_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #cccccc; color: white; border: none;")
        
        self.save_btn.setEnabled(False)
        self.save_btn.setStyleSheet("padding: 12px 24px; border-radius: 8px; font-size: 14px; background-color: #cccccc; color: white; border: none;")
        
        self.erase_btn.setEnabled(False)
        self.erase_btn.setStyleSheet("padding: 5px; border-radius: 4px; font-size: 14px; background-color: #cccccc; color: #333; border: 1px solid #ddd;")
        
        # 更新状态栏
        self.status_bar.showMessage("错误")
        
        # 显示错误提示
        QMessageBox.critical(self, "错误", f"处理失败: {error_msg}\n请尝试更换图片或重启工具")
    
    def preview_pet(self):
        """预览桌宠"""
        if not self.processed_image_path:
            QMessageBox.warning(self, "警告", "请先生成抠图效果！")
            return
        
        # 关闭之前的桌宠实例
        if self.pet_instance:
            self.pet_instance.close()
        
        # 创建新的桌宠实例
        try:
            self.pet_instance = PetEngine(self.processed_image_path)
        except Exception as e:
            QMessageBox.critical(self, "错误", "启动桌宠失败，请尝试更换图片或重启工具")
            print(f"启动桌宠时出错: {e}")
    

    
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 主题菜单
        theme_menu = menubar.addMenu("主题")
        
        # 浅色模式
        light_action = QAction("浅色模式", self)
        light_action.triggered.connect(self.set_light_mode)
        theme_menu.addAction(light_action)
        
        # 深色模式
        dark_action = QAction("深色模式", self)
        dark_action.triggered.connect(self.set_dark_mode)
        theme_menu.addAction(dark_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        # 使用指南
        guide_action = QAction("使用指南", self)
        guide_action.triggered.connect(self.show_guide)
        help_menu.addAction(guide_action)
        
        # 常见问题
        faq_action = QAction("常见问题", self)
        faq_action.triggered.connect(self.show_faq)
        help_menu.addAction(faq_action)
        
        # 关于
        about_action = QAction("关于", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def set_light_mode(self):
        """设置浅色模式"""
        self.is_dark_mode = False
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QLabel {
                color: #333333;
                font-size: 14px;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 8px;
                padding: 10px 20px;
                font-size: 14px;
                border: none;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
            QScrollArea {
                background-color: white;
                border: 1px solid #dddddd;
                border-radius: 8px;
            }
            QProgressBar {
                border-radius: 5px;
                background-color: #e0e0e0;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 5px;
            }
        """)
    
    def set_dark_mode(self):
        """设置深色模式"""
        self.is_dark_mode = True
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2d2d2d;
            }
            QLabel {
                color: #e0e0e0;
                font-size: 14px;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 8px;
                padding: 10px 20px;
                font-size: 14px;
                border: none;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #555555;
            }
            QScrollArea {
                background-color: #3d3d3d;
                border: 1px solid #555555;
                border-radius: 8px;
            }
            QProgressBar {
                border-radius: 5px;
                background-color: #444444;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 5px;
            }
        """)

    def zoom_image(self, label, factor):
        """缩放图片"""
        if label == self.original_label and self.original_pixmap:
            # 基于原始图片缩放
            self.zoom_factors["original"] *= factor
            new_width = int(self.original_pixmap.width() * self.zoom_factors["original"])
            new_height = int(self.original_pixmap.height() * self.zoom_factors["original"])
            scaled_pixmap = self.original_pixmap.scaled(new_width, new_height, Qt.AspectRatioMode.KeepAspectRatio)
            label.setPixmap(scaled_pixmap)
        elif label == self.processed_label and self.processed_pixmap:
            # 基于原始处理后图片缩放
            self.zoom_factors["processed"] *= factor
            new_width = int(self.processed_pixmap.width() * self.zoom_factors["processed"])
            new_height = int(self.processed_pixmap.height() * self.zoom_factors["processed"])
            scaled_pixmap = self.processed_pixmap.scaled(new_width, new_height, Qt.AspectRatioMode.KeepAspectRatio)
            label.setPixmap(scaled_pixmap)
    
    def show_original_context_menu(self, pos):
        """显示原始图片右键菜单"""
        menu = QMenu(self)
        
        # 添加菜单项
        view_original_action = menu.addAction("查看原图")
        reimport_action = menu.addAction("重新导入")
        clear_action = menu.addAction("清空图片")
        
        # 连接信号
        view_original_action.triggered.connect(self.view_original_image)
        reimport_action.triggered.connect(self.import_image)
        clear_action.triggered.connect(self.clear_original_image)
        
        # 显示菜单
        menu.exec(self.original_label.mapToGlobal(pos))
    
    def view_original_image(self):
        """查看原图"""
        if self.input_image_path:
            try:
                from PIL import Image
                img = Image.open(self.input_image_path)
                img.show()
            except Exception as e:
                QMessageBox.critical(self, "错误", "无法打开原图")
                print(f"查看原图时出错: {e}")
    
    def clear_original_image(self):
        """清空图片"""
        self.input_image_path = None
        self.processed_image_path = None
        self.original_label.clear()
        self.processed_label.clear()
        self.generate_btn.setEnabled(False)
        self.apply_btn.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.zoom_in_btn.setEnabled(False)
        self.zoom_out_btn.setEnabled(False)
        self.crop_btn.setEnabled(False)
        self.auto_crop_btn.setEnabled(False)
        self.cropped_image = None
    
    def save_result(self):
        """保存抠图结果"""
        if not self.processed_image_path:
            return
        
        # 打开文件保存对话框
        file_dialog = QFileDialog()
        file_path, _ = file_dialog.getSaveFileName(
            self, "保存抠图结果", "", "PNG Files (*.png)"
        )
        
        if file_path:
            try:
                import shutil
                shutil.copy2(self.processed_image_path, file_path)
                QMessageBox.information(self, "成功", f"抠图结果已保存到: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "错误", "保存失败，请尝试重新保存")
                print(f"保存图片时出错: {e}")
    
    def change_preview_background(self, label, background):
        """更改预览框背景"""
        if background == "grid":
            label.setStyleSheet("background-color: #f0f0f0;")
        else:
            label.setStyleSheet(f"background-color: {background};")
    
    def start_crop(self):
        """开始裁剪模式"""
        if not self.input_image_path:
            QMessageBox.warning(self, "提示", "请先导入图片")
            return
        
        self.crop_mode = True
        self.status_bar.showMessage("裁剪模式：请在图片上拖动选择区域")
        # 为原始图片标签添加鼠标事件处理
        self.original_label.mousePressEvent = self.on_label_mouse_press
        self.original_label.mouseMoveEvent = self.on_label_mouse_move
        self.original_label.mouseReleaseEvent = self.on_label_mouse_release
    
    def on_label_mouse_press(self, event):
        """图片标签上的鼠标按下事件"""
        if self.crop_mode and event.button() == Qt.LeftButton:
            # 计算相对于图片的坐标
            self.crop_start = event.pos()
    
    def on_label_mouse_move(self, event):
        """图片标签上的鼠标移动事件"""
        if self.crop_mode and self.crop_start:
            self.crop_end = event.pos()
            # 这里可以添加实时绘制裁剪框的代码
    
    def on_label_mouse_release(self, event):
        """图片标签上的鼠标释放事件"""
        if self.crop_mode and self.crop_start and event.button() == Qt.LeftButton:
            self.crop_end = event.pos()
            self.perform_crop()
            self.crop_mode = False
            self.crop_start = None
            self.crop_end = None
            self.status_bar.showMessage("就绪")
            # 恢复默认的鼠标事件处理
            del self.original_label.mousePressEvent
            del self.original_label.mouseMoveEvent
            del self.original_label.mouseReleaseEvent
    
    def start_refine_mode(self, mode):
        """开始微调模式"""
        if not self.processed_image_path:
            QMessageBox.warning(self, "提示", "请先生成抠图效果")
            return
        
        self.refine_mode = True
        self.refine_mode_type = mode
        # 只处理擦除模式，因为已经移除了恢复主体功能
        self.status_bar.showMessage("擦除模式：请在图片上拖动擦除残留背景")
        
        # 为处理后图片标签添加鼠标事件处理
        self.processed_label.mousePressEvent = self.on_processed_label_mouse_press
        self.processed_label.mouseMoveEvent = self.on_processed_label_mouse_move
        self.processed_label.mouseReleaseEvent = self.on_processed_label_mouse_release
    
    def on_processed_label_mouse_press(self, event):
        """处理后图片标签上的鼠标按下事件"""
        if self.refine_mode and event.button() == Qt.LeftButton:
            # 计算相对于图片的坐标
            self.refine_start = event.pos()
    
    def on_processed_label_mouse_move(self, event):
        """处理后图片标签上的鼠标移动事件"""
        if self.refine_mode and self.refine_start:
            self.refine_end = event.pos()
            # 这里可以添加实时绘制操作区域的代码
    
    def on_processed_label_mouse_release(self, event):
        """处理后图片标签上的鼠标释放事件"""
        if self.refine_mode and self.refine_start and event.button() == Qt.LeftButton:
            self.refine_end = event.pos()
            self.perform_refine()
            self.refine_mode = False
            self.refine_mode_type = None
            self.refine_start = None
            self.refine_end = None
            self.status_bar.showMessage("就绪")
            # 恢复默认的鼠标事件处理
            del self.processed_label.mousePressEvent
            del self.processed_label.mouseMoveEvent
            del self.processed_label.mouseReleaseEvent
    
    def perform_refine(self):
        """执行微调操作"""
        if not self.processed_image_path or not self.refine_start or not self.refine_end:
            return
        
        try:
            from PIL import Image
            img = Image.open(self.processed_image_path)
            
            # 获取图片的实际尺寸
            img_width, img_height = img.size
            
            # 获取标签的尺寸
            label_width = self.processed_label.width()
            label_height = self.processed_label.height()
            
            # 计算缩放比例
            scale_x = img_width / label_width
            scale_y = img_height / label_height
            
            # 计算实际操作区域
            x1 = int(min(self.refine_start.x(), self.refine_end.x()) * scale_x)
            y1 = int(min(self.refine_start.y(), self.refine_end.y()) * scale_y)
            x2 = int(max(self.refine_start.x(), self.refine_end.x()) * scale_x)
            y2 = int(max(self.refine_start.y(), self.refine_end.y()) * scale_y)
            
            # 确保操作区域有效
            if x2 > x1 + 5 and y2 > y1 + 5:
                # 转换为RGBA
                if img.mode != 'RGBA':
                    img = img.convert('RGBA')
                
                # 获取像素数据
                data = img.load()
                
                # 执行微调操作
                for y in range(y1, y2):
                    for x in range(x1, x2):
                        if 0 <= x < img_width and 0 <= y < img_height:
                            # 只执行擦除操作，因为已经移除了恢复主体功能
                            # 擦除背景：设置为透明
                            data[x, y] = (255, 255, 255, 0)
                
                # 保存微调后的图片
                import tempfile
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    img.save(tmp.name)
                    self.processed_image_path = tmp.name
                
                # 更新预览
                pixmap = QPixmap(self.processed_image_path)
                self.processed_label.setPixmap(pixmap)
                
                self.status_bar.showMessage("微调完成")
            else:
                QMessageBox.warning(self, "提示", "请选择更大的操作区域")
        except Exception as e:
            QMessageBox.critical(self, "错误", "微调失败")
            print(f"微调时出错: {e}")
    
    def perform_crop(self):
        """执行裁剪"""
        if not self.input_image_path or not self.crop_start or not self.crop_end:
            return
        
        try:
            from PIL import Image
            img = Image.open(self.input_image_path)
            
            # 获取图片的实际尺寸
            img_width, img_height = img.size
            
            # 获取标签的尺寸
            label_width = self.original_label.width()
            label_height = self.original_label.height()
            
            # 计算缩放比例
            scale_x = img_width / label_width
            scale_y = img_height / label_height
            
            # 计算实际裁剪区域
            x1 = int(min(self.crop_start.x(), self.crop_end.x()) * scale_x)
            y1 = int(min(self.crop_start.y(), self.crop_end.y()) * scale_y)
            x2 = int(max(self.crop_start.x(), self.crop_end.x()) * scale_x)
            y2 = int(max(self.crop_start.y(), self.crop_end.y()) * scale_y)
            
            # 确保裁剪区域有效
            if x2 > x1 + 10 and y2 > y1 + 10:
                # 裁剪图片
                cropped_img = img.crop((x1, y1, x2, y2))
                
                # 保存裁剪后的图片
                import tempfile
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    cropped_img.save(tmp.name)
                    self.cropped_image = tmp.name
                
                # 更新预览
                pixmap = QPixmap(self.cropped_image)
                self.original_label.setPixmap(pixmap)
                
                # 更新输入路径为裁剪后的图片
                self.input_image_path = self.cropped_image
                
                # 重新处理图片
                self.process_image()
                
                self.status_bar.showMessage("裁剪完成")
            else:
                QMessageBox.warning(self, "提示", "请选择更大的裁剪区域")
        except Exception as e:
            QMessageBox.critical(self, "错误", "裁剪失败")
            print(f"裁剪时出错: {e}")
    
    def auto_crop(self):
        """智能框选"""
        if not self.input_image_path:
            QMessageBox.warning(self, "提示", "请先导入图片")
            return
        
        try:
            from PIL import Image, ImageOps
            import numpy as np
            
            img = Image.open(self.input_image_path)
            width, height = img.size
            
            # 转换为灰度图进行分析
            gray = img.convert('L')
            
            # 计算图像的边缘
            edge_image = ImageOps.solarize(gray, threshold=128)
            
            # 转换为numpy数组进行分析
            edge_array = np.array(edge_image)
            
            # 找到非零像素的边界
            non_zero = np.where(edge_array > 0)
            
            if len(non_zero[0]) > 0 and len(non_zero[1]) > 0:
                # 计算主体的边界
                crop_left = max(0, min(non_zero[1]) - 10)
                crop_top = max(0, min(non_zero[0]) - 10)
                crop_right = min(width, max(non_zero[1]) + 10)
                crop_bottom = min(height, max(non_zero[0]) + 10)
                
                # 确保裁剪区域有效
                if crop_right > crop_left + 50 and crop_bottom > crop_top + 50:
                    # 裁剪图片
                    cropped_img = img.crop((crop_left, crop_top, crop_right, crop_bottom))
                    
                    # 保存裁剪后的图片
                    import tempfile
                    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                        cropped_img.save(tmp.name)
                        self.cropped_image = tmp.name
                    
                    # 更新预览
                    pixmap = QPixmap(self.cropped_image)
                    self.original_label.setPixmap(pixmap)
                    
                    # 更新输入路径为裁剪后的图片
                    self.input_image_path = self.cropped_image
                    
                    # 重新处理图片
                    self.process_image()
                    
                    self.status_bar.showMessage("智能框选完成")
                else:
                    # 如果无法识别主体，使用默认裁剪
                    self.default_crop()
            else:
                # 如果无法识别主体，使用默认裁剪
                self.default_crop()
        except Exception as e:
            # 出错时使用默认裁剪
            self.default_crop()
            print(f"智能框选时出错: {e}")
    
    def default_crop(self):
        """默认裁剪方法"""
        try:
            from PIL import Image
            img = Image.open(self.input_image_path)
            width, height = img.size
            
            # 简单的智能框选：去除边缘10%的区域
            crop_left = int(width * 0.1)
            crop_top = int(height * 0.1)
            crop_right = int(width * 0.9)
            crop_bottom = int(height * 0.9)
            
            # 裁剪图片
            cropped_img = img.crop((crop_left, crop_top, crop_right, crop_bottom))
            
            # 保存裁剪后的图片
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                cropped_img.save(tmp.name)
                self.cropped_image = tmp.name
            
            # 更新预览
            pixmap = QPixmap(self.cropped_image)
            self.original_label.setPixmap(pixmap)
            
            # 更新输入路径为裁剪后的图片
            self.input_image_path = self.cropped_image
            
            # 重新处理图片
            self.process_image()
            
            self.status_bar.showMessage("智能框选完成")
        except Exception as e:
            QMessageBox.critical(self, "错误", "智能框选失败")
            print(f"默认裁剪时出错: {e}")

    def closeEvent(self, event):
        """关闭事件"""
        # 关闭桌宠实例
        if self.pet_instance:
            self.pet_instance.close()
        
        # 清理临时文件
        self.cleanup_temp_files()
        
        event.accept()
    
    def cleanup_temp_files(self):
        """清理临时文件"""
        try:
            # 清理裁剪后的临时文件
            if hasattr(self, 'cropped_image') and self.cropped_image and os.path.exists(self.cropped_image):
                os.remove(self.cropped_image)
                self.cropped_image = None
            
            # 清理处理后的临时文件
            if hasattr(self, 'processed_image_path') and self.processed_image_path and os.path.exists(self.processed_image_path):
                os.remove(self.processed_image_path)
                self.processed_image_path = None
        except Exception as e:
            logging.error(f"清理临时文件时出错: {e}")
    
    def show_guide(self):
        """显示使用指南"""
        guide_text = "使用指南：\n\n"
        guide_text += "1. 点击\"选择/导入图片\"按钮，选择洛克王国角色的截图\n"
        guide_text += "2. 点击\"生成抠图效果\"按钮，系统会自动处理图片\n"
        guide_text += "3. 调整\"抠图强度\"滑块，优化抠图效果\n"
        guide_text += "4. 点击\"智能框选\"按钮，自动识别并裁剪角色主体\n"
        guide_text += "5. 点击\"应用为桌宠\"按钮，将处理后的图片作为桌宠显示\n"
        guide_text += "6. 点击\"保存透明图\"按钮，保存处理后的透明背景图片\n\n"
        guide_text += "桌宠操作：\n"
        guide_text += "- 左键拖动：移动桌宠位置\n"
        guide_text += "- 右键点击：打开菜单，可调整透明度、隐藏或关闭\n"
        guide_text += "- 左键点击：触发交互效果\n"
        
        QMessageBox.information(self, "使用指南", guide_text)
    
    def show_faq(self):
        """显示常见问题"""
        faq_text = "常见问题：\n\n"
        faq_text += "Q: 抠图效果不好怎么办？\n"
        faq_text += "A: 尝试调整\"抠图强度\"滑块，或使用\"智能框选\"功能\n\n"
        faq_text += "Q: 桌宠不显示怎么办？\n"
        faq_text += "A: 检查图片是否处理成功，尝试重新生成抠图效果\n\n"
        faq_text += "Q: 桌宠移动不了怎么办？\n"
        faq_text += "A: 确保桌宠窗口没有被其他窗口遮挡，尝试右键菜单重置位置\n\n"
        faq_text += "Q: 如何调整桌宠透明度？\n"
        faq_text += "A: 右键点击桌宠，在菜单中选择透明度选项\n"
        
        QMessageBox.information(self, "常见问题", faq_text)
    
    def show_about(self):
        """显示关于信息"""
        about_text = "洛克王国精灵桌宠工具\n"
        about_text += "版本：1.0.0\n\n"
        about_text += "功能：\n"
        about_text += "- 智能抠图，提取洛克王国角色\n"
        about_text += "- 透明背景桌宠\n"
        about_text += "- 拖拽移动，点击交互\n"
        about_text += "- 透明度调节\n\n"
        about_text += "© 2026 洛克王国桌宠工具"  
        
        QMessageBox.about(self, "关于", about_text)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())