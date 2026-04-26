#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
洛克王国精灵桌宠工具主入口
"""

import sys
import logging
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt
from gui.main_window import MainWindow

# 配置日志，记录异常信息
logging.basicConfig(
    level=logging.ERROR,
    filename="app_error.log",
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

def handle_exception(exc_type, exc_value, exc_traceback):
    """全局异常捕获，避免无提示闪退"""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    # 记录异常到日志
    logging.error("未捕获的异常", exc_info=(exc_type, exc_value, exc_traceback))
    # 弹出错误提示给用户
    QMessageBox.critical(
        None, "程序错误",
        f"程序发生未预期错误，详细信息已保存到app_error.log\n错误类型：{exc_type.__name__}\n错误信息：{exc_value}"
    )

# 绑定全局异常处理
sys.excepthook = handle_exception

if __name__ == "__main__":
    # 高DPI适配，避免渲染崩溃（必须在QApplication创建之前设置）
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    
    app = QApplication(sys.argv)
    
    window = MainWindow()
    window.show()
    sys.exit(app.exec_()) 